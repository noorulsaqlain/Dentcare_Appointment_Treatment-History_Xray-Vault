import React, { Suspense, lazy } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import Layout from './layouts/Layout';
import ProtectedRoute from './components/common/ProtectedRoute';
import AppErrorBoundary from './components/common/AppErrorBoundary';
import LoadingSpinner from './components/common/LoadingSpinner';

const Home = lazy(() => import('./pages/Home'));
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Patients = lazy(() => import('./pages/Patients'));
const PatientDetail = lazy(() => import('./pages/PatientDetail'));
const Appointments = lazy(() => import('./pages/Appointments'));
const Treatments = lazy(() => import('./pages/Treatments'));
const XRayVault = lazy(() => import('./pages/XRayVault'));
const AdminPanel = lazy(() => import('./pages/AdminPanel'));
const Profile = lazy(() => import('./pages/Profile'));
const Billing = lazy(() => import('./pages/Billing'));
const AIAssistant = lazy(() => import('./pages/AIAssistant'));
const AuditLog = lazy(() => import('./pages/AuditLog'));
const NotFound = lazy(() => import('./pages/NotFound'));
const AccessDenied = lazy(() => import('./pages/NotFound').then((module) => ({ default: module.AccessDenied })));

const withSuspense = (component) => <Suspense fallback={<div className="flex min-h-[55vh] items-center justify-center"><LoadingSpinner size="lg" /></div>}>{component}</Suspense>;
const StaffRoles = ['administrator', 'dentist', 'receptionist'];
const ClinicalRoles = ['administrator', 'dentist'];
const BillingRoles = ['administrator', 'receptionist'];

export default function App() {
  const location = useLocation();
  return <>
    <Toaster position="top-right" toastOptions={{ duration: 3200, style: { background: 'var(--dc-ink)', color: 'white', borderRadius: '14px', padding: '12px 16px' }, success: { iconTheme: { primary: 'var(--dc-accent)', secondary: 'white' } } }} />
    <AppErrorBoundary resetKey={location.pathname}>
      <Routes>
        <Route path="/" element={withSuspense(<Home />)} />
        <Route path="/login/*" element={withSuspense(<Login />)} />
        <Route path="/register/*" element={withSuspense(<Register />)} />
        <Route path="/403" element={withSuspense(<AccessDenied />)} />
        <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
          <Route path="/dashboard" element={withSuspense(<Dashboard />)} />
          <Route element={<ProtectedRoute roles={StaffRoles} />}>
            <Route path="/patients" element={withSuspense(<Patients />)} />
            <Route path="/patients/:id" element={withSuspense(<PatientDetail />)} />
          </Route>
          <Route path="/appointments" element={withSuspense(<Appointments />)} />
          <Route element={<ProtectedRoute roles={['administrator', 'dentist', 'receptionist']} />}>
            <Route path="/treatments" element={withSuspense(<Treatments />)} />
          </Route>
          <Route element={<ProtectedRoute roles={ClinicalRoles} />}>
            <Route path="/xray-vault" element={withSuspense(<XRayVault />)} />
            <Route path="/ai-assistant" element={withSuspense(<AIAssistant />)} />
          </Route>
          <Route path="/my-appointments" element={<ProtectedRoute roles={['patient']}>{withSuspense(<Appointments patientPortal />)}</ProtectedRoute>} />
          <Route path="/my-treatments" element={<ProtectedRoute roles={['patient']}>{withSuspense(<Treatments patientPortal />)}</ProtectedRoute>} />
          <Route path="/my-xrays" element={<ProtectedRoute roles={['patient']}>{withSuspense(<XRayVault patientPortal />)}</ProtectedRoute>} />
          <Route path="/billing" element={<ProtectedRoute roles={BillingRoles}>{withSuspense(<Billing />)}</ProtectedRoute>} />
          <Route path="/my-invoices" element={<ProtectedRoute roles={['patient']}>{withSuspense(<Billing patientPortal />)}</ProtectedRoute>} />
          <Route element={<ProtectedRoute roles={['administrator']} />}>
            <Route path="/admin" element={withSuspense(<AdminPanel />)} />
            <Route path="/audit-log" element={withSuspense(<AuditLog />)} />
          </Route>
          <Route path="/profile" element={withSuspense(<Profile />)} />
        </Route>
        <Route path="*" element={withSuspense(<NotFound />)} />
      </Routes>
    </AppErrorBoundary>
  </>;
}
