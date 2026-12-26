import React, { useState } from 'react';
import { Save } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { appointmentService, getApiErrorMessage } from '../services/api';
import { firstValidationMessage, weeklyAvailabilitySchema } from '../schemas/formSchemas';

const DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
const DEFAULT = Object.fromEntries(DAYS.map((day) => [day, day === 'sunday' ? { closed: true } : { open: '10:00', close: '18:00' }]));

export default function DoctorAvailability({ initialAvailability }) {
  const [availability, setAvailability] = useState({ ...DEFAULT, ...(initialAvailability || {}) });
  const [saving, setSaving] = useState(false);
  const save = async () => {
    const validation = weeklyAvailabilitySchema.safeParse(availability);
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setSaving(true);
    try { await appointmentService.updateMyAvailability(validation.data); toast.success('Your availability was saved.'); }
    catch (error) { toast.error(getApiErrorMessage(error, 'Availability could not be saved.')); }
    finally { setSaving(false); }
  };
  return <section className="panel panel-pad mt-6"><div className="mb-4 flex items-start justify-between gap-3"><div><h2 className="section-heading">My availability</h2><p className="mt-1 text-sm text-dental-slate">Your appointment slots stay inside the clinic hours.</p></div><button type="button" className="btn-secondary" onClick={save} disabled={saving}><Save size={16} />Save</button></div><div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{DAYS.map((day) => <div key={day} className="rounded-xl border border-dental-border p-3"><label className="flex items-center gap-2 text-sm font-semibold capitalize text-dental-deep"><input type="checkbox" checked={Boolean(availability[day]?.closed)} onChange={(event) => setAvailability((current) => ({ ...current, [day]: event.target.checked ? { closed: true } : { open: '10:00', close: '18:00' } }))} />{day} unavailable</label>{!availability[day]?.closed && <div className="mt-3 grid grid-cols-2 gap-2"><label className="text-xs text-dental-slate">From<input type="time" className="control mt-1" value={availability[day]?.open || '10:00'} onChange={(event) => setAvailability((current) => ({ ...current, [day]: { ...current[day], open: event.target.value } }))} /></label><label className="text-xs text-dental-slate">To<input type="time" className="control mt-1" value={availability[day]?.close || '18:00'} onChange={(event) => setAvailability((current) => ({ ...current, [day]: { ...current[day], close: event.target.value } }))} /></label></div>}</div>)}</div></section>;
}
