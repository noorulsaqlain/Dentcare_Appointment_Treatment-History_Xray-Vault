import React, { createContext, useState, useEffect, useContext } from 'react';
import { authService } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('dentcare_token') || null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      if (token) {
        try {
          const res = await authService.getProfile();
          const userData = res.data || res;
          setUser(userData);
          localStorage.setItem('dentcare_user', JSON.stringify(userData));
        } catch (error) {
          console.error("Auth validation failed", error);
          setToken(null);
          setUser(null);
          localStorage.removeItem('dentcare_token');
          localStorage.removeItem('dentcare_user');
        }
      }
      setLoading(false);
    };
    initAuth();
  }, [token]);

  const login = async (email, password) => {
    const data = await authService.login(email, password);
    setToken(data.token);
    setUser(data.user);
    localStorage.setItem('dentcare_token', data.token);
    localStorage.setItem('dentcare_user', JSON.stringify(data.user));
  };

  const register = async (name, email, password, role) => {
    const data = await authService.register(name, email, password, role);
    setToken(data.token);
    setUser(data.user);
    localStorage.setItem('dentcare_token', data.token);
    localStorage.setItem('dentcare_user', JSON.stringify(data.user));
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('dentcare_token');
    localStorage.removeItem('dentcare_user');
  };

  const updateProfile = async (profileData) => {
    const res = await authService.updateProfile(profileData);
    const updatedUser = res.data || res;
    setUser(updatedUser);
    localStorage.setItem('dentcare_user', JSON.stringify(updatedUser));
    return updatedUser;
  };

  const value = {
    user,
    token,
    loading,
    isAuthenticated: !!user,
    login,
    register,
    logout,
    updateProfile
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
