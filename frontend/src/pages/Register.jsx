import React, { useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { SignUp } from '@clerk/clerk-react';
import { ArrowLeft } from 'lucide-react';
import BrandLogo from '../components/common/BrandLogo';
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
      <Link to="/" className="relative z-10 flex items-center gap-3"><BrandLogo className="h-12 w-12" /><span><span className="block text-xl font-bold">DentCare</span></span></Link>
      <div className="relative z-10 my-12"><h1 className="mt-3 max-w-lg text-4xl font-bold leading-tight tracking-tight">Patient account</h1><p className="mt-5 max-w-lg text-base leading-7 text-teal-50/75">Create an account to manage appointments and view your care records.</p></div>
      <div className="relative z-10 border-t border-white/10 pt-5 text-xs text-teal-100/60">© {new Date().getFullYear()} DentCare</div>
    </aside>
    <section className="flex min-h-screen items-center justify-center px-4 py-8 sm:px-8 lg:px-12 xl:px-20"><div className="w-full max-w-[540px]"><Link to="/" className="mb-7 inline-flex min-h-11 items-center gap-2 text-sm font-medium text-dental-slate hover:text-dental-deep"><ArrowLeft size={17} />Back to home</Link><div className="mb-7 flex items-center gap-3 lg:hidden"><BrandLogo className="h-10 w-10" /><span className="text-lg font-bold text-dental-deep">DentCare</span></div><h2 className="mt-3 text-3xl font-bold tracking-tight text-dental-deep">Create your account</h2><p className="mb-7 mt-2 text-sm leading-6 text-dental-slate">New accounts begin with patient access. Clinic staff permissions are managed by your clinic.</p><SignUp routing="path" path="/register" signInUrl="/login" fallbackRedirectUrl="/dashboard" appearance={appearance} /></div></section>
  </main>;
}
