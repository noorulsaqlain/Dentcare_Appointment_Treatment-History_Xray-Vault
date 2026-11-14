import React from 'react';
import { useAuth } from '../../context/AuthContext';

const normalizeRole = (role) => {
  if (!role) return 'patient';
  const r = role.toLowerCase();
  return r === 'admin' ? 'administrator' : r;
};

export const RoleGuard = ({ roles = [], fallback = null, children }) => {
  const { user, isAuthenticated, loading } = useAuth();

  if (loading || !isAuthenticated) {
    return fallback;
  }

  const userRole = normalizeRole(user?.role);
  const normalizedAllowed = roles.map(normalizeRole);

  if (normalizedAllowed.includes(userRole)) {
    return <>{children}</>;
  }

  return fallback;
};

export default RoleGuard;

