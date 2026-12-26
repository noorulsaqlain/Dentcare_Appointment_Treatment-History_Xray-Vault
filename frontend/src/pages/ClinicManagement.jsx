import ClinicSettings from './ClinicSettings';
import React, { useCallback, useEffect, useState } from 'react';
import { Download, RotateCw, Save, Trash2 } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { adminService, getApiErrorMessage } from '../services/api';
import { clinicServiceSchema, firstValidationMessage } from '../schemas/formSchemas';

const unwrap = (response) => response?.data?.data ?? response?.data ?? response;

export default function ClinicManagement() {
  return <div className="mt-7 space-y-6"><ClinicSettings /><ClinicServices /></div>;
}

function ClinicServices() {
  const [services, setServices] = useState([]);
  const [serviceForm, setServiceForm] = useState({ name: '', description: '', durationMinutes: 30, isActive: true });
  const [editingService, setEditingService] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const serviceResponse = await adminService.getServices();
      const serviceData = unwrap(serviceResponse);
      setServices(Array.isArray(serviceData) ? serviceData : []);
    } catch (requestError) { setError(getApiErrorMessage(requestError, 'Clinic settings could not be loaded.')); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const saveService = async (event) => {
    event.preventDefault();
    const validation = clinicServiceSchema.safeParse(serviceForm);
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setSaving(true);
    try {
      if (editingService) await adminService.updateService(editingService, validation.data);
      else await adminService.createService(validation.data);
      toast.success(editingService ? 'Service updated.' : 'Service added.');
      setServiceForm({ name: '', description: '', durationMinutes: 30, isActive: true }); setEditingService(''); await load();
    } catch (error) { toast.error(getApiErrorMessage(error, 'Service could not be saved.')); }
    finally { setSaving(false); }
  };

  if (loading) return <div className="mt-7 space-y-5" role="status" aria-busy="true" aria-label="Loading clinic services"><div className="panel space-y-4 p-5"><div className="skeleton h-6 w-52" /><div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{Array.from({ length: 4 }, (_, day) => <div key={day} className="skeleton h-24" />)}</div></div><div className="panel space-y-4 p-5"><div className="skeleton h-6 w-48" /><div className="skeleton h-12 w-full" /></div></div>;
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

    <section className="panel panel-pad"><div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between"><div><h2 className="section-heading">Clinic services</h2><p className="mt-1 text-sm text-dental-slate">Maintain the clinic’s appointment services, and duration.</p></div><div className="flex flex-wrap gap-2"><button type="button" className="btn-ghost" onClick={() => exportCsv('appointments')}><Download size={15} />Appointments CSV</button><button type="button" className="btn-ghost" onClick={() => exportCsv('patients')}><Download size={15} />Patients CSV</button></div></div>
      <form onSubmit={saveService} className="grid gap-3 border-b border-dental-border pb-5 sm:grid-cols-2 xl:grid-cols-5"><label><span className="field-label">Service name</span><input required minLength={2} maxLength={120} className="control" value={serviceForm.name} onChange={(event) => setServiceForm((current) => ({ ...current, name: event.target.value }))} /></label><label><span className="field-label">Duration (minutes)</span><input required type="number" min="5" max="480" className="control" value={serviceForm.durationMinutes} onChange={(event) => setServiceForm((current) => ({ ...current, durationMinutes: Number(event.target.value) }))} /></label><label className="sm:col-span-2"><span className="field-label">Description</span><input maxLength={2000} className="control" value={serviceForm.description} onChange={(event) => setServiceForm((current) => ({ ...current, description: event.target.value }))} /></label><div className="flex items-end gap-2"><button type="submit" className="btn-primary" disabled={saving}><Save size={16} />{editingService ? 'Update service' : 'Add service'}</button>{editingService && <button type="button" className="btn-secondary" onClick={() => { setEditingService(''); setServiceForm({ name: '', description: '', durationMinutes: 30, isActive: true }); }}>Cancel</button>}</div></form>
      <div className="mt-3 divide-y divide-dental-border">{services.map((service) => <div key={service._id || service.id} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center"><div className="min-w-0 flex-1"><p className="font-semibold text-dental-deep">{service.name} <span className="text-xs font-normal text-dental-slate">· {service.durationMinutes} min</span></p><p className="text-xs text-dental-slate">{service.description || 'No description'}{service.isActive === false ? ' · Archived' : ''}</p></div><div className="flex gap-2"><button type="button" className="btn-ghost min-h-9 px-3 text-xs" onClick={() => { setEditingService(service._id || service.id); setServiceForm({ name: service.name, description: service.description || '', durationMinutes: service.durationMinutes || 30, isActive: service.isActive !== false }); }}>Edit</button>{service.isActive !== false ? <button type="button" className="btn-ghost min-h-9 px-3 text-xs text-rose-700" onClick={async () => { try { await adminService.archiveService(service._id || service.id); await load(); toast.success('Service archived.'); } catch (error) { toast.error(getApiErrorMessage(error)); } }}>Archive</button> : <button type="button" className="btn-ghost min-h-9 px-3 text-xs text-dental-accent" onClick={async () => { try { await adminService.updateService(service._id || service.id, { name: service.name, description: service.description || '', durationMinutes: service.durationMinutes || 30, isActive: true }); await load(); toast.success('Service reactivated.'); } catch (error) { toast.error(getApiErrorMessage(error)); } }}>Reactivate</button>}</div></div>)}{!loading && services.length === 0 && <p className="py-5 text-sm text-dental-slate">No services configured yet.</p>}</div>
    </section>
  </div>;
}
