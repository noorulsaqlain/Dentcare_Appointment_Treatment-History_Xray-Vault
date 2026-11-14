import React, { useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { SignUp } from '@clerk/clerk-react';
import { ArrowLeft, CalendarCheck2, Image, ShieldCheck, Stethoscope } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const appearance = {
  variables: { colorPrimary: 'var(--dc-accent)', colorText: 'var(--dc-deep)', colorTextSecondary: 'var(--dc-muted)', borderRadius: '0.85rem' },
  elements: {
    card: 'w-full rounded-2xl border border-slate-200 bg-white p-5 shadow-card sm:p-7',
    formButtonPrimary: 'min-h-11 rounded-xl font-semibold shadow-sm transition hover:brightness-95',
    headerTitle: 'text-2xl font-bold tracking-tight',
    headerSubtitle: 'text-sm',
    socialButtonsBlockButton: 'min-h-11 rounded-xl border-slate-200 transition hover:bg-slate-50',
    formFieldInput: 'min-h-11 rounded-xl',
    footerActionLink: 'font-semibold',
  },
};

export default function Register() {
  const navigate = useNavigate();
  const { isAuthenticated, loading } = useAuth();
  useEffect(() => { if (!loading && isAuthenticated) navigate('/dashboard', { replace: true }); }, [isAuthenticated, loading, navigate]);

  return <main className="grid min-h-screen bg-dental-porcelain lg:grid-cols-[minmax(340px,.92fr)_1.08fr]">
    <aside className="relative hidden min-h-screen flex-col justify-between overflow-hidden bg-gradient-to-br from-dental-deep to-dental-deep px-10 py-10 text-white lg:flex xl:px-14">
      <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-dental-accent/20 blur-3xl" />
      <Link to="/" className="relative z-10 flex items-center gap-3"><span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-dental-accent"><Stethoscope size={24} /></span><span><span className="block text-xl font-bold">DentCare</span><span className="block text-xs text-teal-100/70">Dental care, connected</span></span></Link>
      <div className="relative z-10 my-12"><p className="eyebrow text-teal-200">Patient access</p><h1 className="mt-3 max-w-lg text-4xl font-bold leading-tight tracking-tight">Your care history, ready when you need it.</h1><p className="mt-5 max-w-lg text-base leading-7 text-teal-50/75">Create a patient account to keep appointments, treatments, imaging, and invoices close at hand.</p><div className="mt-10 space-y-3">{[[ShieldCheck, 'Secure sign-in'], [CalendarCheck2, 'Appointment history'], [Image, 'Your imaging records']].map(([Icon, label]) => <div key={label} className="flex items-center gap-3 text-sm font-medium text-teal-50"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/10 text-teal-100"><Icon size={18} /></span>{label}</div>)}</div></div>
      <div className="relative z-10 border-t border-white/10 pt-5 text-xs text-teal-100/60">© {new Date().getFullYear()} DentCare</div>
    </aside>
    <section className="flex min-h-screen items-center justify-center px-4 py-8 sm:px-8 lg:px-12 xl:px-20"><div className="w-full max-w-[540px]"><Link to="/" className="mb-7 inline-flex min-h-11 items-center gap-2 text-sm font-medium text-dental-slate hover:text-dental-deep"><ArrowLeft size={17} />Back to home</Link><div className="mb-7 flex items-center gap-3 lg:hidden"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-dental-deep text-white"><Stethoscope size={20} /></span><span className="text-lg font-bold text-dental-deep">DentCare</span></div><p className="eyebrow">Patient account</p><h2 className="mt-3 text-3xl font-bold tracking-tight text-dental-deep">Create your account</h2><p className="mb-7 mt-2 text-sm leading-6 text-dental-slate">New accounts begin with patient access. Clinic staff permissions are managed by your clinic.</p><SignUp routing="path" path="/register" signInUrl="/login" fallbackRedirectUrl="/dashboard" appearance={appearance} /></div></section>
  </main>;
}
