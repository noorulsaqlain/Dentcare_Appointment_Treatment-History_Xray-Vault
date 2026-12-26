import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Bell, ChevronDown, Clock3, Menu, Search, UserRound } from 'lucide-react';
import { format, isValid, parseISO } from 'date-fns';
import { useAuth } from '../context/AuthContext';
import { appointmentService, patientService } from '../services/api';
import { Avatar } from '../components/common';

const labels = {
  dashboard: 'Dashboard', patients: 'Patients', appointments: 'Appointments', treatments: 'Treatments',
  'xray-vault': 'X-Ray Vault', billing: 'Billing', 'ai-assistant': 'AI Assistant', admin: 'Users',
  'audit-log': 'Audit Log', profile: 'Profile', 'my-appointments': 'My Appointments',
  'my-treatments': 'My Treatments', 'my-xrays': 'My X-Rays', 'my-invoices': 'My Invoices',
};
const list = (response) => {
  const data = response?.data?.data ?? response?.data ?? response;
  return Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];
};
const formatDate = (value) => {
  const date = typeof value === 'string' ? parseISO(value) : new Date(value);
  return isValid(date) ? format(date, 'EEE, MMM d') : 'Date not set';
};

export default function Navbar({ onMenu }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [profileOpen, setProfileOpen] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [mobileSearchOpen, setMobileSearchOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [matches, setMatches] = useState([]);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState('');
  const [appointments, setAppointments] = useState([]);
  const [appointmentsLoading, setAppointmentsLoading] = useState(false);
  const searchRef = useRef(null);
  const mobileSearchRef = useRef(null);
  const role = user?.role === 'admin' ? 'administrator' : user?.role || 'patient';
  const canSearchPatients = role !== 'patient';
  const path = location.pathname.split('/').filter(Boolean);
  const currentTitle = labels[path[0]] || 'Page';
  const crumbs = useMemo(() => path.map((segment, index) => ({
    title: labels[segment] || decodeURIComponent(segment),
    to: `/${path.slice(0, index + 1).join('/')}`,
  })), [path.join('/')]);

  useEffect(() => {
    if (!canSearchPatients || query.trim().length < 2) { setMatches([]); setSearchError(''); return undefined; }
    let live = true;
    const timer = window.setTimeout(async () => {
      setSearching(true); setSearchError('');
      try { const result = await patientService.getAll({ search: query.trim(), page: 1, limit: 5 }); if (live) setMatches(list(result)); }
      catch { if (live) setSearchError('Search could not load. Try again.'); }
      finally { if (live) setSearching(false); }
    }, 280);
    return () => { live = false; window.clearTimeout(timer); };
  }, [canSearchPatients, query]);

  useEffect(() => {
    if (!mobileSearchOpen) return undefined;
    mobileSearchRef.current?.focus();
    const onKeyDown = (event) => { if (event.key === 'Escape') { setMobileSearchOpen(false); setQuery(''); } };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [mobileSearchOpen]);

  const loadAppointments = async () => {
    setAppointmentsLoading(true);
    try {
      const result = await appointmentService.getAll({});
      const now = Date.now();
      const next = list(result).filter((item) => ['scheduled', 'confirmed'].includes(String(item.status).toLowerCase()) && new Date(item.date).getTime() >= now).sort((a, b) => new Date(a.date) - new Date(b.date)).slice(0, 5);
      setAppointments(next);
    } catch { setAppointments([]); }
    finally { setAppointmentsLoading(false); }
  };

  const goToPatient = (patient) => { setQuery(''); setMatches([]); setMobileSearchOpen(false); navigate(`/patients/${patient._id || patient.id}`); };
  const searchResults = query.trim().length >= 2 && <div className="z-40 overflow-hidden rounded-2xl border border-dental-border bg-white p-2 shadow-xl" role="listbox" aria-label="Patient search results">
    {searching ? <p className="px-3 py-4 text-sm text-dental-slate">Searching…</p> : searchError ? <p role="alert" className="px-3 py-4 text-sm text-rose-700">{searchError}</p> : matches.length ? matches.map((patient) => <button type="button" role="option" aria-selected="false" key={patient._id || patient.id} onClick={() => goToPatient(patient)} className="flex min-h-12 w-full items-center gap-3 rounded-xl px-3 py-2 text-left hover:bg-dental-porcelain"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-dental-mint text-xs font-bold text-dental-deep">{`${patient.firstName?.[0] || ''}${patient.lastName?.[0] || ''}` || 'PT'}</span><span className="min-w-0"><span className="block truncate text-sm font-medium text-dental-ink">{`${patient.firstName || ''} ${patient.lastName || ''}`.trim() || patient.name || 'Patient'}</span><span className="block truncate text-xs text-dental-slate">{patient.phone || patient.email || patient.patientNumber || ''}</span></span></button>) : <p className="px-3 py-4 text-sm text-dental-slate">No patients match this search.</p>}
  </div>;
  const name = user?.name || 'Your account';

  return <header className="sticky top-0 z-30 flex min-h-[76px] items-center justify-between gap-3 border-b border-dental-border bg-white/95 px-4 backdrop-blur sm:px-6 xl:px-8">
    <div className="flex min-w-0 items-center gap-3">
      <button type="button" onClick={onMenu} className="icon-button lg:hidden" aria-label="Open navigation"><Menu size={21} /></button>
      <div className="min-w-0">
        <p className="truncate text-lg font-semibold tracking-tight text-dental-deep sm:text-xl">{currentTitle}</p>
        {path.length > 1 && <nav aria-label="Breadcrumb" className="mt-0.5 hidden items-center gap-1.5 text-xs text-dental-slate sm:flex">
          <Link to="/dashboard" className="hover:text-dental-accent">Workspace</Link>{crumbs.map((crumb, index) => <React.Fragment key={crumb.to}><span aria-hidden="true">/</span>{index === crumbs.length - 1 ? <span className="truncate font-medium text-dental-ink">{crumb.title}</span> : <Link to={crumb.to} className="hover:text-dental-accent">{crumb.title}</Link>}</React.Fragment>)}
        </nav>}
      </div>
    </div>

    <div className="flex items-center gap-1.5 sm:gap-2">
      {canSearchPatients && <>
        <div ref={searchRef} className="relative hidden w-[clamp(190px,25vw,330px)] sm:block">
        <Search size={17} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" />
        <input className="control h-10 min-h-10 bg-slate-50 pl-10 pr-3" aria-label="Search patients" placeholder="Search patients" value={query} onChange={(event) => setQuery(event.target.value)} onFocus={() => setProfileOpen(false)} />
        {query.trim().length >= 2 && <div className="absolute right-0 top-[calc(100%+9px)] w-[min(360px,90vw)]">{searchResults}</div>}
        </div>
        <button type="button" className="icon-button sm:hidden" aria-label="Search patients" aria-expanded={mobileSearchOpen} onClick={() => { setMobileSearchOpen((open) => !open); setProfileOpen(false); setAlertsOpen(false); }}><Search size={19} /></button>
        {mobileSearchOpen && <div className="absolute left-3 right-3 top-[calc(100%+8px)] z-50 rounded-2xl border border-dental-border bg-white p-3 shadow-xl sm:hidden"><div className="relative"><Search size={17} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input ref={mobileSearchRef} className="control pl-10" aria-label="Search patients" placeholder="Name, phone, email, or patient number" value={query} onChange={(event) => setQuery(event.target.value)} /></div>{query.trim().length >= 2 && <div className="mt-2 max-h-72 overflow-y-auto">{searchResults}</div>}</div>}
      </>}
      <div className="relative">
        <button type="button" onClick={() => { setAlertsOpen((open) => !open); setProfileOpen(false); if (!alertsOpen) loadAppointments(); }} className="icon-button relative" aria-label="Upcoming appointments" aria-haspopup="true" aria-expanded={alertsOpen}><Bell size={19} />{appointments.length > 0 && <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-dental-accent ring-2 ring-white" />}</button>
        {alertsOpen && <div className="absolute right-0 top-[calc(100%+12px)] z-40 w-[min(360px,92vw)] overflow-hidden rounded-2xl border border-dental-border bg-white shadow-xl"><div className="border-b border-dental-border px-4 py-3"><p className="text-sm font-semibold text-dental-deep">Upcoming appointments</p><p className="mt-0.5 text-xs text-dental-slate">Your next scheduled visits</p></div><div className="max-h-80 overflow-y-auto p-2">{appointmentsLoading ? <p className="px-3 py-5 text-sm text-dental-slate">Loading appointments…</p> : appointments.length ? appointments.map((item) => <Link key={item._id || item.id} to={role === 'patient' ? '/my-appointments' : '/appointments'} onClick={() => setAlertsOpen(false)} className="flex gap-3 rounded-xl px-3 py-3 hover:bg-dental-porcelain"><span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><Clock3 size={17} /></span><span className="min-w-0"><span className="block truncate text-sm font-medium text-dental-ink">{item.type || 'Dental appointment'}</span><span className="mt-0.5 block text-xs text-dental-slate">{formatDate(item.date)}{item.time ? ` · ${item.time}` : ''}</span></span></Link>) : <div className="px-4 py-7 text-center"><p className="text-sm font-medium text-dental-ink">No upcoming appointments</p><Link to={role === 'patient' ? '/my-appointments' : '/appointments'} onClick={() => setAlertsOpen(false)} className="mt-2 inline-block text-xs font-semibold text-dental-accent hover:underline">View appointments</Link></div>}</div></div>}
      </div>
      <div className="relative">
        <button type="button" onClick={() => { setProfileOpen((open) => !open); setAlertsOpen(false); }} className="flex min-h-11 items-center gap-2 rounded-full p-1 pr-1.5 transition hover:bg-dental-porcelain" aria-haspopup="true" aria-expanded={profileOpen} aria-label="Open account menu"><Avatar name={name} src={user?.avatar} size="sm" shape="rounded-full" /><ChevronDown size={15} className="hidden text-dental-slate sm:block" /></button>
        {profileOpen && <div className="absolute right-0 top-[calc(100%+12px)] z-40 w-56 overflow-hidden rounded-2xl border border-dental-border bg-white p-2 shadow-xl"><div className="border-b border-dental-border px-3 py-2.5"><p className="truncate text-sm font-semibold text-dental-ink">{name}</p><p className="truncate text-xs capitalize text-dental-slate">{role === 'administrator' ? 'Admin' : role}</p></div><Link to="/profile" onClick={() => setProfileOpen(false)} className="mt-1 flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-dental-ink hover:bg-dental-porcelain"><UserRound size={17} />Profile</Link><button type="button" onClick={logout} className="flex min-h-11 w-full items-center gap-2 rounded-xl px-3 text-left text-sm text-rose-700 hover:bg-rose-50">Sign out</button></div>}
      </div>
    </div>
  </header>;
}
