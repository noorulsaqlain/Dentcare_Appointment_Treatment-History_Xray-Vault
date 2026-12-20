import React, { useEffect, useRef } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import PageSkeleton from './PageSkeleton';
import toast from 'react-hot-toast';

const normalizeRole = (role) => {
  const normalized = String(role || 'patient').trim().toLowerCase();
  return normalized === 'admin' ? 'administrator' : normalized;
};

export default function ProtectedRoute({ roles, children }) {
  const { user, isAuthenticated, loading, authError } = useAuth();
  const location = useLocation();
  const notifiedPath = useRef('');
  useEffect(() => {
    if (loading || isAuthenticated || location.pathname.startsWith('/login')) {
      if (isAuthenticated) notifiedPath.current = '';
      return;
    }
    if (notifiedPath.current !== location.pathname) {
      notifiedPath.current = location.pathname;
      toast.error(authError || 'Please sign in to continue.');
    }
  }, [authError, isAuthenticated, loading, location.pathname]);
  if (loading) return <div className="min-h-screen bg-dental-porcelain"><PageSkeleton /></div>;
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />;
  if (roles?.length && !roles.map(normalizeRole).includes(normalizeRole(user?.role))) return <Navigate to="/403" replace state={{ from: location }} />;
  return children || <Outlet />;
}
