import React, { useCallback, useEffect, useState } from 'react';
import { Download, Plus, RotateCw, Save, Trash2 } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { adminService, getApiErrorMessage } from '../services/api';
import { clinicSettingsSchema, clinicServiceSchema, firstValidationMessage } from '../schemas/formSchemas';

const DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
const DEFAULT_HOURS = Object.fromEntries(DAYS.map((day) => [day, day === 'sunday' ? { closed: true } : { open: '10:00', close: '18:00' }]));
const unwrap = (response) => response?.data?.data ?? response?.data ?? response;

export default function ClinicManagement() {
  const [services, setServices] = useState([]);
  const [hours, setHours] = useState(DEFAULT_HOURS);
  const [holidays, setHolidays] = useState([]);
  const [holidayForm, setHolidayForm] = useState({ date: '', name: '' });
  const [serviceForm, setServiceForm] = useState({ name: '', description: '', durationMinutes: 30, price: 0, isActive: true });
  const [editingService, setEditingService] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [serviceResponse, settingsResponse] = await Promise.all([adminService.getServices(), adminService.getClinicSettings()]);
      const serviceData = unwrap(serviceResponse);
      const settingsData = unwrap(settingsResponse);
      setServices(Array.isArray(serviceData) ? serviceData : []);
      setHours(settingsData?.weeklyHours || DEFAULT_HOURS);
      setHolidays(settingsData?.holidays || []);
    } catch (requestError) { setError(getApiErrorMessage(requestError, 'Clinic settings could not be loaded.')); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const saveSettings = async () => {
    const validation = clinicSettingsSchema.safeParse({ weeklyHours: hours, holidays });
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setSaving(true);
    try { await adminService.saveClinicSettings(validation.data); toast.success('Clinic hours and holidays saved.'); }
    catch (error) { toast.error(getApiErrorMessage(error, 'Clinic settings could not be saved.')); }
    finally { setSaving(false); }
  };

  const saveService = async (event) => {
    event.preventDefault();
    const validation = clinicServiceSchema.safeParse(serviceForm);
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setSaving(true);
    try {
      if (editingService) await adminService.updateService(editingService, validation.data);
      else await adminService.createService(validation.data);
      toast.success(editingService ? 'Service updated.' : 'Service added.');
      setServiceForm({ name: '', description: '', durationMinutes: 30, price: 0, isActive: true }); setEditingService(''); await load();
    } catch (error) { toast.error(getApiErrorMessage(error, 'Service could not be saved.')); }
    finally { setSaving(false); }
  };

  if (loading) return <div className="mt-7 space-y-5" role="status" aria-busy="true" aria-label="Loading clinic settings"><div className="panel space-y-4 p-5"><div className="skeleton h-6 w-52" /><div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{DAYS.map((day) => <div key={day} className="skeleton h-24" />)}</div></div><div className="panel space-y-4 p-5"><div className="skeleton h-6 w-48" /><div className="skeleton h-12 w-full" /></div></div>;
  if (error) return <div className="panel mt-7 flex flex-col items-center gap-4 p-8 text-center"><p role="alert" className="text-sm text-rose-800">{error}</p><button type="button" className="btn-secondary" onClick={load}><RotateCw size={16} />Retry loading clinic settings</button></div>;

  const exportCsv = async (kind) => {
    try {
      const blob = await adminService.exportCsv(kind);
      const url = URL.createObjectURL(blob); const link = document.createElement('a');
      link.href = url; link.download = `dentcare-${kind}.csv`; link.click(); URL.revokeObjectURL(url);
      toast.success(`${kind === 'patients' ? 'Patients' : 'Appointments'} CSV downloaded.`);
    } catch (error) { toast.error(getApiErrorMessage(error, 'Export could not be downloaded.')); }
  };

  return <div className="mt-7 space-y-6">
    <section className="panel panel-pad"><div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between"><div><h2 className="section-heading">Clinic hours and holidays</h2><p className="mt-1 text-sm text-dental-slate">Appointment slots follow these opening hours and closure dates.</p></div><button type="button" className="btn-secondary" onClick={saveSettings} disabled={saving}><Save size={16} />Save hours</button></div>
      {loading ? <p className="text-sm text-dental-slate">Loading clinic settings…</p> : <><div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{DAYS.map((day) => <div key={day} className="rounded-xl border border-dental-border p-3"><label className="flex items-center gap-2 text-sm font-semibold capitalize text-dental-deep"><input type="checkbox" checked={Boolean(hours[day]?.closed)} onChange={(event) => setHours((current) => ({ ...current, [day]: event.target.checked ? { closed: true } : { open: '10:00', close: '18:00' } }))} />{day} closed</label>{!hours[day]?.closed && <div className="mt-3 grid grid-cols-2 gap-2"><label className="text-xs text-dental-slate">Open<input type="time" className="control mt-1" value={hours[day]?.open || '10:00'} onChange={(event) => setHours((current) => ({ ...current, [day]: { ...current[day], open: event.target.value } }))} /></label><label className="text-xs text-dental-slate">Close<input type="time" className="control mt-1" value={hours[day]?.close || '18:00'} onChange={(event) => setHours((current) => ({ ...current, [day]: { ...current[day], close: event.target.value } }))} /></label></div>}</div>)}</div>
      <div className="mt-5 border-t border-dental-border pt-4"><h3 className="text-sm font-semibold text-dental-deep">Clinic holidays</h3><form className="mt-3 grid gap-2 sm:grid-cols-[1fr_2fr_auto]" onSubmit={(event) => { event.preventDefault(); if (!holidayForm.date || !holidayForm.name.trim()) return; if (holidays.some((item) => item.date === holidayForm.date)) { toast.error('A holiday already exists for that date.'); return; } setHolidays((current) => [...current, { ...holidayForm, name: holidayForm.name.trim() }].sort((a, b) => a.date.localeCompare(b.date))); setHolidayForm({ date: '', name: '' }); }}><input required type="date" className="control" value={holidayForm.date} onChange={(event) => setHolidayForm((current) => ({ ...current, date: event.target.value }))} /><input required maxLength={120} className="control" placeholder="Holiday name" value={holidayForm.name} onChange={(event) => setHolidayForm((current) => ({ ...current, name: event.target.value }))} /><button className="btn-secondary" type="submit"><Plus size={16} />Add holiday</button></form>{holidays.length > 0 && <ul className="mt-3 divide-y divide-dental-border">{holidays.map((holiday) => <li key={holiday.date} className="flex items-center justify-between py-2 text-sm"><span>{holiday.date} · {holiday.name}</span><button type="button" className="icon-button text-rose-700" aria-label={`Remove ${holiday.name}`} onClick={() => setHolidays((current) => current.filter((item) => item.date !== holiday.date))}><Trash2 size={16} /></button></li>)}</ul>}</div></>}
    </section>

    <section className="panel panel-pad"><div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between"><div><h2 className="section-heading">Services and prices</h2><p className="mt-1 text-sm text-dental-slate">Maintain the clinic’s appointment services, duration, and pricing.</p></div><div className="flex flex-wrap gap-2"><button type="button" className="btn-ghost" onClick={() => exportCsv('appointments')}><Download size={15} />Appointments CSV</button><button type="button" className="btn-ghost" onClick={() => exportCsv('patients')}><Download size={15} />Patients CSV</button></div></div>
      <form onSubmit={saveService} className="grid gap-3 border-b border-dental-border pb-5 sm:grid-cols-2 xl:grid-cols-5"><label><span className="field-label">Service name</span><input required minLength={2} maxLength={120} className="control" value={serviceForm.name} onChange={(event) => setServiceForm((current) => ({ ...current, name: event.target.value }))} /></label><label><span className="field-label">Duration (minutes)</span><input required type="number" min="5" max="480" className="control" value={serviceForm.durationMinutes} onChange={(event) => setServiceForm((current) => ({ ...current, durationMinutes: Number(event.target.value) }))} /></label><label><span className="field-label">Price</span><input required type="number" min="0" step="0.01" className="control" value={serviceForm.price} onChange={(event) => setServiceForm((current) => ({ ...current, price: Number(event.target.value) }))} /></label><label className="sm:col-span-2"><span className="field-label">Description</span><input maxLength={2000} className="control" value={serviceForm.description} onChange={(event) => setServiceForm((current) => ({ ...current, description: event.target.value }))} /></label><div className="flex items-end gap-2"><button type="submit" className="btn-primary" disabled={saving}><Save size={16} />{editingService ? 'Update service' : 'Add service'}</button>{editingService && <button type="button" className="btn-secondary" onClick={() => { setEditingService(''); setServiceForm({ name: '', description: '', durationMinutes: 30, price: 0, isActive: true }); }}>Cancel</button>}</div></form>
      <div className="mt-3 divide-y divide-dental-border">{services.map((service) => <div key={service._id || service.id} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center"><div className="min-w-0 flex-1"><p className="font-semibold text-dental-deep">{service.name} <span className="text-xs font-normal text-dental-slate">· {service.durationMinutes} min · {Number(service.price).toLocaleString()}</span></p><p className="text-xs text-dental-slate">{service.description || 'No description'}{service.isActive === false ? ' · Archived' : ''}</p></div><div className="flex gap-2"><button type="button" className="btn-ghost min-h-9 px-3 text-xs" onClick={() => { setEditingService(service._id || service.id); setServiceForm({ name: service.name, description: service.description || '', durationMinutes: service.durationMinutes || 30, price: service.price || 0, isActive: service.isActive !== false }); }}>Edit</button>{service.isActive !== false ? <button type="button" className="btn-ghost min-h-9 px-3 text-xs text-rose-700" onClick={async () => { try { await adminService.archiveService(service._id || service.id); await load(); toast.success('Service archived.'); } catch (error) { toast.error(getApiErrorMessage(error)); } }}>Archive</button> : <button type="button" className="btn-ghost min-h-9 px-3 text-xs text-dental-accent" onClick={async () => { try { await adminService.updateService(service._id || service.id, { name: service.name, description: service.description || '', durationMinutes: service.durationMinutes || 30, price: service.price || 0, isActive: true }); await load(); toast.success('Service reactivated.'); } catch (error) { toast.error(getApiErrorMessage(error)); } }}>Reactivate</button>}</div></div>)}{!loading && services.length === 0 && <p className="py-5 text-sm text-dental-slate">No services configured yet.</p>}</div>
    </section>
  </div>;
}
