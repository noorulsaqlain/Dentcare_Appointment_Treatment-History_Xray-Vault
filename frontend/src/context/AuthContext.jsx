import React, { createContext, useState, useEffect, useContext, useCallback, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { useUser, useAuth as useClerkAuth, useClerk } from '@clerk/clerk-react';
import { authService, getApiErrorMessage, setAuthTokenGetter } from '../services/api';

const AuthContext = createContext();
const VALID_ROLES = new Set(['patient', 'dentist', 'administrator', 'admin']);
const normalizeRole = (role) => {
  const normalized = String(role || 'patient').trim().toLowerCase();
  return normalized === 'admin' ? 'administrator' : normalized;
};

const unwrapProfile = (response) => {
  const profile = response?.user || response?.data || response;
  return profile?.data && !profile?.role ? profile.data : profile;
};

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const { pathname } = useLocation();
  const publicLanding = pathname === '/' || pathname === '/register';
  const { isLoaded: isClerkLoaded, isSignedIn, user: clerkUser } = useUser();
  const { getToken } = useClerkAuth();
  const clerk = useClerk();

  const [dbUser, setDbUser] = useState(null);
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileError, setProfileError] = useState('');
  const fetchingRef = useRef(false);
  const profileRequestRef = useRef(0);

  // Register token getter with unified API client.
  useEffect(() => {
    if (isClerkLoaded) {
      setAuthTokenGetter(async (forceRefresh = false) => {
        try {
          return await getToken(forceRefresh ? { skipCache: true, leewayInSeconds: 60 } : undefined);
        } catch {
          return null;
        }
      });
    }
  }, [isClerkLoaded, getToken]);

  // Resolve the signed-in Clerk identity to its authoritative clinic role.
  const fetchDbProfile = useCallback(async () => {
    if (isSignedIn && !clerkUser) {
      setDbUser(null);
      setProfileError('');
      setProfileLoading(false);
      return;
    }

    if (fetchingRef.current) return;
    fetchingRef.current = true;
    const requestId = ++profileRequestRef.current;
    setProfileLoading(true);
    setProfileError('');

    try {
      const selectedRole = window.sessionStorage.getItem('dentcare:login-role') || '';
      let response;
      for (let attempt = 0; attempt < 3; attempt += 1) {
        try {
          response = await authService.getProfile(selectedRole);
          break;
        } catch (requestError) {
          if (requestId !== profileRequestRef.current) return null;
          const retryable = !requestError?.response || requestError.response.status === 503;
          if (!retryable || attempt === 2) throw requestError;
          await new Promise((resolve) => window.setTimeout(resolve, 800 * (2 ** attempt)));
        }
      }

      if (requestId !== profileRequestRef.current) return null;
      const userData = unwrapProfile(response);
      const role = normalizeRole(userData?.role);
      if (!userData || !(userData.id || userData._id) || !VALID_ROLES.has(role)) {
        throw new Error('DentCare received an incomplete clinic profile. Please retry or contact your clinic administrator.');
      }
      const normalizedUser = { ...userData, role };
      setDbUser(normalizedUser);
      return normalizedUser;
    } catch (error) {
      if (requestId !== profileRequestRef.current) return null;
      setDbUser(null);
      const fallback = 'DentCare could not load your clinic profile. Please retry or contact your clinic administrator.';
      if (error?.response?.status === 401) {
        const detail = error?.response?.data?.detail;
        setProfileError(detail === 'Not authorized to access this route'
          ? 'Please sign in to continue.'
          : 'Your session expired. Please sign in again.');
      } else {
        const message = error?.message?.startsWith('DentCare received an incomplete')
          ? error.message
          : getApiErrorMessage(error, fallback);
        setProfileError(message);
      }
      return null;
    } finally {
      if (requestId === profileRequestRef.current) {
        fetchingRef.current = false;
        setProfileLoading(false);
      }
    }
  }, [isClerkLoaded, isSignedIn, clerkUser]);

  const loginStaff = useCallback(async (email, password) => {
    // Staff auth is cookie-based and does not depend on Clerk. Invalidate any
    // slower Clerk profile lookup so it cannot overwrite this staff identity.
    const requestId = ++profileRequestRef.current;
    fetchingRef.current = false;
    setProfileLoading(false);
    setProfileError('');

    try {
      const response = await authService.loginStaff(email, password);
      if (requestId !== profileRequestRef.current) return null;
      const userData = unwrapProfile(response);
      const role = normalizeRole(userData?.role);
      if (!userData || !(userData.id || userData._id) || !VALID_ROLES.has(role) || role === 'patient') {
        throw new Error('DentCare returned an invalid staff profile. Please contact your clinic administrator.');
      }
      const normalizedUser = { ...userData, role };
      setDbUser(normalizedUser);
      return normalizedUser;
    } catch (error) {
      if (requestId !== profileRequestRef.current) return null;
      throw error;
    }
  }, []);

  useEffect(() => {
    // Staff sessions can be resolved even while Clerk is still loading.
    fetchingRef.current = false;
    if (publicLanding && !isSignedIn) {
      setProfileLoading(false);
      return undefined;
    }
    fetchDbProfile();
    return () => {
      profileRequestRef.current += 1;
      fetchingRef.current = false;
    };
  }, [isClerkLoaded, isSignedIn, clerkUser?.id, fetchDbProfile, publicLanding]);

  const logout = useCallback(async () => {
    setDbUser(null);
    setProfileError('');
    // Clear the staff cookie even when its JWT has expired, then end any Clerk session.
    let timeoutId;
    await Promise.race([
      authService.logout().catch(() => {}),
      new Promise((resolve) => { timeoutId = window.setTimeout(resolve, 700); }),
    ]);
    window.clearTimeout(timeoutId);
    if (isSignedIn) await clerk.signOut();
  }, [clerk, isSignedIn]);

  const updateProfile = async (profileData) => {
    const response = await authService.updateProfile(profileData);
    const updated = unwrapProfile(response);
    setDbUser(updated);
    return updated;
  };

  const loading = profileLoading;
  const isAuthenticated = !!dbUser;
  const normalizedRole = normalizeRole(dbUser?.role);

  const value = {
    user: dbUser ? { ...dbUser, role: normalizedRole } : null,
    clerkUser,
    loading,
    isAuthenticated,
    clerkSignedIn: Boolean(isClerkLoaded && isSignedIn),
    profileLoading,
    authError: profileError,
    logout,
    loginStaff,
    updateProfile,
    refreshUser: fetchDbProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
