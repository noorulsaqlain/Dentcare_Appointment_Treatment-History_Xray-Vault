import React, { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { SignIn } from '@clerk/clerk-react';
import toast from 'react-hot-toast';
import { ArrowLeft, ArrowRight, CalendarDays, Eye, EyeOff, LockKeyhole, Mail, ShieldCheck, Stethoscope, UserRound } from 'lucide-react';
import BrandLogo from '../components/common/BrandLogo';
import { useAuth } from '../context/AuthContext';
import LoadingSpinner from '../components/common/LoadingSpinner';
import { authService } from '../services/api';
import { firstValidationMessage, staffLoginSchema } from '../schemas/formSchemas';

const roles = [
  { id: 'patient', label: 'Patient', description: 'View your visits and care records', Icon: UserRound },
  { id: 'dentist', label: 'Doctor', description: 'Manage clinical care and treatment', Icon: Stethoscope },
  { id: 'receptionist', label: 'Receptionist', description: 'Coordinate visits and billing', Icon: CalendarDays },
  { id: 'administrator', label: 'Admin', description: 'Manage clinic operations', Icon: ShieldCheck },
];

const roleScenes = {
  patient: {
    image: '/images/login-patient.webp',
    alt: 'A smiling patient in a dental chair speaking with a clinician',
    title: 'Your care, easier to follow.',
    subtitle: 'Appointments and records stay close at hand.',
  },
  dentist: {
    image: '/images/login-doctor.webp',
    alt: 'Dentist treating a patient in a modern dental clinic',
    title: 'A clearer view of care.',
    subtitle: 'Keep clinical notes, imaging, and follow-up connected.',
  },
  receptionist: {
    image: '/images/login-receptionist.webp',
    alt: 'Clinic team member welcoming a visitor at the reception desk',
    title: 'Keep the day moving.',
    subtitle: 'Coordinate visits and billing from one workspace.',
  },
  administrator: {
    image: '/images/login-admin.webp',
    alt: 'Bright, modern dental clinic reception area',
    title: 'See the practice clearly.',
    subtitle: 'Clinic operations, organized in one place.',
  },
};

const normalizeRole = (role) => {
  const normalized = String(role || 'patient').trim().toLowerCase();
  return normalized === 'admin' ? 'administrator' : normalized;
};

const LOGIN_ROLE_KEY = 'dentcare:login-role';
const roleDestinations = { patient: '/patient', dentist: '/doctor', receptionist: '/reception', administrator: '/admin' };
const rolePaths = {
  patient: ['/dashboard', '/patient', '/my-appointments', '/my-treatments', '/my-xrays', '/my-invoices', '/ai-assistant', '/profile'],
  dentist: ['/dashboard', '/doctor', '/patients', '/appointments', '/treatments', '/xray-vault', '/profile'],
  receptionist: ['/dashboard', '/reception', '/patients', '/appointments', '/billing', '/profile'],
  administrator: ['/dashboard', '/patients', '/appointments', '/treatments', '/xray-vault', '/billing', '/admin', '/audit-log', '/profile'],
};
const canOpenPath = (role, pathname) => rolePaths[role]?.some((base) => pathname === base || pathname.startsWith(`${base}/`)) || false;
const loginDestination = (role, from) => {
  const pathname = from?.pathname;
  const safePath = typeof pathname === 'string' && pathname.startsWith('/') && !pathname.startsWith('//') && canOpenPath(role, pathname);
  return safePath ? `${pathname}${from.search || ''}${from.hash || ''}` : roleDestinations[role] || '/dashboard';
};
const getSavedRole = () => {
  const savedRole = window.sessionStorage.getItem(LOGIN_ROLE_KEY) || '';
  return roles.some((role) => role.id === savedRole) ? savedRole : '';
};

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, loading, user, clerkSignedIn, authError, logout, loginStaff, refreshUser } = useAuth();
  const [selectedRole, setSelectedRole] = useState(getSavedRole);
  const handledRef = useRef(false);
  const selected = roles.find((item) => item.id === selectedRole);
  const visual = roleScenes[selectedRole] || roleScenes.patient;

  useEffect(() => {
    if (loading || !isAuthenticated || handledRef.current) return;
    handledRef.current = true;
    const actualRole = normalizeRole(user?.role);
    window.sessionStorage.removeItem(LOGIN_ROLE_KEY);
    if (selectedRole && actualRole !== selectedRole) {
      const assignedLabel = roles.find((item) => item.id === actualRole)?.label || actualRole;
      setSelectedRole('');
      toast.error(`This account has ${assignedLabel} access. Opening that workspace.`);
      navigate(roleDestinations[actualRole] || '/dashboard', { replace: true });
      return;
    }

    navigate(loginDestination(actualRole, location.state?.from), { replace: true });
  }, [loading, isAuthenticated, user?.role, selectedRole, navigate, location.state]);

  const chooseRole = (role) => {
    handledRef.current = false;
    setSelectedRole(role);
    window.sessionStorage.setItem(LOGIN_ROLE_KEY, role);
    if (role === 'patient') authService.logout().catch(() => {});
  };
  const changeRole = () => { setSelectedRole(''); window.sessionStorage.removeItem(LOGIN_ROLE_KEY); };

  const [staffEmail, setStaffEmail] = useState('');
  const [staffPassword, setStaffPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [staffError, setStaffError] = useState('');
  const [staffSubmitting, setStaffSubmitting] = useState(false);

  const submitStaffLogin = async (event) => {
    event.preventDefault();
    setStaffError('');
    const validation = staffLoginSchema.safeParse({ email: staffEmail.trim(), password: staffPassword });
    if (!validation.success) {
      setStaffError(firstValidationMessage(validation));
      return;
    }
    // The auth context updates as soon as /auth/me resolves. Keep its automatic
    // post-login effect from racing this handler's role-safe redirect.
    handledRef.current = true;
    setStaffSubmitting(true);
    try {
      const profile = await loginStaff(validation.data.email, validation.data.password);
      setStaffPassword('');
      const assignedRole = normalizeRole(profile?.role);
      if (!profile || !roleDestinations[assignedRole]) throw new Error('DentCare could not load your clinic profile. Please try again.');
      window.sessionStorage.removeItem(LOGIN_ROLE_KEY);
      if (assignedRole !== selectedRole) {
        const assignedLabel = roles.find((role) => role.id === assignedRole)?.label || assignedRole;
        toast.error(`This account has ${assignedLabel} access. Opening that workspace.`);
      }
      navigate(loginDestination(assignedRole, location.state?.from), { replace: true });
    } catch (error) {
      handledRef.current = false;
      if (error?.response?.status === 401) setStaffError('Invalid email or password.');
      else if (error?.response?.status === 429) setStaffError('Too many sign-in attempts. Wait a minute and try again.');
      else if (error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT') setStaffError('Sign-in timed out. Check that the API and database are connected, then try again.');
      else setStaffError(error?.response?.data?.detail || error?.message || 'Sign-in could not be completed. Please try again.');
    } finally {
      setStaffSubmitting(false);
    }
  };

  return (
    <main className="grid min-h-screen grid-cols-1 bg-white lg:grid-cols-2">
      <aside className="relative hidden overflow-hidden bg-dental-deep text-white lg:sticky lg:top-0 lg:block lg:h-screen">
        <img
          key={visual.image}
          src={visual.image}
          alt={visual.alt}
          width="1000"
          height="1000"
          loading="lazy"
          decoding="async"
          className="login-photo-enter absolute inset-0 h-full w-full object-cover object-center"
        />
        <div className="login-photo-overlay absolute inset-0" aria-hidden="true" />
        <div className="relative z-10 flex h-full flex-col justify-between px-4 py-3.5 sm:px-7 sm:py-4 lg:px-10 lg:py-9 xl:px-14">
          <Link to="/" className="inline-flex min-h-11 w-fit items-center gap-3 rounded-xl text-white" aria-label="DentCare home">
            <BrandLogo className="h-10 w-10" />
            <span className="text-lg font-bold tracking-tight">DentCare</span>
          </Link>
          <div className="max-w-xl pb-0.5 lg:pb-2">
            <h1 className="font-display text-[20px] font-normal leading-tight text-white sm:text-[24px] lg:text-[42px] xl:text-[48px]">{selected ? `Welcome back, ${selected.label}.` : visual.title}</h1>
            <p className="mt-1 max-w-lg text-xs leading-5 text-white/85 sm:text-sm lg:mt-3 lg:text-base lg:leading-7">{visual.subtitle}</p>
          </div>
          <div className="hidden border-t border-white/20 pt-4 text-xs text-white/75 lg:block">© {new Date().getFullYear()} DentCare</div>
        </div>
      </aside>

      <section className="flex min-h-screen items-center justify-center bg-dental-bg px-4 py-8 sm:px-8 lg:px-10 xl:px-16">
        <div className="w-full max-w-[420px]">
          <Link to="/" className="mb-6 inline-flex min-h-11 items-center gap-2 text-sm font-medium text-dental-slate transition hover:text-dental-deep"><ArrowLeft size={17} />Back to home</Link>
          <div className="mb-6 flex items-center gap-3 lg:hidden"><BrandLogo className="h-10 w-10" /><span className="text-lg font-bold text-dental-deep">DentCare</span></div>
          {selected ? <>
            <button type="button" onClick={changeRole} className="mb-5 inline-flex min-h-11 items-center gap-2 rounded-full px-1 text-sm font-semibold text-dental-accent transition hover:text-primary-700"><ArrowLeft size={16} />Change role</button>
            <h2 className="font-display text-[30px] font-normal leading-tight text-dental-deep">Sign in as {selected.label}</h2>
            <p className="mt-2 text-sm leading-6 text-dental-slate">Use your DentCare account to continue.</p>
            <div className="mt-5">
              {selectedRole === 'patient' ? clerkSignedIn ? authError ? (
                <div className="rounded-2xl border border-rose-200 bg-white p-5 shadow-card">
                  <div role="alert" className="flex items-start gap-3 text-sm leading-6 text-rose-800"><ShieldCheck size={19} className="mt-0.5 shrink-0" /><span>{authError}</span></div>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <button type="button" onClick={refreshUser} className="btn-primary min-h-10">Retry workspace loading</button>
                    <button type="button" onClick={logout} className="btn-secondary min-h-10">Sign out</button>
                  </div>
                </div>
              ) : (
                <div role="status" className="flex items-center gap-3 rounded-2xl border border-dental-border bg-white p-5 text-sm font-medium text-dental-slate shadow-sm"><LoadingSpinner size="sm" label="Loading workspace" />Loading your secure workspace…</div>
              ) : (
              <SignIn
                routing="path"
                path="/login"
                signUpUrl={selectedRole === 'patient' ? '/register' : undefined}
                fallbackRedirectUrl="/patient"
                appearance={{
                  variables: { colorPrimary: 'var(--dc-primary-600)', colorText: 'var(--dc-text)', colorTextSecondary: 'var(--dc-muted)', borderRadius: '0.75rem', fontFamily: 'Inter, sans-serif' },
                  elements: {
                    card: 'w-full rounded-2xl border border-dental-border bg-white p-4 shadow-card sm:p-5',
                    formButtonPrimary: 'min-h-11 rounded-xl bg-dental-accent font-semibold shadow-sm transition hover:bg-primary-700',
                    headerTitle: 'text-2xl font-semibold tracking-tight text-dental-deep',
                    headerSubtitle: 'text-sm text-dental-slate',
                    socialButtonsBlockButton: 'min-h-11 rounded-xl border-dental-border transition hover:bg-dental-primary-soft',
                    formFieldInput: 'min-h-11 rounded-xl border-dental-border',
                    footerActionLink: 'font-semibold text-dental-accent',
                    footerAction: selectedRole === 'patient' ? '' : 'hidden',
                  },
                }}
              />
              ) : (
                <form onSubmit={submitStaffLogin} className="space-y-4 rounded-2xl border border-dental-border bg-white p-5 shadow-card sm:p-6">
                  <label className="block"><span className="field-label">Work email</span><span className="relative block"><Mail size={16} aria-hidden="true" className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input required type="email" autoComplete="username" className="control pl-10" value={staffEmail} onChange={(event) => setStaffEmail(event.target.value)} /></span></label>
                  <label className="block"><span className="field-label">Password</span><span className="relative block"><LockKeyhole size={16} aria-hidden="true" className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input aria-label="Password" required type={showPassword ? 'text' : 'password'} autoComplete="current-password" className="control pl-10 pr-12" value={staffPassword} onChange={(event) => setStaffPassword(event.target.value)} /><button type="button" className="absolute right-2 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-lg text-dental-slate hover:bg-dental-bg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-dental-accent" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></span></label>
                  {staffError && <p role="alert" aria-live="polite" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{staffError}</p>}
                  <button type="submit" className="btn-primary min-h-11 w-full justify-center" disabled={staffSubmitting}>{staffSubmitting ? <><LoadingSpinner size="sm" label="Signing in" />Signing in securely…</> : 'Sign in securely'}</button>
                  <p className="text-center text-xs leading-5 text-dental-slate">Use the staff account assigned to your workspace.</p>
                </form>
              )}
            </div>
          </> : <>
            <h2 className="font-display text-[30px] font-normal leading-tight text-dental-deep sm:text-[34px]">Welcome to DentCare</h2>
            <p className="mt-2 text-sm leading-6 text-dental-slate">Choose how you want to sign in.</p>
            <div role="radiogroup" aria-label="Choose a sign-in role" className="mt-6 grid gap-2.5 sm:grid-cols-2">
              {roles.map(({ id, label, description, Icon }) => (
                <button
                  key={id}
                  type="button"
                  role="radio"
                  aria-checked={selectedRole === id}
                  onClick={() => chooseRole(id)}
                  className="group flex min-h-[100px] items-center gap-3 rounded-2xl border border-dental-border bg-white p-3.5 text-left shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-dental-accent/45 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-dental-accent focus-visible:ring-offset-2"
                >
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-dental-primary-soft text-dental-accent transition group-hover:bg-dental-accent group-hover:text-white"><Icon size={20} strokeWidth={1.8} /></span>
                  <span className="min-w-0"><span className="block text-sm font-semibold text-dental-deep">{label}</span><span className="mt-1 block text-xs leading-4 text-dental-slate">{description}</span></span>
                  <ArrowRight size={16} className="ml-auto shrink-0 text-dental-accent opacity-0 transition group-hover:translate-x-0.5 group-hover:opacity-100" />
                </button>
              ))}
            </div>
            <p className="mt-5 text-xs leading-5 text-dental-slate">Your selected role helps route you to the right workspace. Access is verified against your account.</p>
          </>}
        </div>
      </section>
    </main>
  );
}
