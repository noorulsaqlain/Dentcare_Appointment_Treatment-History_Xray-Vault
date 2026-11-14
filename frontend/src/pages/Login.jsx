import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { SignIn } from '@clerk/clerk-react';
import toast from 'react-hot-toast';
import { Activity, ArrowLeft, ArrowRight, CalendarDays, Check, Image, ShieldCheck, Stethoscope, UserRound, UsersRound } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import LoadingSpinner from '../components/common/LoadingSpinner';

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
  const normalized = String(role || 'patient').toLowerCase();
  return normalized === 'admin' ? 'administrator' : normalized;
};

export default function Login() {
  const navigate = useNavigate();
  const { isAuthenticated, loading, user, clerkSignedIn, authError, logout, refreshUser } = useAuth();
  const [selectedRole, setSelectedRole] = useState(() => window.sessionStorage.getItem('dentcare:login-role') || '');
  const handledRef = useRef(false);
  const selected = roles.find((item) => item.id === selectedRole);
  const visual = roleScenes[selectedRole] || roleScenes.patient;

  useEffect(() => {
    if (loading || !isAuthenticated || handledRef.current) return;
    handledRef.current = true;
    let cancelled = false;
    const finishSignIn = async () => {
      const actualRole = normalizeRole(user?.role);
      if (selectedRole && actualRole !== selectedRole) {
        const assignedLabel = roles.find((item) => item.id === actualRole)?.label || actualRole;
        window.sessionStorage.removeItem('dentcare:login-role');
        setSelectedRole('');
        toast.error(`This account is not registered as ${selected.label}. Your assigned role is ${assignedLabel}.`);
        try {
          await logout();
        } catch {
          toast.error('DentCare could not end this session. Please use Sign out before trying again.');
        }
        if (!cancelled) navigate('/login', { replace: true });
        return;
      }
      window.sessionStorage.removeItem('dentcare:login-role');
      if (!cancelled) navigate('/dashboard', { replace: true });
    };
    finishSignIn();
    return () => { cancelled = true; };
  }, [loading, isAuthenticated, user?.role, selectedRole, navigate, logout]);

  const chooseRole = (role) => {
    handledRef.current = false;
    setSelectedRole(role);
    window.sessionStorage.setItem('dentcare:login-role', role);
  };
  const changeRole = () => { setSelectedRole(''); window.sessionStorage.removeItem('dentcare:login-role'); };

  return (
    <main className="grid min-h-screen grid-cols-1 bg-white lg:grid-cols-2">
      <aside className="relative h-[170px] overflow-hidden bg-dental-deep text-white sm:h-[190px] lg:sticky lg:top-0 lg:h-screen">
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
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/15 text-white ring-1 ring-white/25 backdrop-blur-sm"><Stethoscope size={21} strokeWidth={1.8} /></span>
            <span><span className="block text-lg font-bold tracking-tight">DentCare</span><span className="hidden text-xs text-white/75 sm:block">Dental care, connected</span></span>
          </Link>
          <div className="max-w-xl pb-0.5 lg:pb-2">
            <div className="mb-2 hidden items-center gap-2 text-xs font-semibold text-white/85 lg:flex"><span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/15"><ShieldCheck size={15} /></span>Secure clinic workspace</div>
            <h1 className="font-display text-[20px] font-normal leading-tight text-white sm:text-[24px] lg:text-[42px] xl:text-[48px]">{selected ? `Welcome back, ${selected.label}.` : visual.title}</h1>
            <p className="mt-1 max-w-lg text-xs leading-5 text-white/85 sm:text-sm lg:mt-3 lg:text-base lg:leading-7">{visual.subtitle}</p>
            <div className="mt-5 hidden max-w-lg grid-cols-1 gap-2.5 lg:grid">
              {[[Image, 'Imaging alongside the record'], [Activity, 'Connected care history'], [UsersRound, 'Workspaces by role']].map(([Icon, label]) => (
                <div key={label} className="flex items-center gap-3 rounded-2xl border border-white/15 bg-white/10 px-3.5 py-3 backdrop-blur-sm">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 text-white"><Icon size={18} /></span>
                  <span className="text-sm font-medium text-white">{label}</span>
                  <Check size={15} className="ml-auto text-white/70" />
                </div>
              ))}
            </div>
          </div>
          <div className="hidden items-center justify-between border-t border-white/20 pt-4 text-xs text-white/75 lg:flex"><span>© {new Date().getFullYear()} DentCare</span><span className="flex items-center gap-2"><ShieldCheck size={14} /> Secure sign-in</span></div>
        </div>
      </aside>

      <section className="flex min-h-[calc(100vh-170px)] items-center justify-center bg-dental-bg px-4 py-8 sm:min-h-[calc(100vh-190px)] sm:px-8 lg:min-h-screen lg:px-10 xl:px-16">
        <div className="w-full max-w-[420px]">
          <Link to="/" className="mb-6 inline-flex min-h-11 items-center gap-2 text-sm font-medium text-dental-slate transition hover:text-dental-deep"><ArrowLeft size={17} />Back to home</Link>
          <div className="mb-6 flex items-center gap-3 lg:hidden"><span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-dental-deep text-white"><Stethoscope size={20} /></span><span className="text-lg font-bold text-dental-deep">DentCare</span></div>
          {selected ? <>
            <button type="button" onClick={changeRole} className="mb-5 inline-flex min-h-11 items-center gap-2 rounded-full px-1 text-sm font-semibold text-dental-accent transition hover:text-primary-700"><ArrowLeft size={16} />Change role</button>
            <div className="mb-4 flex items-center gap-3 rounded-2xl border border-dental-border bg-white p-3.5 shadow-sm">
              <span className="flex h-11 w-11 items-center justify-center rounded-full bg-dental-primary-soft text-dental-accent"><selected.Icon size={21} /></span>
              <div><p className="text-[11px] font-semibold uppercase tracking-[.12em] text-dental-slate">Selected workspace</p><p className="text-sm font-semibold text-dental-deep">{selected.label}</p></div>
            </div>
            <h2 className="font-display text-[30px] font-normal leading-tight text-dental-deep">Welcome back</h2>
            <p className="mt-2 text-sm leading-6 text-dental-slate">Sign in with your DentCare account. Your assigned role controls workspace access.</p>
            <div className="mt-5">
              {clerkSignedIn ? authError ? (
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
                fallbackRedirectUrl="/dashboard"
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
              )}
            </div>
          </> : <>
            <p className="eyebrow">Secure clinic workspace</p>
            <h2 className="mt-2 font-display text-[30px] font-normal leading-tight text-dental-deep sm:text-[34px]">Welcome to DentCare</h2>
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
