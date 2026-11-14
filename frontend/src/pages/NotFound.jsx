import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, SearchX, ShieldX } from 'lucide-react';

export function AccessDenied() {
  return <main className="page-shell flex min-h-[80vh] items-center justify-center"><section className="panel max-w-xl p-8 text-center sm:p-12"><span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-50 text-amber-700"><ShieldX size={30} /></span><p className="mt-6 text-sm font-semibold uppercase tracking-[.16em] text-dental-accent">403 · Access denied</p><h1 className="mt-2 text-3xl font-bold tracking-tight text-dental-deep">This page isn’t available for your role</h1><p className="mx-auto mt-3 max-w-md text-sm leading-6 text-dental-slate">Your account does not have permission to open this workspace. Patient records and protected tools remain restricted.</p><Link to="/dashboard" className="btn-primary mt-7"><ArrowLeft size={16} />Return to dashboard</Link></section></main>;
}

export default function NotFound() {
  return <main className="page-shell flex min-h-[80vh] items-center justify-center"><section className="panel max-w-xl p-8 text-center sm:p-12"><span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-dental-mint text-dental-accent"><SearchX size={30} /></span><p className="mt-6 text-sm font-semibold uppercase tracking-[.16em] text-dental-accent">404 · Page not found</p><h1 className="mt-2 text-3xl font-bold tracking-tight text-dental-deep">We couldn’t find that page</h1><p className="mx-auto mt-3 max-w-md text-sm leading-6 text-dental-slate">The link may be outdated or the page may have moved.</p><Link to="/dashboard" className="btn-primary mt-7"><ArrowLeft size={16} />Return to dashboard</Link></section></main>;
}
