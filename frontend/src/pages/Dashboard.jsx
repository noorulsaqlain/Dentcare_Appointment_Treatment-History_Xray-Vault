import React, { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, AlertTriangle, ArrowRight, CalendarCheck2, CalendarDays, Clock3, CreditCard, Image, Plus, RotateCw, ShieldCheck, Sparkles, UserPlus, UsersRound, WalletCards } from 'lucide-react';
import { format, isValid, parseISO, startOfDay, endOfDay } from 'date-fns';
import { toast } from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';
import { appointmentService, auditService, dashboardService, getApiErrorMessage, invoiceService, notificationService, patientService, treatmentService } from '../services/api';
import { Badge, DataTable, EmptyState, LoadingSpinner, StatsCard } from '../components/common';
import DoctorAvailability from './DoctorAvailability';
import { formatPKR } from '../utils/currency';

const DashboardCharts = lazy(() => import('./DashboardCharts'));
const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const asList = (response) => { const value = unwrap(response); return Array.isArray(value) ? value : []; };
const todayRange = () => ({ page: 1, limit: 100, startDate: format(startOfDay(new Date()), "yyyy-MM-dd'T'HH:mm:ss"), endDate: format(endOfDay(new Date()), "yyyy-MM-dd'T'HH:mm:ss") });
const displayDate = (value, pattern = 'h:mm a') => { const date = value ? (typeof value === 'string' && !value.includes('T') ? parseISO(`${value}T00:00:00`) : new Date(value)) : null; return date && isValid(date) ? format(date, pattern) : 'Time pending'; };
const patientName = (patient) => patient?.fullName || `${patient?.firstName || ''} ${patient?.lastName || ''}`.trim() || patient?.name || 'Patient';
const doctorName = (name) => String(name || '').replace(/^\s*(?:dr\.?\s*)+/i, '').trim() || 'there';
const currency = formatPKR;
const friendlyRole = (role) => ({ administrator: 'Admin', dentist: 'Doctor', receptionist: 'Receptionist', patient: 'Patient' }[role] || 'Clinic');

function QuickLink({ to, icon: Icon, label, secondary = false }) {
  return <Link to={to} className={`flex min-h-[72px] items-center gap-3 rounded-2xl border p-4 transition hover:-translate-y-0.5 hover:shadow-md ${secondary ? 'border-dental-border bg-white hover:border-dental-accent/40' : 'border-dental-mint bg-dental-mint/60 hover:bg-dental-mint'}`}><span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white text-dental-accent"><Icon size={19} /></span><span className="min-w-0 flex-1 text-sm font-semibold text-dental-deep">{label}</span><ArrowRight size={16} className="text-dental-accent" /></Link>;
}

function Timeline({ appointments, loading, error, retry, doctorMode = false, onStatus, busyAppointment = '' }) {
  if (loading) return <div className="panel space-y-3 p-5">{[1, 2, 3].map((i) => <div key={i} className="skeleton h-16 w-full" />)}</div>;
  if (error) return <div className="panel flex flex-col items-center p-8 text-center"><p className="text-sm text-rose-700">{error}</p><button className="btn-secondary mt-3" type="button" onClick={retry}><RotateCw size={15} />Retry</button></div>;
  if (!appointments.length) return <EmptyState icon={CalendarDays} title="Your day is clear" description="Appointments scheduled for today will appear here." />;
  const ordered = [...appointments].sort((a, b) => String(a.startTime || '').localeCompare(String(b.startTime || '')));
  return <div className="relative space-y-3">{ordered.map((item) => { const status = String(item.status || '').toLowerCase(); const id = item._id || item.id; return <article key={id} className="panel flex gap-4 p-4 sm:p-5"><div className="w-[70px] shrink-0 border-r border-dental-border pr-3 text-right"><p className="text-sm font-semibold text-dental-deep">{item.startTime || displayDate(item.date)}</p><p className="mt-1 text-[11px] text-dental-slate">{item.endTime || ''}</p></div><div className="min-w-0 flex-1"><div className="flex flex-wrap items-start justify-between gap-2"><div><h3 className="truncate text-sm font-semibold text-dental-ink">{patientName(item.patient)}</h3><p className="mt-1 text-xs text-dental-slate">{item.type || 'Dental visit'}{item.dentist?.name ? ` · Dr. ${item.dentist.name}` : ''}</p></div><Badge status={status} size="sm" /></div>{doctorMode && item.patient?.allergies?.length > 0 && <div className="mt-3 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800"><AlertTriangle size={14} className="mt-0.5 shrink-0" /><span><b>Allergy alert:</b> {item.patient.allergies.join(', ')}</span></div>}{doctorMode && ['scheduled', 'confirmed'].includes(status) && <div className="mt-3 flex gap-2">{status === 'scheduled' && <button className="btn-secondary min-h-9 px-3 text-xs" type="button" disabled={busyAppointment === id} onClick={() => onStatus(item, 'confirmed')}>Confirm</button>}{status === 'confirmed' && <button className="btn-secondary min-h-9 px-3 text-xs" type="button" disabled={busyAppointment === id} onClick={() => onStatus(item, 'completed')}>Complete</button>}<button className="btn-ghost min-h-9 px-3 text-xs" type="button" disabled={busyAppointment === id} onClick={() => onStatus(item, 'no-show')}>No-show</button></div>}</div></article>; })}</div>;
}

export default function Dashboard() {
  const { user } = useAuth();
  const role = user?.role === 'admin' ? 'administrator' : user?.role || 'patient';
  const [loading, setLoading] = useState(true);
  const [errors, setErrors] = useState({});
  const [stats, setStats] = useState(null);
  const [appointments, setAppointments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [treatments, setTreatments] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [revenue, setRevenue] = useState([]);
  const [appointmentStatuses, setAppointmentStatuses] = useState([]);
  const [auditEvents, setAuditEvents] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [availabilitySaving, setAvailabilitySaving] = useState(false);
  const [busyAppointment, setBusyAppointment] = useState('');

  const load = useCallback(async () => {
    setLoading(true); setErrors({});
    const results = {};
    const safe = async (key, request, setter) => {
      try { const value = unwrap(await request); setter(value); }
      catch (err) { results[key] = getApiErrorMessage(err, 'This section could not be loaded.'); setter(null); }
    };
    const range = todayRange();
    if (role === 'administrator') {
      await Promise.all([
        safe('stats', dashboardService.getStats(), setStats),
        safe('appointments', dashboardService.getRecentAppointments(), (value) => setAppointments(Array.isArray(value) ? value : [])),
        safe('revenue', dashboardService.getRevenueTrends(), (value) => setRevenue(Array.isArray(value) ? value : [])),
        safe('statuses', dashboardService.getAppointmentsByStatus(), (value) => setAppointmentStatuses(Array.isArray(value) ? value : [])),
        safe('audit', auditService.getAll({ page: 1, limit: 5 }), (value) => setAuditEvents(Array.isArray(value) ? value : [])),
      ]);
    } else if (role === 'dentist') {
      await Promise.all([
        safe('appointments', appointmentService.getAll(range), (value) => setAppointments(Array.isArray(value) ? value : [])),
        safe('treatments', treatmentService.getAll({ status: 'planned', page: 1, limit: 10 }), (value) => setTreatments(Array.isArray(value) ? value : [])),
      ]);
    } else if (role === 'receptionist') {
      await Promise.all([
        safe('appointments', appointmentService.getAll(range), (value) => setAppointments(Array.isArray(value) ? value : [])),
        safe('patients', patientService.getAll({ page: 1, limit: 5, sort: 'createdAt', order: 'desc' }), (value) => setPatients(Array.isArray(value) ? value : [])),
        safe('invoices', invoiceService.getAll({ page: 1, limit: 100 }), (value) => setInvoices(Array.isArray(value) ? value : [])),
      ]);
    } else {
      let ownPatient = null;
      await Promise.all([
        safe('patient', patientService.getAll({ page: 1, limit: 1 }), (value) => { ownPatient = Array.isArray(value) ? value[0] : null; }),
        safe('appointments', appointmentService.getAll({ page: 1, limit: 100 }), (value) => setAppointments(Array.isArray(value) ? value : [])),
        safe('invoices', invoiceService.getAll({ page: 1, limit: 100 }), (value) => setInvoices(Array.isArray(value) ? value : [])),
        safe('notifications', notificationService.getAll({ page: 1, limit: 5 }), (value) => setNotifications(Array.isArray(value) ? value : [])),
      ]);
      if (ownPatient?._id || ownPatient?.id) {
        await Promise.all([
          safe('treatments', treatmentService.getByPatient(ownPatient._id || ownPatient.id), (value) => setTreatments(Array.isArray(value) ? value : [])),
        ]);
      }
    }
    setErrors(results); setLoading(false);
  }, [role]);
  useEffect(() => { load(); }, [load]);

  const upcomingAppointments = useMemo(() => appointments.filter((item) => ['scheduled', 'confirmed'].includes(String(item.status).toLowerCase()) && new Date(item.date).getTime() >= startOfDay(new Date()).getTime()).sort((a, b) => new Date(a.date) - new Date(b.date)), [appointments]);
  const outstandingInvoices = useMemo(() => invoices.filter((invoice) => Number(invoice.balance) > 0), [invoices]);
  const greeting = new Date().getHours() < 12 ? 'Good morning' : new Date().getHours() < 18 ? 'Good afternoon' : 'Good evening';

  const updateStatus = async (appointment, nextStatus) => {
    const id = appointment._id || appointment.id;
    setBusyAppointment(id);
    try { await appointmentService.updateStatus(id, nextStatus); toast.success(`Appointment marked ${nextStatus.replace('-', ' ')}.`); await load(); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Appointment status could not be updated.')); }
    finally { setBusyAppointment(''); }
  };
  const setCheckIn = async (appointment, next) => {
    const id = appointment._id || appointment.id;
    setBusyAppointment(id);
    try { await appointmentService.setCheckIn(id, next); toast.success(next === 'checked-in' ? 'Patient checked in.' : 'Check-in cleared.'); await load(); }
    catch (error) { toast.error(getApiErrorMessage(error, 'Check-in status could not be updated.')); }
    finally { setBusyAppointment(''); }
  };
  const markNotificationRead = async (notification) => {
    const id = notification._id || notification.id;
    try { await notificationService.markRead(id); setNotifications((current) => current.map((item) => (item._id || item.id) === id ? { ...item, read: true } : item)); }
    catch (error) { toast.error(getApiErrorMessage(error, 'Notification could not be marked as read.')); }
  };
  const appointmentColumns = [
    { key: 'patient', label: 'Patient', sortable: false, render: (value) => <span className="font-semibold">{patientName(value)}</span> },
    { key: 'date', label: 'Date & time', sortable: false, render: (value, row) => <span>{displayDate(value, 'MMM d, yyyy')}<span className="block text-xs text-dental-slate">{row.startTime || ''}{row.endTime ? ` – ${row.endTime}` : ''}</span></span> },
    { key: 'dentist', label: 'Dentist', sortable: false, render: (value) => value?.name || 'Unassigned' },
    { key: 'status', label: 'Status', sortable: false, render: (value) => <Badge status={value} /> },
  ];

  if (loading) return <div className="page-shell space-y-6"><div className="skeleton h-12 w-1/3" /><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[1, 2, 3, 4].map((item) => <div className="panel p-6" key={item}><div className="skeleton h-4 w-1/2" /><div className="skeleton mt-5 h-8 w-1/3" /></div>)}</div><div className="panel p-6"><div className="skeleton h-52 w-full" /></div></div>;

  if (role === 'administrator') return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">{greeting}, {user?.name?.split(' ')[0] || 'Admin'}</h1><p className="page-subtitle">Here’s what is happening across your practice today.</p></div><Link to="/appointments" className="btn-secondary"><CalendarDays size={16} />View schedule</Link></div>
    <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><StatsCard title="Patients" value={stats?.totalPatients ?? '—'} icon={UsersRound} color="primary" detail="Records in the clinic" /><StatsCard title="Today’s appointments" value={stats?.totalAppointmentsToday ?? '—'} icon={CalendarCheck2} color="secondary" detail="Scheduled for today" /><StatsCard title="Monthly revenue" value={stats ? currency(stats.monthlyRevenue) : '—'} icon={WalletCards} color="success" detail="Payments recorded this month" /><StatsCard title="Active treatments" value={stats?.activeTreatments ?? '—'} icon={Activity} color="warning" detail="Planned or in progress" /></div>
    {errors.stats && <div role="alert" className="mb-5 flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"><span>{errors.stats}</span><button type="button" onClick={load} className="btn-secondary min-h-9 px-3"><RotateCw size={14} />Retry</button></div>}
    <section className="panel panel-pad mb-5" aria-label="Appointment summary">
      <h2 className="section-heading mb-4">Appointment summary</h2>
      <div className="grid gap-4 sm:grid-cols-3">
        <div><p className="text-sm text-dental-slate">This week</p><p className="mt-1 text-2xl font-semibold text-dental-deep">{stats?.appointmentsThisWeek ?? '—'}</p></div>
        <div><p className="text-sm text-dental-slate">This month</p><p className="mt-1 text-2xl font-semibold text-dental-deep">{stats?.appointmentsThisMonth ?? '—'}</p></div>
        <div><p className="text-sm text-dental-slate">Monthly no-show rate</p><p className="mt-1 text-2xl font-semibold text-dental-deep">{stats?.monthlyNoShowRate == null ? '—' : `${stats.monthlyNoShowRate}%`}</p><p className="text-xs text-dental-slate">Of completed and no-show visits</p></div>
      </div>
    </section>
    <Suspense fallback={<div className="grid gap-5 xl:grid-cols-2"><div className="panel h-80 animate-pulse" /><div className="panel h-80 animate-pulse" /></div>}><DashboardCharts revenue={revenue} appointmentStatuses={appointmentStatuses} /></Suspense>
    <div className="mt-5 grid gap-5 xl:grid-cols-[1.25fr_.75fr]"><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Recent appointments</h2><Link to="/appointments" className="text-sm font-semibold text-dental-accent hover:underline">See all</Link></div>{errors.appointments ? <div className="panel p-5 text-sm text-rose-700">{errors.appointments}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : appointments.length ? <DataTable columns={appointmentColumns} data={appointments} searchable={false} emptyMessage="No recent appointments." /> : <EmptyState icon={CalendarDays} title="No appointments yet" description="New bookings will appear in this list." actionButton={<Link className="btn-primary" to="/appointments">Open appointments</Link>} />}</section><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Recent activity</h2><Link to="/audit-log" className="text-sm font-semibold text-dental-accent hover:underline">Audit log</Link></div>{errors.audit ? <div className="panel p-5 text-sm text-rose-700">{errors.audit}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : auditEvents.length ? <div className="panel divide-y divide-dental-border">{auditEvents.slice(0, 5).map((event) => <div key={event._id || `${event.action}-${event.timestamp}`} className="px-4 py-4"><p className="text-sm font-semibold text-dental-ink">{String(event.action || 'Activity').replaceAll('_', ' ')}</p><p className="mt-1 text-xs text-dental-slate">{event.userName || 'User'} · {event.entity || 'Record'} · {displayDate(event.timestamp, 'MMM d, h:mm a')}</p></div>)}</div> : <EmptyState icon={ShieldCheck} title="No recent activity" description="Recorded clinic changes will appear here." />}</section></div>
    <section className="mt-7"><h2 className="section-heading mb-3">Quick actions</h2><div className="grid gap-3 sm:grid-cols-3"><QuickLink to="/patients" icon={UserPlus} label="Add patient" /><QuickLink to="/appointments" icon={CalendarCheck2} label="Book appointment" /><QuickLink to="/ai-assistant" icon={Sparkles} label="AI symptom triage" /></div></section>
  </div>;

  if (role === 'dentist') {
    const next = upcomingAppointments[0];
    return <div className="page-shell animate-fade-in"><div className="page-header"><div><h1 className="page-heading">{greeting}, {doctorName(user?.name) === 'there' ? 'Doctor' : `Dr. ${doctorName(user?.name)}`}</h1><p className="page-subtitle">Your schedule and treatment follow-ups for today.</p></div><span className="inline-flex items-center gap-2 rounded-full border border-dental-border bg-white px-3 py-2 text-xs text-dental-slate"><Clock3 size={15} />{format(new Date(), 'EEEE, MMMM d')}</span></div>
      {next && <section className="mb-5 overflow-hidden rounded-2xl bg-dental-deep p-5 text-white sm:p-7"><div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between"><div><p className="text-xs font-semibold uppercase tracking-wider text-teal-100/70">Next patient</p><h2 className="mt-2 text-2xl font-semibold">{patientName(next.patient)}</h2><p className="mt-1 text-sm text-teal-50/75">{next.startTime || displayDate(next.date)} · {next.type || 'Dental visit'}</p></div><Link to={`/patients/${next.patient?._id || next.patientId}`} className="btn min-h-11 bg-white text-dental-deep hover:bg-dental-mint">Open patient record<ArrowRight size={16} /></Link></div>{next.patient?.allergies?.length > 0 && <p className="mt-5 flex items-start gap-2 rounded-xl border border-rose-200/20 bg-rose-400/15 px-3.5 py-3 text-sm text-rose-50"><AlertTriangle size={17} className="mt-0.5 shrink-0" /><span><b>Allergy alert:</b> {next.patient.allergies.join(', ')}</span></p>}</section>}
      <div className="grid gap-6 xl:grid-cols-[1.1fr_.9fr]"><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Today’s schedule</h2><Link to="/appointments" className="text-sm font-semibold text-dental-accent hover:underline">Full calendar</Link></div><Timeline appointments={appointments} loading={false} error={errors.appointments} retry={load} doctorMode onStatus={updateStatus} busyAppointment={busyAppointment} /></section><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Pending treatments</h2><Link to="/treatments" className="text-sm font-semibold text-dental-accent hover:underline">View all</Link></div>{errors.treatments ? <div className="panel p-5 text-sm text-rose-700">{errors.treatments}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : treatments.length ? <div className="panel divide-y divide-dental-border">{treatments.slice(0, 5).map((treatment) => <div key={treatment._id || treatment.id} className="flex items-center justify-between gap-3 px-4 py-4"><div className="min-w-0"><p className="truncate text-sm font-semibold text-dental-ink">{treatment.procedure || treatment.treatmentType}</p><p className="mt-1 truncate text-xs text-dental-slate">{patientName(treatment.patient)}{treatment.teethNumbers?.length ? ` · Teeth ${treatment.teethNumbers.join(', ')}` : ''}</p></div><Badge status={treatment.status} size="sm" /></div>)}</div> : <EmptyState icon={Activity} title="No pending treatments" description="Planned treatment work will show here." />}</section></div>
      <DoctorAvailability initialAvailability={user?.availability} />
      <section className="mt-7"><h2 className="section-heading mb-3">Quick links</h2><div className="grid gap-3 sm:grid-cols-3"><QuickLink to="/patients" icon={UsersRound} label="Find a patient" /><QuickLink to="/appointments" icon={CalendarDays} label="View appointments" /><QuickLink to="/xray-vault" icon={Image} label="Open X-Ray Vault" /></div></section></div>;
  }

  if (role === 'receptionist') return <div className="page-shell animate-fade-in"><div className="page-header"><div><h1 className="page-heading">{greeting}, {user?.name?.split(' ')[0] || 'there'}</h1><p className="page-subtitle">Today’s schedule, new registrations, and balances to follow up.</p></div><div className="flex gap-2"><Link to="/patients" className="btn-secondary"><UserPlus size={16} />Add patient</Link><Link to="/appointments" className="btn-primary"><Plus size={16} />Book visit</Link></div></div>
    <div className="mb-6 grid gap-4 sm:grid-cols-3"><StatsCard title="Today’s appointments" value={appointments.length} icon={CalendarCheck2} detail="Scheduled for today" /><StatsCard title="New registrations" value={patients.length} icon={UsersRound} color="secondary" detail="Recently registered patients" /><StatsCard title="Outstanding invoices" value={outstandingInvoices.length} icon={CreditCard} color="warning" detail="Invoices with a balance" /></div>
    <section className="mb-7"><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Today’s appointments</h2><Link to="/appointments" className="text-sm font-semibold text-dental-accent hover:underline">Full schedule</Link></div>{errors.appointments ? <div className="panel p-5 text-sm text-rose-700">{errors.appointments}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : appointments.length ? <div className="panel divide-y divide-dental-border">{[...appointments].sort((a, b) => String(a.startTime || '').localeCompare(String(b.startTime || ''))).map((item) => { const id = item._id || item.id; const status = String(item.status || '').toLowerCase(); return <div key={id} className="flex flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:px-5"><span className="w-20 shrink-0 text-sm font-semibold text-dental-accent">{item.startTime || 'Time TBD'}</span><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-dental-ink">{patientName(item.patient)}</p><p className="mt-1 text-xs text-dental-slate">{item.type || 'Appointment'} · {item.dentist?.name || 'Dentist'}</p></div><Badge status={status} /><div className="flex flex-wrap gap-2">{status === 'scheduled' && <><button type="button" className="btn-secondary min-h-10 px-3 text-xs" disabled={busyAppointment === id} onClick={() => updateStatus(item, 'confirmed')}>Confirm</button><button type="button" className="btn-ghost min-h-10 px-3 text-xs" disabled={busyAppointment === id} onClick={() => updateStatus(item, 'no-show')}>No-show</button></>}{status === 'confirmed' && <><button type="button" className="btn-secondary min-h-10 px-3 text-xs" disabled={busyAppointment === id} onClick={() => updateStatus(item, 'completed')}>Complete</button><button type="button" className="btn-ghost min-h-10 px-3 text-xs" disabled={busyAppointment === id} onClick={() => updateStatus(item, 'no-show')}>No-show</button></>}</div></div>; })}</div> : <EmptyState icon={CalendarDays} title="No appointments today" description="New bookings will appear on this schedule." actionButton={<Link className="btn-primary" to="/appointments">Open schedule</Link>} />}</section>
    <section className="panel mb-7 overflow-hidden"><div className="border-b border-dental-border px-4 py-4 sm:px-5"><h2 className="section-heading">Check-in and payment queue</h2><p className="mt-1 text-sm text-dental-slate">Track arrival and outstanding payment for today’s visits.</p></div>{appointments.length ? <div className="divide-y divide-dental-border">{appointments.filter((item) => !['cancelled', 'no-show'].includes(String(item.status || '').toLowerCase())).map((item) => { const id = item._id || item.id; const patientId = String(item.patient?._id || item.patientId || item.patient?.id || ''); const related = invoices.filter((invoice) => String(invoice.patient?._id || invoice.patientId || invoice.patient?.id || '') === patientId); const due = related.some((invoice) => Number(invoice.balance) > 0); const paid = related.some((invoice) => Number(invoice.balance) <= 0); const checked = item.checkInStatus === 'checked-in'; return <div key={id} className="flex flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center"><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-dental-ink">{patientName(item.patient)}</p><p className="mt-1 text-xs text-dental-slate">{item.startTime || 'Time pending'} · {item.type || 'Appointment'}</p></div><span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${checked ? 'bg-emerald-50 text-emerald-800' : 'bg-dental-porcelain text-dental-slate'}`}>{checked ? 'Checked in' : 'Not arrived'}</span><span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${due ? 'bg-amber-50 text-amber-800' : paid ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-100 text-slate-600'}`}>{due ? 'Payment due' : paid ? 'Paid' : 'No invoice'}</span><button type="button" className="btn-secondary min-h-10 px-3 text-xs" disabled={busyAppointment === id} onClick={() => setCheckIn(item, checked ? 'not-arrived' : 'checked-in')}>{checked ? 'Undo check-in' : 'Check in'}</button></div>; })}</div> : <p className="px-5 py-6 text-sm text-dental-slate">The queue will populate with today’s appointments.</p>}</section>
    <div className="grid gap-5 lg:grid-cols-2"><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">New registrations</h2><Link to="/patients" className="text-sm font-semibold text-dental-accent hover:underline">Patient list</Link></div>{errors.patients ? <div className="panel p-5 text-sm text-rose-700">{errors.patients}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : patients.length ? <div className="panel divide-y divide-dental-border">{patients.slice(0, 5).map((patient) => <Link key={patient._id || patient.id} to={`/patients/${patient._id || patient.id}`} className="flex items-center justify-between gap-3 px-4 py-3.5 hover:bg-dental-porcelain"><span className="truncate text-sm font-medium">{patientName(patient)}</span><span className="text-xs text-dental-slate">{displayDate(patient.createdAt, 'MMM d')}</span></Link>)}</div> : <EmptyState icon={UserPlus} title="No new registrations" description="Patient sign-ups will appear here." />}</section><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Unpaid invoices</h2><Link to="/billing" className="text-sm font-semibold text-dental-accent hover:underline">Billing</Link></div>{errors.invoices ? <div className="panel p-5 text-sm text-rose-700">{errors.invoices}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : outstandingInvoices.length ? <div className="panel divide-y divide-dental-border">{outstandingInvoices.slice(0, 5).map((invoice) => <div key={invoice._id || invoice.id} className="flex items-center justify-between gap-3 px-4 py-3.5"><div className="min-w-0"><p className="truncate text-sm font-semibold">{patientName(invoice.patient)}</p><p className="mt-1 text-xs text-dental-slate">{invoice.invoiceNumber || 'Invoice'}</p></div><span className="text-sm font-semibold text-amber-700">{currency(invoice.balance)}</span></div>)}</div> : <EmptyState icon={WalletCards} title="All balances are clear" description="Invoices with outstanding balances will appear here." />}</section></div></div>;

  const next = upcomingAppointments[0];
  const recentTreatment = treatments.slice(0, 3);
  return <div className="page-shell animate-fade-in"><div className="page-header"><div><h1 className="page-heading">{greeting}, {user?.name?.split(' ')[0] || 'there'}</h1><p className="page-subtitle">Your appointments and care records, all in one place.</p></div><Link to="/my-appointments" className="btn-primary"><CalendarCheck2 size={16} />My appointments</Link></div>
    {errors.patient && <div role="alert" className="mb-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">We couldn’t match this account to a patient record yet. Ask your clinic to connect your account to your chart.</div>}
    <section className="panel mb-5 overflow-hidden"><div className="flex items-center justify-between border-b border-dental-border px-4 py-3.5"><div><h2 className="section-heading">Notifications</h2><p className="mt-1 text-xs text-dental-slate">Appointment and clinic updates for your account.</p></div><span className="text-xs font-semibold text-dental-accent">{notifications.filter((item) => !item.read).length} unread</span></div>{errors.notifications ? <p className="px-4 py-4 text-sm text-rose-700">{errors.notifications}</p> : notifications.length ? <div className="divide-y divide-dental-border">{notifications.slice(0, 5).map((item) => <button key={item._id || item.id} type="button" onClick={() => !item.read && markNotificationRead(item)} className={`flex w-full items-start gap-3 px-4 py-3 text-left hover:bg-dental-porcelain ${item.read ? 'opacity-70' : ''}`}><span className={`mt-1 h-2 w-2 shrink-0 rounded-full ${item.read ? 'bg-slate-300' : 'bg-dental-accent'}`} /><span className="min-w-0 flex-1"><span className="block text-sm font-semibold text-dental-deep">{item.title}</span><span className="mt-1 block text-xs leading-5 text-dental-slate">{item.message}</span></span><span className="shrink-0 text-[11px] text-dental-slate">{displayDate(item.createdAt, 'MMM d')}</span></button>)}</div> : <p className="px-4 py-5 text-sm text-dental-slate">You’re all caught up. New appointment updates will appear here.</p>}</section>
    <div className="grid gap-5 xl:grid-cols-[1.1fr_.9fr]">
      {errors.appointments ? <div className="panel p-6 text-sm text-rose-700">{errors.appointments}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : next ? <section className="overflow-hidden rounded-2xl bg-dental-deep p-5 text-white sm:p-7"><p className="text-xs font-semibold uppercase tracking-wider text-teal-100/70">Next appointment</p><h2 className="mt-3 text-2xl font-semibold">{next.type || 'Dental visit'}</h2><p className="mt-2 text-sm text-teal-50/75">{displayDate(next.date, 'EEEE, MMMM d, yyyy')} · {next.startTime || ''}</p>{next.dentist?.name && <p className="mt-1 text-sm text-teal-50/75">With Dr. {next.dentist.name}</p>}<Link to="/my-appointments" className="btn mt-5 bg-white text-dental-deep hover:bg-dental-mint">View appointment<ArrowRight size={16} /></Link></section> : <EmptyState icon={CalendarDays} title="No upcoming appointment" description="Your upcoming visits will appear here once scheduled." actionButton={<Link to="/my-appointments" className="btn-primary">Request an appointment</Link>} />}
      {errors.invoices ? <div className="panel p-6 text-sm text-rose-700">{errors.invoices}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : outstandingInvoices.length ? <section className="panel panel-pad"><div className="mb-4 flex items-start justify-between"><div><p className="eyebrow">Billing</p><h2 className="section-heading mt-1">Outstanding balance</h2></div><WalletCards size={19} className="text-dental-accent" /></div>{outstandingInvoices.slice(0, 3).map((invoice) => <div key={invoice._id || invoice.id} className="flex items-center justify-between gap-4 border-t border-dental-border py-3"><div><p className="text-sm font-semibold text-dental-ink">{invoice.invoiceNumber || 'Invoice'}</p><p className="mt-1 text-xs text-dental-slate">Due {displayDate(invoice.dueDate, 'MMM d, yyyy')}</p></div><span className="text-sm font-bold text-amber-700">{currency(invoice.balance)}</span></div>)}<Link to="/my-invoices" className="mt-2 inline-flex min-h-10 items-center text-sm font-semibold text-dental-accent hover:underline">View invoices<ArrowRight size={15} className="ml-1" /></Link></section> : <EmptyState icon={CreditCard} title="No outstanding invoices" description="Your invoices and receipts are available in the portal." actionButton={<Link to="/my-invoices" className="btn-secondary">View invoices</Link>} />}
    </div>
    <div className="mt-7 grid gap-5 lg:grid-cols-2"><section><div className="mb-3 flex items-center justify-between"><h2 className="section-heading">Recent treatments</h2><Link to="/my-treatments" className="text-sm font-semibold text-dental-accent hover:underline">Treatment history</Link></div>{errors.treatments ? <div className="panel p-5 text-sm text-rose-700">{errors.treatments}<button type="button" className="ml-2 underline" onClick={load}>Retry</button></div> : recentTreatment.length ? <div className="panel divide-y divide-dental-border">{recentTreatment.map((treatment) => <div key={treatment._id || treatment.id} className="flex items-center justify-between gap-3 px-4 py-4"><div className="min-w-0"><p className="truncate text-sm font-semibold">{treatment.procedure || treatment.treatmentType}</p><p className="mt-1 text-xs text-dental-slate">{displayDate(treatment.createdAt, 'MMM d, yyyy')}</p></div><Badge status={treatment.status} size="sm" /></div>)}</div> : <EmptyState icon={Activity} title="No treatment history yet" description="Your completed and planned treatments will appear here." />}</section><section><h2 className="section-heading mb-3">Quick actions</h2><div className="grid gap-3 sm:grid-cols-2"><QuickLink to="/my-appointments" icon={CalendarDays} label="Request appointment" /><QuickLink to="/my-xrays" icon={Image} label="View scans" secondary /><QuickLink to="/ai-assistant" icon={Sparkles} label="Ask the dental assistant" /></div></section></div>
  </div>;
}
