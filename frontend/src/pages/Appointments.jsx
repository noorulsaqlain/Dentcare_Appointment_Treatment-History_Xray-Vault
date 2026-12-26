import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { addDays, addMinutes, endOfWeek, format, isAfter, isValid, parseISO, startOfDay, startOfWeek } from 'date-fns';
import { CalendarDays, CalendarPlus, Check, ChevronLeft, ChevronRight, List, Plus, RotateCw, UserRound, X } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { appointmentService, clinicService, getApiErrorMessage, patientService } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Badge, DataTable, EmptyState, LoadingSpinner, Modal } from '../components/common';
import { appointmentSchema, firstValidationMessage } from '../schemas/formSchemas';

const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const asList = (response) => { const value = unwrap(response); return Array.isArray(value) ? value : []; };
const dateOnly = (value) => format(value, "yyyy-MM-dd'T'HH:mm:ss");
const getDay = (value) => { const date = typeof value === 'string' ? parseISO(value) : new Date(value); return isValid(date) ? date : new Date(); };
const patientName = (patient) => patient?.fullName || `${patient?.firstName || ''} ${patient?.lastName || ''}`.trim() || patient?.name || 'Patient';
const nextTime = (time) => { const [hours, minutes] = String(time || '09:00').split(':').map(Number); return format(addMinutes(new Date(2000, 0, 1, hours || 0, minutes || 0), 30), 'HH:mm'); };

export default function Appointments({ patientPortal = false }) {
  const { user } = useAuth();
  const isPatient = patientPortal || user?.role === 'patient';
  const [appointments, setAppointments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [dentists, setDentists] = useState([]);
  const [services, setServices] = useState([]);
  const [availableGroups, setAvailableGroups] = useState([]);
  const [availabilityLoading, setAvailabilityLoading] = useState(false);
  const [availabilityReason, setAvailabilityReason] = useState('');
  const [patientSearch, setPatientSearch] = useState('');
  const [linkedPatient, setLinkedPatient] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [lookupError, setLookupError] = useState('');
  const [week, setWeek] = useState(startOfWeek(new Date(), { weekStartsOn: 1 }));
  const [view, setView] = useState('list');
  const [patientTab, setPatientTab] = useState('upcoming');
  const [filters, setFilters] = useState({ status: '', dentist: '' });
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedAppointment, setSelectedAppointment] = useState(null);
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState('');
  const [confirmTarget, setConfirmTarget] = useState(null);
  const [formError, setFormError] = useState('');
  const [form, setForm] = useState({ patientId: '', dentistId: '', serviceId: '', date: '', startTime: '', endTime: '', type: 'checkup', notes: '' });
  const [slotMinutes, setSlotMinutes] = useState(30);
  const selectedService = services.find((item) => (item._id || item.id) === form.serviceId);
  const serviceDuration = Number(selectedService?.durationMinutes || selectedAppointment?.duration || slotMinutes);

  const loadAppointments = useCallback(async () => {
    setLoading(true); setError('');
    const params = isPatient ? { page: 1, limit: 100 } : { page: 1, limit: 100, startDate: dateOnly(week), endDate: dateOnly(endOfWeek(week, { weekStartsOn: 1 })), ...(filters.status ? { status: filters.status } : {}), ...(filters.dentist ? { dentist: filters.dentist } : {}) };
    try { setAppointments(asList(await appointmentService.getAll(params))); }
    catch (err) { setError(getApiErrorMessage(err, 'Appointments could not be loaded.')); }
    finally { setLoading(false); }
  }, [isPatient, week, filters]);

  useEffect(() => { loadAppointments(); }, [loadAppointments]);
  useEffect(() => {
    if (!isModalOpen || !form.date) { setAvailableGroups([]); return undefined; }
    let active = true;
    setAvailabilityLoading(true);
    appointmentService.getAvailability(form.date, form.dentistId, selectedService?.durationMinutes || selectedAppointment?.duration)
      .then((response) => { if (active) { setAvailableGroups(asList(response)); if (response.duration) setSlotMinutes(response.duration); setAvailabilityReason(response.reason || ''); } })
      .catch((err) => { if (active) { setAvailableGroups([]); setFormError(getApiErrorMessage(err, 'Available times could not be loaded.')); } })
      .finally(() => { if (active) setAvailabilityLoading(false); });
    return () => { active = false; };
  }, [isModalOpen, form.date, form.dentistId, serviceDuration]);
  useEffect(() => {
    let mounted = true;
    const loadOptions = async () => {
      try {
        const result = await Promise.all(isPatient ? [patientService.getAll({ page: 1, limit: 1 }), appointmentService.getDentists(), clinicService.getServices()] : [patientService.getAll({ page: 1, limit: 100 }), appointmentService.getDentists(), clinicService.getServices()]);
        if (!mounted) return;
        const patientRows = asList(result[0]);
        if (isPatient) setLinkedPatient(patientRows[0] || null); else setPatients(patientRows);
        setDentists(asList(result[1]));
        setServices(asList(result[2]));
      } catch (err) { if (mounted) setLookupError(getApiErrorMessage(err, 'Patient and dentist lists could not be loaded.')); }
    };
    loadOptions();
    return () => { mounted = false; };
  }, [isPatient]);

  useEffect(() => {
    if (!isModalOpen || isPatient || selectedAppointment) return undefined;
    let active = true;
    const timer = window.setTimeout(() => {
      patientService.getAll({ page: 1, limit: 100, search: patientSearch.trim(), status: 'active' })
        .then(response => { if (active) setPatients(asList(response)); })
        .catch(err => { if (active) setFormError(getApiErrorMessage(err, 'Patient search failed.')); });
    }, 260);
    return () => { active = false; window.clearTimeout(timer); };
  }, [isModalOpen, isPatient, selectedAppointment, patientSearch]);

  const openModal = (appointment = null) => {
    setPatientSearch(''); setAvailabilityReason('');
    setSelectedAppointment(appointment);
    setFormError('');
    if (appointment) setForm({ patientId: appointment.patient?._id || appointment.patientId || '', dentistId: appointment.dentist?._id || appointment.dentistId || '', serviceId: appointment.serviceId || '', date: format(getDay(appointment.date), 'yyyy-MM-dd'), startTime: '', endTime: '', type: appointment.type || 'checkup', notes: appointment.notes || '' });
    else setForm({ patientId: isPatient ? linkedPatient?._id || linkedPatient?.id || '' : '', dentistId: user?.role === 'dentist' ? user.id : '', serviceId: services[0]?._id || services[0]?.id || '', date: format(isPatient ? addDays(new Date(), 1) : new Date(), 'yyyy-MM-dd'), startTime: '', endTime: '', type: 'checkup', notes: '' });
    setIsModalOpen(true);
  };
  const selectSlot = (dentistId, slot) => setForm((current) => ({ ...current, dentistId, startTime: slot.startTime, endTime: slot.endTime }));
  const saveAppointment = async (event) => {
    event.preventDefault(); setFormError('');
    if ((!isPatient && !form.patientId) || (isPatient && !linkedPatient)) { setFormError(isPatient ? 'Your patient account is not linked to a clinic record yet.' : 'Choose a patient to continue.'); return; }
    const validation = appointmentSchema.safeParse({ patientId: isPatient ? linkedPatient._id || linkedPatient.id : form.patientId, dentistId: form.dentistId || undefined, serviceId: form.serviceId || undefined, date: form.date, startTime: form.startTime, endTime: form.endTime || undefined, duration: serviceDuration, type: form.type, notes: form.notes });
    if (!validation.success) { setFormError(firstValidationMessage(validation)); return; }
    setSaving(true);
    try {
      const payload = validation.data;
      if (selectedAppointment && isPatient) await appointmentService.rescheduleMine(selectedAppointment._id || selectedAppointment.id, { dentistId: form.dentistId || undefined, date: form.date, startTime: form.startTime, duration: payload.duration });
      else if (selectedAppointment) await appointmentService.update(selectedAppointment._id || selectedAppointment.id, payload);
      else await appointmentService.create(payload);
      toast.success(isPatient ? selectedAppointment ? 'Appointment rescheduled.' : 'Appointment request sent.' : selectedAppointment ? 'Appointment updated.' : 'Appointment booked.');
      setIsModalOpen(false); setSelectedAppointment(null); await loadAppointments();
    } catch (err) { const message = getApiErrorMessage(err, 'The appointment could not be saved.'); setFormError(message); toast.error(message); }
    finally { setSaving(false); }
  };

  const updateStatus = async (appointment, status) => {
    setBusyId(appointment._id || appointment.id);
    try { await appointmentService.updateStatus(appointment._id || appointment.id, status); toast.success(`Appointment ${status.replace('-', ' ')}.`); await loadAppointments(); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Appointment status could not be updated.')); }
    finally { setBusyId(''); }
  };
  const cancelMine = async () => {
    if (!confirmTarget) return;
    setBusyId(confirmTarget._id || confirmTarget.id);
    try { await (isPatient ? appointmentService.cancelMine(confirmTarget._id || confirmTarget.id) : appointmentService.updateStatus(confirmTarget._id || confirmTarget.id, 'cancelled')); toast.success('Appointment cancelled.'); setConfirmTarget(null); await loadAppointments(); }
    catch (err) { toast.error(getApiErrorMessage(err, 'The appointment could not be cancelled.')); }
    finally { setBusyId(''); }
  };

  const appointmentsVisible = useMemo(() => {
    if (!isPatient) return appointments;
    const today = startOfDay(new Date());
    return appointments.filter((item) => {
      const date = getDay(item.date);
      const upcoming = ['scheduled', 'confirmed'].includes(String(item.status || '').toLowerCase()) && (isAfter(date, today) || format(date, 'yyyy-MM-dd') === format(today, 'yyyy-MM-dd'));
      return patientTab === 'upcoming' ? upcoming : !upcoming;
    }).sort((a, b) => getDay(a.date) - getDay(b.date));
  }, [appointments, isPatient, patientTab]);

  const columns = [
    { key: 'patient', label: 'Patient', sortable: false, render: (patient) => <span className="font-semibold text-dental-ink">{patientName(patient)}</span> },
    { key: 'dentist', label: 'Dentist', sortable: false, render: (dentist) => <span>{dentist?.name ? `Dr. ${dentist.name}` : 'Assigned dentist'}</span> },
    { key: 'date', label: 'Date & time', sortable: false, render: (value, row) => <span className="whitespace-nowrap font-medium">{format(getDay(value), 'MMM d, yyyy')}<span className="mt-1 block text-xs font-normal text-dental-slate">{row.startTime || 'Time TBD'}{row.endTime ? ` – ${row.endTime}` : ''}</span></span> },
    { key: 'type', label: 'Visit type', sortable: false, render: (value, row) => <span>{row.serviceName || String(value || 'checkup').replaceAll('-', ' ')}</span> },
    { key: 'status', label: 'Status', sortable: false, render: (value) => <Badge status={value} /> },
    { key: 'actions', label: 'Actions', sortable: false, render: (_, row) => { const status = String(row.status || '').toLowerCase(); const id = row._id || row.id; return <div className="flex min-w-[130px] flex-wrap gap-1">{!isPatient && status === 'scheduled' && <><button type="button" className="icon-button h-10 w-10 text-emerald-700" title="Confirm appointment" aria-label="Confirm appointment" disabled={busyId === id} onClick={() => updateStatus(row, 'confirmed')}><Check size={17} /></button><button type="button" className="icon-button h-10 w-10 text-amber-700" title="Mark no-show" aria-label="Mark no-show" disabled={busyId === id} onClick={() => updateStatus(row, 'no-show')}><X size={17} /></button></>}{!isPatient && status === 'confirmed' && <><button type="button" className="icon-button h-10 w-10 text-emerald-700" title="Mark complete" aria-label="Mark complete" disabled={busyId === id} onClick={() => updateStatus(row, 'completed')}><Check size={17} /></button><button type="button" className="icon-button h-10 w-10 text-amber-700" title="Mark no-show" aria-label="Mark no-show" disabled={busyId === id} onClick={() => updateStatus(row, 'no-show')}><X size={17} /></button></>}{isPatient && ['scheduled', 'confirmed'].includes(status) && <><button type="button" className="btn-ghost min-h-10 px-3 text-xs" disabled={busyId === id} onClick={() => openModal(row)}>Reschedule</button><button type="button" className="btn-ghost min-h-10 px-3 text-xs text-rose-700 hover:bg-rose-50" disabled={busyId === id} onClick={() => setConfirmTarget(row)}>Cancel</button></>}{!isPatient && ['scheduled', 'confirmed'].includes(status) && <button type="button" className="btn-ghost min-h-10 px-3 text-xs" onClick={() => openModal(row)} aria-label="Edit appointment">Edit</button>}{!isPatient && ['scheduled', 'confirmed'].includes(status) && <button type="button" className="btn-ghost min-h-10 px-3 text-xs text-rose-700" disabled={busyId === id} onClick={() => setConfirmTarget(row)}>Cancel</button>}</div>; } },
  ];
  const weekDays = Array.from({ length: 7 }, (_, index) => addDays(week, index));

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">{isPatient ? 'My appointments' : 'Appointments'}</h1><p className="page-subtitle">{isPatient ? 'Review upcoming visits and appointment history.' : 'Manage the weekly schedule and appointment status.'}</p></div><button type="button" className="btn-primary" onClick={() => openModal()}><CalendarPlus size={17} />{isPatient ? 'Request appointment' : 'Book appointment'}</button></div>

    {isPatient ? <div className="mb-5 inline-flex rounded-xl border border-dental-border bg-white p-1" role="tablist" aria-label="Appointment history"><button type="button" role="tab" aria-selected={patientTab === 'upcoming'} onClick={() => setPatientTab('upcoming')} className={`min-h-10 rounded-lg px-4 text-sm font-semibold ${patientTab === 'upcoming' ? 'bg-dental-deep text-white' : 'text-dental-slate hover:bg-dental-porcelain'}`}>Upcoming</button><button type="button" role="tab" aria-selected={patientTab === 'past'} onClick={() => setPatientTab('past')} className={`min-h-10 rounded-lg px-4 text-sm font-semibold ${patientTab === 'past' ? 'bg-dental-deep text-white' : 'text-dental-slate hover:bg-dental-porcelain'}`}>Past visits</button></div> : <div className="panel mb-5 flex flex-col gap-4 p-4 lg:flex-row lg:items-center lg:justify-between"><div className="flex flex-wrap items-center gap-2"><button type="button" className="btn-secondary min-h-10 px-3" onClick={() => setWeek(startOfWeek(new Date(), { weekStartsOn: 1 }))}>Today</button><button type="button" className="icon-button h-10 w-10 border border-dental-border" aria-label="Previous week" onClick={() => setWeek((current) => addDays(current, -7))}><ChevronLeft size={18} /></button><button type="button" className="icon-button h-10 w-10 border border-dental-border" aria-label="Next week" onClick={() => setWeek((current) => addDays(current, 7))}><ChevronRight size={18} /></button><span className="ml-1 text-sm font-semibold text-dental-deep">{format(week, 'MMM d')} – {format(endOfWeek(week, { weekStartsOn: 1 }), 'MMM d, yyyy')}</span></div><div className="flex flex-wrap items-center gap-2"><label><span className="sr-only">Filter by appointment status</span><select className="control min-h-10 w-auto min-w-36 py-2" value={filters.status} onChange={(e) => setFilters((current) => ({ ...current, status: e.target.value }))}><option value="">All statuses</option><option value="scheduled">Scheduled</option><option value="confirmed">Confirmed</option><option value="completed">Completed</option><option value="cancelled">Cancelled</option><option value="no-show">No-show</option></select></label><label><span className="sr-only">Filter by dentist</span><select className="control min-h-10 w-auto min-w-40 py-2" value={filters.dentist} onChange={(e) => setFilters((current) => ({ ...current, dentist: e.target.value }))}><option value="">All dentists</option>{dentists.map((dentist) => <option key={dentist._id || dentist.id} value={dentist._id || dentist.id}>{dentist.name}</option>)}</select></label><div role="group" aria-label="Appointment view" className="flex rounded-xl border border-dental-border bg-dental-porcelain p-1"><button type="button" onClick={() => setView('list')} aria-pressed={view === 'list'} className={`flex min-h-9 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold ${view === 'list' ? 'bg-white text-dental-deep shadow-sm' : 'text-dental-slate'}`}><List size={15} />List</button><button type="button" onClick={() => setView('calendar')} aria-pressed={view === 'calendar'} className={`flex min-h-9 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold ${view === 'calendar' ? 'bg-white text-dental-deep shadow-sm' : 'text-dental-slate'}`}><CalendarDays size={15} />Week</button></div></div></div>}

    {lookupError && !isPatient && <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">{lookupError}</div>}
    {error ? <div className="panel flex flex-col items-center p-10 text-center"><p role="alert" className="text-sm text-rose-700">{error}</p><button type="button" className="btn-secondary mt-4" onClick={loadAppointments}><RotateCw size={16} />Retry</button></div> : loading ? <div className="panel space-y-4 p-5">{[1, 2, 3, 4].map((item) => <div key={item} className="skeleton h-12 w-full" />)}</div> : isPatient ? appointmentsVisible.length ? <DataTable columns={columns} data={appointmentsVisible} searchable={false} emptyMessage="No appointments in this section." /> : <EmptyState icon={CalendarDays} title={patientTab === 'upcoming' ? 'No upcoming appointments' : 'No past visits'} description={patientTab === 'upcoming' ? 'Request a visit and your clinic will review the available time.' : 'Past appointments will stay available here for reference.'} actionButton={patientTab === 'upcoming' ? <button type="button" className="btn-primary" onClick={() => openModal()}><CalendarPlus size={16} />Request appointment</button> : null} /> : view === 'list' ? appointments.length ? <DataTable columns={columns} data={appointments} searchable={false} emptyMessage="No appointments match this week and filter." /> : <EmptyState icon={CalendarDays} title="No appointments this week" description="Try another week or book a new appointment." actionButton={<button className="btn-primary" type="button" onClick={() => openModal()}><Plus size={16} />Book appointment</button>} /> : <div className="table-wrap bg-white"><div className="grid min-w-[850px] grid-cols-7 divide-x divide-dental-border">{weekDays.map((day) => { const dayRows = appointments.filter((item) => format(getDay(item.date), 'yyyy-MM-dd') === format(day, 'yyyy-MM-dd')).sort((a, b) => String(a.startTime || '').localeCompare(String(b.startTime || ''))); return <section key={day.toISOString()} className="min-h-[360px] bg-white"><header className={`border-b border-dental-border px-3 py-3 text-center ${format(day, 'yyyy-MM-dd') === format(new Date(), 'yyyy-MM-dd') ? 'bg-dental-mint/70' : 'bg-slate-50'}`}><p className="text-[11px] font-semibold uppercase tracking-wide text-dental-slate">{format(day, 'EEE')}</p><p className="mt-1 text-lg font-semibold text-dental-deep">{format(day, 'd')}</p></header><div className="space-y-2 p-2">{dayRows.map((item) => <button key={item._id || item.id} type="button" onClick={() => openModal(item)} className="block w-full rounded-xl border border-dental-border bg-dental-porcelain p-2.5 text-left transition hover:border-dental-accent/50 hover:bg-dental-mint/50"><p className="text-xs font-semibold text-dental-accent">{item.startTime || 'Time TBD'}</p><p className="mt-1 truncate text-xs font-semibold text-dental-ink">{patientName(item.patient)}</p><p className="mt-1 truncate text-[11px] capitalize text-dental-slate">{String(item.type || 'visit').replaceAll('-', ' ')}</p><span className="mt-2 block"><Badge status={item.status} size="sm" /></span></button>)}</div></section>; })}</div></div>}

    <Modal isOpen={isModalOpen} onClose={() => !saving && setIsModalOpen(false)} title={isPatient ? selectedAppointment ? 'Reschedule appointment' : 'Request an appointment' : selectedAppointment ? 'Edit appointment' : 'Book an appointment'} size="lg">
      <form onSubmit={saveAppointment} className="space-y-4">
        {!isPatient && !selectedAppointment && <label className="block"><span className="field-label">Search patients</span><input className="control" type="search" value={patientSearch} onChange={e => { setPatientSearch(e.target.value); setForm(current => ({ ...current, patientId: '' })); }} placeholder="Name, phone or patient number" /></label>}
        {!isPatient && <label><span className="field-label">Patient *</span><select required className="control" disabled={!!selectedAppointment} value={form.patientId} onChange={(e) => setForm((current) => ({ ...current, patientId: e.target.value }))}><option value="">Select patient</option>{patients.map((patient) => <option key={patient._id || patient.id} value={patient._id || patient.id}>{patientName(patient)}{patient.patientNumber ? ` · ${patient.patientNumber}` : ''}</option>)}</select></label>}
        {isPatient && <div className="flex items-center gap-3 rounded-xl bg-dental-porcelain p-3.5"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><UserRound size={18} /></span><span><span className="block text-xs text-dental-slate">Request for</span><span className="text-sm font-semibold text-dental-deep">{patientName(linkedPatient)}</span></span></div>}
        <div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Dentist {isPatient ? '(optional)' : '*'}</span><select className="control" required={!isPatient} value={form.dentistId} onChange={(e) => setForm((current) => ({ ...current, dentistId: e.target.value, startTime: '', endTime: '' }))}><option value="">{isPatient ? 'Any available dentist' : 'Select a dentist'}</option>{dentists.map((dentist) => <option key={dentist._id || dentist.id} value={dentist._id || dentist.id}>{dentist.name}{dentist.specialization ? ` · ${dentist.specialization}` : ''}</option>)}</select></label>{services.length ? <label><span className="field-label">Service {selectedAppointment && !form.serviceId ? '(legacy appointment)' : '*'}</span><select required={!selectedAppointment || Boolean(selectedAppointment.serviceId)} className="control" disabled={isPatient && !!selectedAppointment} value={form.serviceId} onChange={(e) => setForm((current) => ({ ...current, serviceId: e.target.value, startTime: '', endTime: '' }))}><option value="">No linked service · {selectedAppointment?.type || 'legacy visit'}</option>{services.map((service) => <option key={service._id || service.id} value={service._id || service.id}>{service.name} · {service.durationMinutes} min</option>)}</select></label> : <label><span className="field-label">Visit type *</span><select required className="control capitalize" value={form.type} onChange={(e) => setForm((current) => ({ ...current, type: e.target.value }))}><option value="checkup">Check-up</option><option value="cleaning">Cleaning</option><option value="filling">Filling</option><option value="root-canal">Root canal</option><option value="extraction">Extraction</option><option value="whitening">Whitening</option><option value="orthodontics">Orthodontics</option><option value="other">Other</option></select></label>}</div>
        <label><span className="field-label">Date *</span><input required type="date" min={format(new Date(), 'yyyy-MM-dd')} className="control" value={form.date} onChange={(e) => setForm((current) => ({ ...current, date: e.target.value, startTime: '', endTime: '' }))} /></label>
        <div className="rounded-2xl border border-dental-border bg-dental-porcelain p-4"><div className="flex items-center justify-between gap-3"><p className="text-sm font-semibold text-dental-deep">Available times <span className="font-normal text-dental-slate">({serviceDuration} minutes)</span></p>{availabilityLoading && <span className="text-xs text-dental-slate">Loading…</span>}</div>{availableGroups.length ? <div className="mt-3 space-y-4">{availableGroups.map((group) => { const id = group.dentist?._id || group.dentist?.id; return <div key={id}><p className="mb-2 text-xs font-semibold text-dental-slate">Dr. {group.dentist?.name || 'Dentist'}</p><div className="flex flex-wrap gap-2">{group.slots.map((slot) => <button key={`${id}-${slot.startTime}`} type="button" onClick={() => selectSlot(id, slot)} aria-pressed={form.dentistId === id && form.startTime === slot.startTime} className={`min-h-10 rounded-xl border px-3 text-sm font-semibold ${form.dentistId === id && form.startTime === slot.startTime ? 'border-dental-deep bg-dental-deep text-white' : 'border-dental-border bg-white text-dental-deep hover:border-dental-accent'}`}>{slot.startTime}</button>)}</div></div>; })}</div> : !availabilityLoading && <p className="mt-3 text-sm text-dental-slate">{availabilityReason || 'No times are available for this date. Choose another date.'}</p>}</div>
        {form.startTime && <p className="text-xs text-dental-slate">Selected: {form.startTime}–{form.endTime}{dentists.find((dentist) => (dentist._id || dentist.id) === form.dentistId)?.name ? ` with Dr. ${dentists.find((dentist) => (dentist._id || dentist.id) === form.dentistId).name}` : ''}</p>}
        <label><span className="field-label">Notes</span><textarea rows="3" className="control min-h-24" value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} placeholder="Share any relevant details for the clinic." /></label>
        {formError && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{formError}</p>}
        <div className="flex flex-col-reverse gap-3 border-t border-dental-border pt-4 sm:flex-row sm:justify-end"><button type="button" className="btn-secondary" onClick={() => setIsModalOpen(false)} disabled={saving}>Cancel</button><button type="submit" className="btn-primary" disabled={saving || !form.startTime || !form.dentistId || (isPatient && !linkedPatient)}>{saving ? <LoadingSpinner size="sm" /> : <Check size={16} />}{isPatient ? selectedAppointment ? 'Reschedule visit' : 'Send request' : selectedAppointment ? 'Save changes' : 'Confirm booking'}</button></div>
      </form>
    </Modal>

    <Modal isOpen={!!confirmTarget} onClose={() => !busyId && setConfirmTarget(null)} title="Cancel this appointment?" size="sm"><div className="space-y-5"><p className="text-sm leading-6 text-dental-slate">Cancel {isPatient ? 'your' : 'this'} {confirmTarget?.type || 'dental'} appointment on {confirmTarget ? format(getDay(confirmTarget.date), 'MMMM d, yyyy') : ''}? The clinic will see the released time.</p><div className="flex justify-end gap-3"><button type="button" className="btn-secondary" disabled={!!busyId} onClick={() => setConfirmTarget(null)}>Keep appointment</button><button type="button" className="btn-danger" disabled={!!busyId} onClick={cancelMine}>{busyId ? <LoadingSpinner size="sm" /> : <X size={16} />}Cancel appointment</button></div></div></Modal>
  </div>;
}
