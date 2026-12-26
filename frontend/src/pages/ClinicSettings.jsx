
import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Save, Trash2, RotateCw } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { adminService, getApiErrorMessage } from '../services/api';
import { clinicSettingsSchema, firstValidationMessage } from '../schemas/formSchemas';

const DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
const defaults = () => Object.fromEntries(DAYS.map(day => [day, day === 'sunday' ? { closed: true } : { open: '10:00', close: '18:00' }]));
const idOf = row => row?._id || row?.id;

function WeekEditor({ hours, onChange }) {
  const update = (day, patch) => onChange({ ...hours, [day]: { ...hours[day], ...patch } });
  return <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{DAYS.map(day => {
    const value = hours[day] || { closed: true };
    const breaks = value.breaks || [];
    return <fieldset key={day} className="rounded-xl border border-dental-border p-3">
      <legend className="px-1 text-sm font-semibold capitalize text-dental-deep">{day}</legend>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={!!value.closed} onChange={e => onChange({ ...hours, [day]: e.target.checked ? { closed: true } : { open: '10:00', close: '18:00' } })} />Closed</label>
      {!value.closed && <>
        <div className="mt-2 grid grid-cols-2 gap-2">{['open', 'close'].map(key => <label key={key} className="text-xs capitalize text-dental-slate">{key}<input type="time" required className="control mt-1" value={value[key] || ''} onChange={e => update(day, { [key]: e.target.value })} /></label>)}</div>
        {breaks.map((pause, index) => <div key={index} className="mt-2 flex items-end gap-1">
          {['start', 'end'].map(key => <label key={key} className="min-w-0 flex-1 text-xs capitalize text-dental-slate">Break {key}<input type="time" className="control mt-1" value={pause[key] || ''} onChange={e => update(day, { breaks: breaks.map((item, i) => i === index ? { ...item, [key]: e.target.value } : item) })} /></label>)}
          <button type="button" className="icon-button" aria-label="Remove break" onClick={() => update(day, { breaks: breaks.filter((_, i) => i !== index) })}><Trash2 size={15} /></button>
        </div>)}
        <button type="button" className="btn-ghost mt-2 min-h-8 px-2 text-xs" disabled={breaks.length >= 12} onClick={() => update(day, { breaks: [...breaks, { start: '13:00', end: '13:30' }] })}><Plus size={14} />Add break</button>
      </>}
    </fieldset>;
  })}</div>;
}

export default function ClinicSettings() {
  const [profile, setProfile] = useState({ name: '', address: '', phone: '', slotDurationMinutes: 30 });
  const [hours, setHours] = useState(defaults);
  const [holidays, setHolidays] = useState([]);
  const [holiday, setHoliday] = useState({ date: '', name: '' });
  const [impact, setImpact] = useState(null);
  const [doctors, setDoctors] = useState([]);
  const [doctorId, setDoctorId] = useState('');
  const [doctorHours, setDoctorHours] = useState(defaults);
  const [leaveDates, setLeaveDates] = useState([]);
  const [leaveDate, setLeaveDate] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [settings, schedules] = await Promise.all([adminService.getClinicSettings(), adminService.getDoctorSchedules()]);
      const data = settings.data || {};
      setProfile({ name: data.name || '', address: typeof data.address === 'string' ? data.address : '', phone: data.phone || '', slotDurationMinutes: data.slotDurationMinutes || 30 });
      setHours(data.weeklyHours || defaults()); setHolidays(data.holidays || []);
      setDoctors(schedules.data || []);
    } catch (err) { setError(getApiErrorMessage(err, 'Clinic settings could not be loaded.')); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);
  const selectDoctor = id => {
    const doctor = doctors.find(row => idOf(row) === id);
    setDoctorId(id); setDoctorHours(doctor?.availability && Object.keys(doctor.availability).length ? doctor.availability : structuredClone(hours));
    setLeaveDates(doctor?.leaveDates || []); setLeaveDate('');
  };
  const saveClinic = async e => {
    e.preventDefault();
    const check = clinicSettingsSchema.safeParse({ weeklyHours: hours, holidays });
    if (!check.success) { toast.error(firstValidationMessage(check)); return; }
    setSaving(true);
    try { await adminService.saveClinicSettings({ ...profile, ...check.data }); toast.success('Clinic settings saved.'); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Clinic settings could not be saved.')); }
    finally { setSaving(false); }
  };
  const addHoliday = async () => {
    if (!holiday.date || !holiday.name.trim()) return;
    if (holidays.some(row => row.date === holiday.date)) { toast.error('A holiday already exists for that date.'); return; }
    setHolidays(current => [...current, { ...holiday, name: holiday.name.trim() }].sort((a, b) => a.date.localeCompare(b.date)));
    const date = holiday.date; setHoliday({ date: '', name: '' }); setImpact({ date, loading: true });
    try { const response = await adminService.getClosureImpact(date); setImpact({ date, rows: response.data || [] }); }
    catch (err) { setImpact({ date, error: getApiErrorMessage(err, 'Appointments could not be checked. Check the appointment list before saving.') }); }
  };
  const saveDoctor = async e => {
    e.preventDefault();
    const check = clinicSettingsSchema.safeParse({ weeklyHours: doctorHours, holidays: [] });
    if (!check.success) { toast.error(firstValidationMessage(check)); return; }
    setSaving(true);
    try {
      await adminService.saveDoctorSchedule(doctorId, { availability: check.data.weeklyHours, leaveDates });
      setDoctors(current => current.map(row => idOf(row) === doctorId ? { ...row, availability: doctorHours, leaveDates } : row));
      toast.success('Doctor schedule saved.');
    } catch (err) { toast.error(getApiErrorMessage(err, 'Doctor schedule could not be saved.')); }
    finally { setSaving(false); }
  };
  if (loading) return <div className="panel p-6" role="status">Loading clinic settings…</div>;
  if (error) return <div className="panel p-6" role="alert">{error}<button className="btn-secondary mt-3" onClick={load}><RotateCw size={16} />Retry</button></div>;
  return <>
    <form onSubmit={saveClinic} className="panel panel-pad space-y-5">
      <h2 className="section-heading">Clinic settings</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        {['name', 'address', 'phone'].map(key => <label key={key} className="text-sm font-semibold capitalize">{key}<input className="control mt-1" required={key === 'name'} maxLength={key === 'address' ? 500 : key === 'phone' ? 40 : 120} value={profile[key]} onChange={e => setProfile({ ...profile, [key]: e.target.value })} /></label>)}
        <label className="text-sm font-semibold">Slot duration (minutes)<input className="control mt-1" type="number" min="5" max="480" required value={profile.slotDurationMinutes} onChange={e => setProfile({ ...profile, slotDurationMinutes: Number(e.target.value) })} /></label>
      </div>
      <h3 className="font-semibold text-dental-deep">Weekly hours and breaks</h3>
      <p className="text-sm text-dental-slate">All times are in Asia/Karachi.</p>
      <WeekEditor hours={hours} onChange={setHours} />
      <div className="space-y-3 border-t border-dental-border pt-4">
        <h3 className="font-semibold text-dental-deep">Holidays and closures</h3>
        <div className="grid gap-2 sm:grid-cols-[1fr_2fr_auto]">
          <label className="text-xs">Date<input type="date" className="control mt-1" value={holiday.date} onChange={e => setHoliday({ ...holiday, date: e.target.value })} /></label>
          <label className="text-xs">Reason<input className="control mt-1" maxLength={120} value={holiday.name} onChange={e => setHoliday({ ...holiday, name: e.target.value })} /></label>
          <button type="button" className="btn-secondary self-end" onClick={addHoliday}><Plus size={16} />Add</button>
        </div>
        {holidays.map(row => <div key={row.date} className="flex items-center justify-between text-sm"><span>{row.date} · {row.name}</span><button type="button" className="icon-button" aria-label={'Remove ' + row.name} onClick={() => setHolidays(current => current.filter(item => item.date !== row.date))}><Trash2 size={16} /></button></div>)}
        {impact && <div className="rounded-xl border border-dental-border p-3 text-sm" role="status">
          <p className="font-semibold">Appointments on {impact.date}</p>
          {impact.loading ? 'Checking…' : impact.error ? impact.error : impact.rows?.length ? <><p>Review and reschedule these appointments before closing.</p><ul className="mt-2 list-disc pl-5">{impact.rows.map(row => <li key={idOf(row)}>{row.startTime}–{row.endTime} · {row.patientName || 'Patient ' + (row.patient || row.patientId)} · {row.status}</li>)}</ul></> : 'No scheduled or confirmed appointments.'}
        </div>}
      </div>
      <button className="btn-primary" disabled={saving}><Save size={16} />Save clinic settings</button>
    </form>
    <section className="panel panel-pad space-y-4">
      <h2 className="section-heading">Doctor availability</h2>
      <label className="block text-sm font-semibold">Doctor<select aria-label="Doctor" className="control mt-1" value={doctorId} onChange={e => selectDoctor(e.target.value)}><option value="">Select a doctor</option>{doctors.map(row => <option key={idOf(row)} value={idOf(row)}>{row.name}</option>)}</select></label>
      {!doctors.length && <p className="text-sm text-dental-slate">No active doctors found.</p>}
      {doctorId && <form onSubmit={saveDoctor} className="space-y-4">
        <WeekEditor hours={doctorHours} onChange={setDoctorHours} />
        <h3 className="font-semibold">Leave dates</h3>
        <div className="flex items-end gap-2"><label className="text-xs">Date<input type="date" className="control mt-1" value={leaveDate} onChange={e => setLeaveDate(e.target.value)} /></label><button type="button" className="btn-secondary" onClick={() => { if (leaveDate && !leaveDates.includes(leaveDate)) setLeaveDates([...leaveDates, leaveDate].sort()); setLeaveDate(''); }}><Plus size={16} />Add leave</button></div>
        {leaveDates.map(date => <div key={date} className="flex items-center justify-between text-sm"><span>{date}</span><button type="button" className="icon-button" aria-label={'Remove leave ' + date} onClick={() => setLeaveDates(leaveDates.filter(item => item !== date))}><Trash2 size={16} /></button></div>)}
        <button className="btn-primary" disabled={saving}><Save size={16} />Save doctor schedule</button>
      </form>}
    </section>
  </>;
}
