import React, { createContext, useState, useEffect, useContext, useCallback, useRef } from 'react';
import { useUser, useAuth as useClerkAuth, useClerk } from '@clerk/clerk-react';
import { authService, getApiErrorMessage, setAuthTokenGetter } from '../services/api';

const AuthContext = createContext();
const VALID_ROLES = new Set(['patient', 'dentist', 'receptionist', 'administrator', 'admin']);
const normalizeRole = (role) => {
  const normalized = String(role || 'patient').toLowerCase();
  return normalized === 'admin' ? 'administrator' : normalized;
};

const unwrapProfile = (response) => {
  const profile = response?.user || response?.data || response;
  return profile?.data && !profile?.role ? profile.data : profile;
};

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const { isLoaded: isClerkLoaded, isSignedIn, user: clerkUser } = useUser();
  const { getToken } = useClerkAuth();
  const clerk = useClerk();

  const [dbUser, setDbUser] = useState(null);
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileError, setProfileError] = useState('');
  const fetchingRef = useRef(false);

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
    if (!isSignedIn || !clerkUser) {
      setDbUser(null);
      setProfileError('');
      setProfileLoading(false);
      return;
    }

    if (fetchingRef.current) return;
    fetchingRef.current = true;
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
          const retryable = !requestError?.response || requestError.response.status === 503;
          if (!retryable || attempt === 2) throw requestError;
          await new Promise((resolve) => window.setTimeout(resolve, 800 * (2 ** attempt)));
        }
      }

      const userData = unwrapProfile(response);
      const role = String(userData?.role || '').toLowerCase();
      if (!userData || !(userData.id || userData._id) || !VALID_ROLES.has(role)) {
        throw new Error('DentCare received an incomplete clinic profile. Please retry or contact your clinic administrator.');
      }
      setDbUser(userData);
    } catch (error) {
      setDbUser(null);
      const fallback = 'DentCare could not load your clinic profile. Please retry or contact your clinic administrator.';
      const message = error?.message?.startsWith('DentCare received an incomplete')
        ? error.message
        : getApiErrorMessage(error, fallback);
      setProfileError(message);
    } finally {
      fetchingRef.current = false;
      setProfileLoading(false);
    }
  }, [isSignedIn, clerkUser]);

  useEffect(() => {
    if (!isClerkLoaded) return;
    if (isSignedIn) {
      fetchDbProfile();
    } else {
      setDbUser(null);
      setProfileError('');
      setProfileLoading(false);
    }
  }, [isClerkLoaded, isSignedIn, clerkUser?.id, fetchDbProfile]);

  const logout = useCallback(async () => {
    setDbUser(null);
    setProfileError('');
    // Allow a short best-effort audit request, then always end the Clerk session.
    let timeoutId;
    await Promise.race([
      authService.logout().catch(() => {}),
      new Promise((resolve) => { timeoutId = window.setTimeout(resolve, 700); }),
    ]);
    window.clearTimeout(timeoutId);
    await clerk.signOut();
  }, [clerk]);

  const updateProfile = async (profileData) => {
    const response = await authService.updateProfile(profileData);
    const updated = unwrapProfile(response);
    setDbUser(updated);
    return updated;
  };

  const loading = !isClerkLoaded || (isSignedIn && profileLoading);
  const isAuthenticated = isClerkLoaded && isSignedIn && !!dbUser;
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
    updateProfile,
    refreshUser: fetchDbProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
