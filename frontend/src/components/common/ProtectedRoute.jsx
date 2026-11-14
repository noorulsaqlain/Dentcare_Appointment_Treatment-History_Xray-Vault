import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import LoadingSpinner from './LoadingSpinner';

const normalizeRole = (role) => role === 'admin' ? 'administrator' : String(role || 'patient').toLowerCase();

export default function ProtectedRoute({ roles, children }) {
  const { user, isAuthenticated, loading } = useAuth();
  const location = useLocation();
  if (loading) return <div className="flex min-h-screen items-center justify-center bg-dental-porcelain"><div className="flex flex-col items-center gap-3"><LoadingSpinner size="lg" label="Verifying session" /><p className="text-sm font-medium text-dental-slate">Verifying your DentCare session</p></div></div>;
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />;
  if (roles?.length && !roles.map(normalizeRole).includes(normalizeRole(user?.role))) return <Navigate to="/403" replace state={{ from: location }} />;
  return children || <Outlet />;
}
