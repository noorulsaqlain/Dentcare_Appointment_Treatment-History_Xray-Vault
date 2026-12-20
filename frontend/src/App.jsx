import React, { Suspense, lazy, useEffect } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import Layout from './layouts/Layout';
import ProtectedRoute from './components/common/ProtectedRoute';
import AppErrorBoundary from './components/common/AppErrorBoundary';
import PageSkeleton from './components/common/PageSkeleton';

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

const withSuspense = (component) => <Suspense fallback={<PageSkeleton />}>{component}</Suspense>;
const StaffRoles = ['administrator', 'dentist', 'receptionist'];
const ClinicalRoles = ['administrator', 'dentist'];
const BillingRoles = ['administrator', 'receptionist'];

const routeMetadata = [
  { match: (path) => path === '/', title: 'DentCare | Dental care, clearly connected', description: 'Explore DentCare dental services, meet the care team, and book an appointment.' },
  { match: (path) => path.startsWith('/login'), title: 'Sign in | DentCare', description: 'Sign in to your secure DentCare patient or clinic workspace.' },
  { match: (path) => path.startsWith('/register'), title: 'Create your account | DentCare', description: 'Create a DentCare patient account to manage appointments and care records.' },
  { match: (path) => path.startsWith('/appointments') || path.startsWith('/my-appointments'), title: 'Appointments | DentCare', description: 'View and manage dental appointments.' },
  { match: (path) => path.startsWith('/availability'), title: 'Doctor availability | DentCare', description: 'Manage dentist schedules and appointment availability.' },
  { match: (path) => path.startsWith('/clinic-management'), title: 'Clinic services | DentCare', description: 'Manage the services offered by your clinic.' },
  { match: (path) => path.startsWith('/audit-log'), title: 'Audit log | DentCare', description: 'Review clinic workspace activity.' },
  { match: (path) => path.startsWith('/ai-assistant'), title: 'Clinical assistant | DentCare', description: 'Use the clinical assistant in your secure workspace.' },
  { match: (path) => path.startsWith('/403'), title: 'Access denied | DentCare', description: 'This account does not have access to the requested workspace.' },
  { match: (path) => path.startsWith('/patients'), title: 'Patients | DentCare', description: 'Manage patient profiles and clinic records.' },
  { match: (path) => path.startsWith('/treatments') || path.startsWith('/my-treatments'), title: 'Treatments | DentCare', description: 'Review dental treatment plans and history.' },
  { match: (path) => path.includes('xray'), title: 'X-ray records | DentCare', description: 'Review dental imaging stored with patient records.' },
  { match: (path) => path.startsWith('/billing') || path.startsWith('/my-invoices'), title: 'Billing | DentCare', description: 'Review invoices and billing records.' },
  { match: (path) => path.startsWith('/profile'), title: 'Profile | DentCare', description: 'Manage your DentCare profile.' },
  { match: (path) => path.startsWith('/admin'), title: 'Administration | DentCare', description: 'Manage clinic workspace settings.' },
  { match: (path) => path === '/doctor', title: 'Doctor workspace | DentCare', description: 'Open your secure DentCare clinical workspace.' },
  { match: (path) => path === '/reception', title: 'Reception workspace | DentCare', description: 'Open your secure DentCare reception workspace.' },
  { match: (path) => path === '/patient', title: 'Patient workspace | DentCare', description: 'Open your secure DentCare patient workspace.' },
  { match: (path) => path.startsWith('/dashboard'), title: 'Workspace | DentCare', description: 'Open your secure DentCare clinic workspace.' },
];

export default function App() {
  const location = useLocation();
  useEffect(() => {
    const page = routeMetadata.find((item) => item.match(location.pathname)) || {
      title: 'Page not found | DentCare',
      description: 'The requested DentCare page could not be found.',
    };
    document.title = page.title;
    let description = document.querySelector('meta[name="description"]');
    if (!description) {
      description = document.createElement('meta');
      description.name = 'description';
      document.head.appendChild(description);
    }
    description.content = page.description;
  }, [location.pathname]);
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
          <Route path="/doctor" element={<ProtectedRoute roles={['dentist']}>{withSuspense(<Dashboard />)}</ProtectedRoute>} />
          <Route path="/reception" element={<ProtectedRoute roles={['receptionist']}>{withSuspense(<Dashboard />)}</ProtectedRoute>} />
          <Route element={<ProtectedRoute roles={StaffRoles} />}>
            <Route path="/patients" element={withSuspense(<Patients />)} />
            <Route path="/patients/:id" element={withSuspense(<PatientDetail />)} />
          </Route>
          <Route path="/appointments" element={withSuspense(<Appointments />)} />
          <Route element={<ProtectedRoute roles={ClinicalRoles} />}>
            <Route path="/treatments" element={withSuspense(<Treatments />)} />
          </Route>
          <Route element={<ProtectedRoute roles={ClinicalRoles} />}>
            <Route path="/xray-vault" element={withSuspense(<XRayVault />)} />
          </Route>
          <Route path="/ai-assistant" element={<ProtectedRoute roles={['patient']}>{withSuspense(<AIAssistant />)}</ProtectedRoute>} />
          <Route path="/my-appointments" element={<ProtectedRoute roles={['patient']}>{withSuspense(<Appointments patientPortal />)}</ProtectedRoute>} />
          <Route path="/patient" element={<ProtectedRoute roles={['patient']}>{withSuspense(<Dashboard />)}</ProtectedRoute>} />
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
