import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Activity, ArrowLeft, CalendarDays, CreditCard, Download, Edit3, FileImage, Mail, MapPin, Phone, Trash2, UserRound } from 'lucide-react';
import { differenceInYears, format, isValid, parseISO } from 'date-fns';
import { toast } from 'react-hot-toast';
import { Badge, DataTable, DeleteConfirmModal, EmptyState, LoadingSpinner, Modal } from '../components/common';
import { getApiErrorMessage, invoiceService, patientService, xrayService } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { firstValidationMessage, patientSchema } from '../schemas/formSchemas';
import { formatPKR } from '../utils/currency';

const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const asList = (response) => { const value = unwrap(response); return Array.isArray(value) ? value : []; };
const dateLabel = (value, pattern = 'MMM d, yyyy') => { if (!value) return '—'; const date = typeof value === 'string' && value.length === 10 ? parseISO(value) : new Date(value); return isValid(date) ? format(date, pattern) : '—'; };
const money = formatPKR;
const fullName = (person) => person?.fullName || `${person?.firstName || ''} ${person?.lastName || ''}`.trim() || person?.name || 'Patient';

export default function PatientDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const isAdmin = user?.role === 'administrator';
  const canEditPatientRole = ['administrator', 'dentist', 'receptionist'].includes(user?.role);
  const canEditMedicalHistoryRole = ['administrator', 'dentist'].includes(user?.role);
  const canViewXraysRole = ['administrator', 'dentist'].includes(user?.role);
  const canViewTreatmentsRole = ['administrator', 'dentist'].includes(user?.role);
  const canViewBilling = ['administrator', 'receptionist'].includes(user?.role);
  const [patient, setPatient] = useState(null);
  const clinicalAccess = user?.role !== 'dentist' || patient?.canAccessClinical === true;
  const canEditPatient = canEditPatientRole && clinicalAccess;
  const canEditMedicalHistory = canEditMedicalHistoryRole && clinicalAccess;
  const canViewXrays = canViewXraysRole && clinicalAccess;
  const canViewTreatments = canViewTreatmentsRole && clinicalAccess;
  const [history, setHistory] = useState({ treatments: [], appointments: [] });
  const [xrays, setXrays] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [xrayUrls, setXrayUrls] = useState({});
  const [xrayErrors, setXrayErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('overview');
  const [selectedXray, setSelectedXray] = useState(null);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const [form, setForm] = useState({ firstName: '', lastName: '', phone: '', email: '', dateOfBirth: '', gender: 'female', bloodGroup: '', allergies: '', medicalHistory: '', street: '', city: '', state: '', zipCode: '', emergencyName: '', emergencyPhone: '', emergencyRelation: '' });

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const patientResponse = await patientService.getById(id);
      const record = unwrap(patientResponse);
      setPatient(record);
      const hasClinicalAccess = user?.role !== 'dentist' || record?.canAccessClinical === true;
      const [historyResponse, xrayResponse, invoiceResponse] = await Promise.all([
        hasClinicalAccess ? patientService.getHistory(id) : Promise.resolve({ data: {} }),
        canViewXraysRole && hasClinicalAccess ? xrayService.getByPatient(id) : Promise.resolve({ data: [] }),
        canViewBilling ? invoiceService.getAll({ patient: id, page: 1, limit: 100 }) : Promise.resolve({ data: [] }),
      ]);
      const historyData = unwrap(historyResponse) || {};
      setHistory({ treatments: Array.isArray(historyData.treatments) ? historyData.treatments : [], appointments: Array.isArray(historyData.appointments) ? historyData.appointments : [] });
      setXrays(asList(xrayResponse)); setInvoices(asList(invoiceResponse));
    } catch (err) { setError(getApiErrorMessage(err, 'The patient record could not be loaded.')); }
    finally { setLoading(false); }
  }, [id, user?.role, canViewXraysRole, canViewBilling]);
  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    if (!xrays.length) { setXrayUrls({}); return undefined; }
    let active = true; const created = [];
    const loadFiles = async () => {
      const entries = await Promise.all(xrays.map(async (xray) => {
        const xrayId = xray._id || xray.id;
        try { const blob = await xrayService.getFile(xrayId); const url = URL.createObjectURL(blob); created.push(url); return [xrayId, url]; }
        catch { return [xrayId, '']; }
      }));
      if (active) { setXrayUrls(Object.fromEntries(entries)); setXrayErrors(Object.fromEntries(entries.filter(([, url]) => !url).map(([key]) => [key, true]))); }
    };
    loadFiles();
    return () => { active = false; created.forEach((url) => URL.revokeObjectURL(url)); };
  }, [xrays]);

  useEffect(() => {
    if (!patient) return;
    const historyFields = patient.medicalHistory && typeof patient.medicalHistory === 'object' ? patient.medicalHistory : {};
    setForm({ firstName: patient.firstName || '', lastName: patient.lastName || '', phone: patient.phone || '', email: patient.email || '', dateOfBirth: patient.dateOfBirth ? format(parseISO(String(patient.dateOfBirth).slice(0, 10)), 'yyyy-MM-dd') : '', gender: patient.gender || 'female', bloodGroup: patient.bloodGroup || '', allergies: (patient.allergies || historyFields.allergies || []).join(', '), medicalHistory: typeof patient.medicalHistory === 'string' ? patient.medicalHistory : historyFields.notes || '', street: patient.address?.street || '', city: patient.address?.city || '', state: patient.address?.state || '', zipCode: patient.address?.zipCode || '', emergencyName: patient.emergencyContact?.name || '', emergencyPhone: patient.emergencyContact?.phone || '', emergencyRelation: patient.emergencyContact?.relationship || '' });
  }, [patient]);

  const updatePatient = async (event) => {
    event.preventDefault(); setFormError('');
    const allergies = form.allergies.split(',').map((value) => value.trim()).filter(Boolean);
    const payload = { name: `${form.firstName.trim()} ${form.lastName.trim()}`.trim(), phone: form.phone.trim(), email: form.email.trim() || null, dateOfBirth: form.dateOfBirth, gender: form.gender, address: { street: form.street.trim(), city: form.city.trim(), state: form.state.trim(), zipCode: form.zipCode.trim() }, emergencyContact: { name: form.emergencyName.trim(), phone: form.emergencyPhone.trim(), relationship: form.emergencyRelation.trim() } };
    if (canEditMedicalHistory) payload.medicalHistory = { allergies, bloodGroup: form.bloodGroup, notes: form.medicalHistory.trim(), medications: patient?.medications || [], chronicConditions: patient?.chronicConditions || [] };
    const validation = patientSchema.safeParse(payload);
    if (!validation.success) { const message = firstValidationMessage(validation); setFormError(message); toast.error(message); return; }
    setSaving(true);
    try {
      await patientService.update(id, validation.data);
      toast.success('Patient record updated.'); setEditOpen(false); await load();
    } catch (err) { const message = getApiErrorMessage(err, 'Patient details could not be updated.'); setFormError(message); toast.error(message); }
    finally { setSaving(false); }
  };
  const deletePatient = async () => {
    setSaving(true);
    try { await patientService.delete(id); toast.success('Patient record deleted.'); setDeleteOpen(false); navigate('/patients', { replace: true }); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Patient record could not be deleted.')); }
    finally { setSaving(false); }
  };

  const tabs = [['overview', 'Overview'], ...(canViewTreatments ? [['treatments', 'Treatment history']] : []), ...(clinicalAccess ? [['appointments', 'Appointments']] : []), ...(canViewXrays ? [['xrays', 'X-Rays']] : []), ...(canViewBilling ? [['invoices', 'Invoices']] : [])];
  const treatmentColumns = [{ key: 'procedure', label: 'Treatment' }, { key: 'diagnosis', label: 'Diagnosis' }, { key: 'teethNumbers', label: 'Teeth', sortable: false, render: (value) => Array.isArray(value) ? value.join(', ') || '—' : '—' }, { key: 'createdAt', label: 'Date', render: (value) => dateLabel(value) }, { key: 'status', label: 'Status', render: (value) => <Badge status={value} /> }];
  const appointmentColumns = [{ key: 'date', label: 'Date & time', render: (value, row) => <span>{dateLabel(value)}<span className="mt-1 block text-xs text-dental-slate">{row.startTime || ''}{row.endTime ? ` – ${row.endTime}` : ''}</span></span> }, { key: 'type', label: 'Visit type', render: (value) => <span className="capitalize">{String(value || '').replaceAll('-', ' ')}</span> }, { key: 'dentist.name', label: 'Dentist' }, { key: 'status', label: 'Status', render: (value) => <Badge status={value} /> }];
  const invoiceColumns = [{ key: 'invoiceNumber', label: 'Invoice' }, { key: 'createdAt', label: 'Issued', render: (value) => dateLabel(value) }, { key: 'dueDate', label: 'Due', render: (value) => dateLabel(value) }, { key: 'total', label: 'Total', render: (value) => money(value) }, { key: 'balance', label: 'Balance', render: (value) => money(value) }, { key: 'status', label: 'Status', render: (value) => <Badge status={value} /> }];

  if (loading) return <div className="page-shell flex min-h-[55vh] items-center justify-center"><LoadingSpinner size="lg" /></div>;
  if (error || !patient) return <div className="page-shell"><div className="panel flex flex-col items-center p-10 text-center"><p className="text-sm text-rose-700">{error || 'Patient not found.'}</p><button type="button" className="btn-secondary mt-4" onClick={load}>Retry</button><Link to="/patients" className="mt-4 text-sm font-semibold text-dental-accent hover:underline">Back to patients</Link></div></div>;

  const age = patient.dateOfBirth ? differenceInYears(new Date(), new Date(patient.dateOfBirth)) : null;
  const allergyList = patient.allergies || [];
  const initials = `${patient.firstName?.[0] || ''}${patient.lastName?.[0] || ''}`.toUpperCase();

  return <div className="page-shell animate-fade-in">
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3"><button type="button" className="btn-ghost min-h-10 px-2" onClick={() => navigate('/patients')}><ArrowLeft size={16} />Back to patients</button>{(canEditPatient || isAdmin) && <div className="flex gap-2">{canEditPatient && <button type="button" className="btn-secondary" onClick={() => setEditOpen(true)}><Edit3 size={16} />Edit record</button>}{isAdmin && <button type="button" className="btn-ghost text-rose-700 hover:bg-rose-50" onClick={() => setDeleteOpen(true)}><Trash2 size={16} />Delete</button>}</div>}</div>
    <section className="panel mb-6 overflow-hidden"><div className="h-2 bg-gradient-to-r from-dental-deep via-dental-accent to-dental-mint" /><div className="p-5 sm:p-7"><div className="flex flex-col gap-5 sm:flex-row sm:items-center"><span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-dental-mint text-lg font-bold text-dental-deep">{initials || 'PT'}</span><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-3"><h1 className="text-2xl font-bold tracking-tight text-dental-deep sm:text-3xl">{fullName(patient)}</h1>{patient.patientNumber && <span className="rounded-lg border border-dental-border bg-dental-porcelain px-2.5 py-1 font-mono text-xs text-dental-slate">{patient.patientNumber}</span>}<Badge status={patient.status || 'active'} /></div><div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-sm text-dental-slate"><span className="inline-flex items-center gap-1.5"><Phone size={15} className="text-dental-accent" />{patient.phone || 'Phone not listed'}</span>{patient.email && <span className="inline-flex items-center gap-1.5"><Mail size={15} className="text-dental-accent" />{patient.email}</span>}<span className="inline-flex items-center gap-1.5"><UserRound size={15} className="text-dental-accent" />{age != null ? `${age} years` : 'Age not recorded'}{patient.gender ? ` · ${patient.gender}` : ''}{canEditMedicalHistory && patient.bloodGroup ? ` · ${patient.bloodGroup}` : ''}</span></div></div></div><div className="mt-6 flex flex-wrap gap-2 border-t border-dental-border pt-5"><Link className="btn-secondary min-h-10 px-3 text-xs" to="/appointments"><CalendarDays size={15} />Appointments</Link>{canViewTreatments && <Link className="btn-secondary min-h-10 px-3 text-xs" to="/treatments"><Activity size={15} />Treatments</Link>}{canViewXrays && <button className="btn-secondary min-h-10 px-3 text-xs" type="button" onClick={() => setActiveTab('xrays')}><FileImage size={15} />X-Rays ({xrays.length})</button>}</div></div></section>

    {!clinicalAccess && <p className="panel mb-5 p-4 text-sm text-dental-slate">Clinical records are available when you are assigned to this patient or have a qualifying appointment with them.</p>}
    <nav className="mb-5 flex gap-1 overflow-x-auto border-b border-dental-border" role="tablist" aria-label="Patient record sections">{tabs.map(([key, label]) => <button key={key} type="button" role="tab" aria-selected={activeTab === key} onClick={() => setActiveTab(key)} className={`min-h-12 shrink-0 border-b-2 px-3 text-sm font-semibold transition sm:px-4 ${activeTab === key ? 'border-dental-accent text-dental-deep' : 'border-transparent text-dental-slate hover:text-dental-deep'}`}>{label}</button>)}</nav>

    {activeTab === 'overview' && <div className="grid gap-5 lg:grid-cols-2"><section className="panel panel-pad"><h2 className="section-heading">Contact information</h2><div className="mt-4 space-y-4 text-sm"><div className="flex gap-3"><MapPin size={17} className="mt-0.5 shrink-0 text-dental-accent" /><p className="text-dental-slate">{patient.address?.street || 'Address not listed'}<br />{[patient.address?.city, patient.address?.state, patient.address?.zipCode].filter(Boolean).join(', ')}</p></div><div className="flex gap-3"><Phone size={17} className="mt-0.5 shrink-0 text-dental-accent" /><p className="text-dental-slate">{patient.phone || 'Phone not listed'}</p></div><div className="flex gap-3"><Mail size={17} className="mt-0.5 shrink-0 text-dental-accent" /><p className="text-dental-slate">{patient.email || 'Email not listed'}</p></div></div></section>{canEditMedicalHistory && <section className="panel panel-pad"><h2 className="section-heading">Health overview</h2><div className="mt-4 grid gap-4 sm:grid-cols-2"><div className="rounded-xl bg-dental-porcelain p-4"><p className="text-xs font-semibold uppercase tracking-wide text-dental-slate">Blood group</p><p className="mt-1 text-lg font-semibold text-dental-deep">{patient.bloodGroup || 'Not recorded'}</p></div><div className="rounded-xl bg-dental-porcelain p-4"><p className="text-xs font-semibold uppercase tracking-wide text-dental-slate">Date of birth</p><p className="mt-1 text-sm font-semibold text-dental-deep">{dateLabel(patient.dateOfBirth)}</p></div></div><div className="mt-4"><p className="text-xs font-semibold uppercase tracking-wide text-dental-slate">Allergies</p>{allergyList.length ? <div className="mt-2 flex flex-wrap gap-2">{allergyList.map((allergy, index) => <span key={`${allergy}-${index}`} className="rounded-full border border-rose-200 bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-800">{allergy}</span>)}</div> : <p className="mt-2 text-sm text-dental-slate">No allergies recorded.</p>}</div><div className="mt-4"><p className="text-xs font-semibold uppercase tracking-wide text-dental-slate">Medical history</p><p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-dental-slate">{typeof patient.medicalHistory === 'string' ? patient.medicalHistory || 'No notes recorded.' : patient.medicalHistory?.notes || 'No notes recorded.'}</p></div></section>}<section className="panel panel-pad lg:col-span-2"><h2 className="section-heading">Emergency contact</h2>{patient.emergencyContact?.name || patient.emergencyContact?.phone ? <div className="mt-3 flex flex-wrap gap-x-8 gap-y-2 text-sm text-dental-slate"><span className="font-semibold text-dental-ink">{patient.emergencyContact?.name || 'Contact'}</span><span>{patient.emergencyContact?.relationship || patient.emergencyContact?.relation || ''}</span><span>{patient.emergencyContact?.phone || 'Phone not listed'}</span></div> : <p className="mt-3 text-sm text-dental-slate">No emergency contact listed.</p>}</section></div>}

    {canViewTreatments && activeTab === 'treatments' && <DataTable columns={treatmentColumns} data={history.treatments} searchable={false} emptyMessage="No treatment history is linked to this patient yet." />}
    {activeTab === 'appointments' && <DataTable columns={appointmentColumns} data={history.appointments} searchable={false} emptyMessage="No appointments are linked to this patient yet." />}
    {canViewBilling && activeTab === 'invoices' && <DataTable columns={invoiceColumns} data={invoices} searchable={false} emptyMessage="No invoices are linked to this patient yet." />}
    {canViewXrays && activeTab === 'xrays' && (xrays.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{xrays.map((xray) => { const xrayId = xray._id || xray.id; const url = xrayUrls[xrayId]; return <button key={xrayId} type="button" onClick={() => setSelectedXray(xray)} className="panel overflow-hidden text-left transition hover:-translate-y-0.5 hover:shadow-md"><div className="relative flex aspect-[4/3] items-center justify-center bg-dental-deep"><img src={url || undefined} alt={`${xray.type || 'Dental'} X-ray`} className="h-full w-full object-contain" onError={() => setXrayErrors((current) => ({ ...current, [xrayId]: true }))} />{(!url || xrayErrors[xrayId]) && <div className="absolute flex flex-col items-center text-white/75"><FileImage size={29} /><span className="mt-2 text-xs">Preview unavailable</span></div>}</div><div className="p-4"><div className="flex items-center justify-between gap-2"><p className="font-semibold capitalize text-dental-deep">{xray.type || 'X-Ray'}</p><span className="text-xs text-dental-slate">{dateLabel(xray.takenDate || xray.createdAt)}</span></div><p className="mt-1 truncate text-xs text-dental-slate">{xray.teethNumbers ? `Teeth ${xray.teethNumbers}` : xray.notes || 'No notes recorded'}</p></div></button>; })}</div> : <EmptyState icon={FileImage} title="No X-Rays available" description="Images linked to this patient record will appear here." />)}

    <Modal isOpen={!!selectedXray} onClose={() => setSelectedXray(null)} title={`${selectedXray?.type || 'X-Ray'} · ${dateLabel(selectedXray?.takenDate || selectedXray?.createdAt)}`} size="xl">{selectedXray && <div className="grid gap-5 lg:grid-cols-[1.3fr_.7fr]"><div className="flex min-h-[300px] items-center justify-center rounded-2xl bg-dental-deep p-3"><img src={xrayUrls[selectedXray._id || selectedXray.id] || undefined} alt={`${selectedXray.type || 'Dental'} X-ray`} className="max-h-[65vh] w-full object-contain" onError={() => setXrayErrors((current) => ({ ...current, [selectedXray._id || selectedXray.id]: true }))} />{(!xrayUrls[selectedXray._id || selectedXray.id] || xrayErrors[selectedXray._id || selectedXray.id]) && <div className="text-center text-white/75"><FileImage size={34} className="mx-auto" /><p className="mt-2 text-sm">Preview is unavailable for this image.</p></div>}</div><aside className="space-y-4"><div><p className="eyebrow">Patient</p><p className="mt-1 text-sm font-semibold text-dental-deep">{fullName(patient)}</p></div><div><p className="eyebrow">Scan date</p><p className="mt-1 text-sm text-dental-ink">{dateLabel(selectedXray.takenDate || selectedXray.createdAt)}</p></div><div><p className="eyebrow">Teeth</p><p className="mt-1 text-sm text-dental-ink">{selectedXray.teethNumbers || 'Not recorded'}</p></div><div><p className="eyebrow">Findings and notes</p><p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-dental-slate">{selectedXray.findings || selectedXray.notes || 'No findings recorded.'}</p></div><a className="btn-secondary" href={xrayUrls[selectedXray._id || selectedXray.id]} download={selectedXray.originalFilename || 'xray'}><Download size={16} />Download image</a></aside></div>}</Modal>

    <Modal isOpen={editOpen} onClose={() => !saving && setEditOpen(false)} title="Edit patient record" size="lg"><form onSubmit={updatePatient} className="space-y-4"><div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">First name *</span><input required className="control" value={form.firstName} onChange={(e) => setForm((current) => ({ ...current, firstName: e.target.value }))} /></label><label><span className="field-label">Last name *</span><input required className="control" value={form.lastName} onChange={(e) => setForm((current) => ({ ...current, lastName: e.target.value }))} /></label><label><span className="field-label">Phone *</span><input required type="tel" className="control" value={form.phone} onChange={(e) => setForm((current) => ({ ...current, phone: e.target.value }))} /></label><label><span className="field-label">Email</span><input type="email" className="control" value={form.email} onChange={(e) => setForm((current) => ({ ...current, email: e.target.value }))} /></label><label><span className="field-label">Date of birth *</span><input required type="date" className="control" value={form.dateOfBirth} onChange={(e) => setForm((current) => ({ ...current, dateOfBirth: e.target.value }))} /></label><label><span className="field-label">Gender *</span><select required className="control" value={form.gender} onChange={(e) => setForm((current) => ({ ...current, gender: e.target.value }))}><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option></select></label></div>{canEditMedicalHistory && <section className="grid gap-4 border-t border-dental-border pt-4 sm:grid-cols-2"><label><span className="field-label">Blood group</span><input className="control" value={form.bloodGroup} onChange={(e) => setForm((current) => ({ ...current, bloodGroup: e.target.value }))} /></label><label><span className="field-label">Allergies</span><input className="control" value={form.allergies} onChange={(e) => setForm((current) => ({ ...current, allergies: e.target.value }))} /></label><label className="sm:col-span-2"><span className="field-label">Medical history</span><textarea rows="2" className="control" value={form.medicalHistory} onChange={(e) => setForm((current) => ({ ...current, medicalHistory: e.target.value }))} /></label></section>}{formError && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{formError}</p>}<div className="flex justify-end gap-3 border-t border-dental-border pt-4"><button type="button" className="btn-secondary" onClick={() => setEditOpen(false)}>Cancel</button><button type="submit" className="btn-primary" disabled={saving}>{saving ? <LoadingSpinner size="sm" /> : <Edit3 size={16} />}Save changes</button></div></form></Modal>
    <DeleteConfirmModal isOpen={deleteOpen} onClose={() => !saving && setDeleteOpen(false)} onConfirm={deletePatient} itemName={fullName(patient)} isDeleting={saving} title="Delete patient record" />
  </div>;
}
