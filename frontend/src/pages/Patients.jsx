import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowUpDown, Eye, Plus, RotateCw, Search, Trash2, UserRoundPen } from 'lucide-react';
import { format, isValid, parseISO } from 'date-fns';
import { toast } from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';
import { appointmentService, getApiErrorMessage, patientService } from '../services/api';
import { DataTable, DeleteConfirmModal, Modal } from '../components/common';
import { firstValidationMessage, patientSchema } from '../schemas/formSchemas';

const unwrapList = (response) => response?.data?.data ?? response?.data ?? [];
const emptyForm = () => ({ firstName: '', lastName: '', phone: '', email: '', dateOfBirth: '', gender: 'female', status: 'active', bloodGroup: '', allergies: '', medicalHistory: '', assignedDentist: '', street: '', city: '', state: '', zipCode: '', emergencyName: '', emergencyPhone: '', emergencyRelation: '' });
const patientName = (patient) => patient?.fullName || `${patient?.firstName || ''} ${patient?.lastName || ''}`.trim() || patient?.name || 'Patient';
const dateLabel = (value) => { const date = value ? (typeof value === 'string' ? parseISO(value) : new Date(value)) : null; return date && isValid(date) ? format(date, 'MMM d, yyyy') : '—'; };

export default function Patients() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'administrator';
  const canEditPatient = ['administrator', 'dentist', 'receptionist'].includes(user?.role);
  const canEditMedicalHistory = ['administrator', 'dentist'].includes(user?.role);
  const canAssignDentist = ['administrator', 'receptionist'].includes(user?.role);
  const navigate = useNavigate();
  const [patients, setPatients] = useState([]);
  const [dentists, setDentists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [sort, setSort] = useState('createdAt');
  const [order, setOrder] = useState('desc');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const [form, setForm] = useState(emptyForm);

  const loadPatients = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const response = await patientService.getAll({ page, limit: 10, search: search.trim() || undefined, status: status || undefined, sort, order });
      const rows = unwrapList(response);
      const pagination = response?.pagination || response?.data?.pagination || {};
      setPatients(Array.isArray(rows) ? rows : []);
      setTotalPages(Number(pagination.totalPages || 1)); setTotal(Number(pagination.total ?? response?.total ?? rows.length));
    } catch (err) { setError(getApiErrorMessage(err, 'Patient records could not be loaded.')); }
    finally { setLoading(false); }
  }, [page, search, status, sort, order]);
  useEffect(() => { const timer = window.setTimeout(loadPatients, search ? 260 : 0); return () => window.clearTimeout(timer); }, [loadPatients, search]);

  useEffect(() => {
    if (!canAssignDentist) return undefined;
    let active = true;
    appointmentService.getDentists().then((response) => {
      const rows = unwrapList(response);
      if (active) setDentists(Array.isArray(rows) ? rows : []);
    }).catch((err) => {
      if (active) toast.error(getApiErrorMessage(err, 'The dentist directory could not be loaded.'));
    });
    return () => { active = false; };
  }, [canAssignDentist]);

  const openForm = (patient = null) => {
    setFormError(''); setSelectedPatient(patient);
    if (!patient) { setForm(emptyForm()); setIsModalOpen(true); return; }
    const history = patient.medicalHistory && typeof patient.medicalHistory === 'object' ? patient.medicalHistory : {};
    setForm({
      firstName: patient.firstName || '', lastName: patient.lastName || '', phone: patient.phone || '', email: patient.email || '',
      dateOfBirth: patient.dateOfBirth ? format(parseISO(String(patient.dateOfBirth).slice(0, 10)), 'yyyy-MM-dd') : '', gender: patient.gender || 'female', status: patient.status || 'active',
      bloodGroup: patient.bloodGroup || history.bloodGroup || '', allergies: (patient.allergies || history.allergies || []).join(', '),
      medicalHistory: typeof patient.medicalHistory === 'string' ? patient.medicalHistory : history.notes || '',
      assignedDentist: patient.assignedDentist?._id || patient.assignedDentist || '',
      street: patient.address?.street || '', city: patient.address?.city || '', state: patient.address?.state || '', zipCode: patient.address?.zipCode || '',
      emergencyName: patient.emergencyContact?.name || '', emergencyPhone: patient.emergencyContact?.phone || '', emergencyRelation: patient.emergencyContact?.relationship || patient.emergencyContact?.relation || '',
    });
    setIsModalOpen(true);
  };

  const savePatient = async (event) => {
    event.preventDefault(); setFormError('');
    const allergies = form.allergies.split(',').map((item) => item.trim()).filter(Boolean);
    const payload = {
      name: `${form.firstName.trim()} ${form.lastName.trim()}`.trim(), phone: form.phone.trim(), email: form.email.trim() || null,
      dateOfBirth: form.dateOfBirth, gender: form.gender, status: form.status,
      address: { street: form.street.trim(), city: form.city.trim(), state: form.state.trim(), zipCode: form.zipCode.trim() },
      emergencyContact: { name: form.emergencyName.trim(), phone: form.emergencyPhone.trim(), relationship: form.emergencyRelation.trim() },
    };
    if (!selectedPatient || canEditMedicalHistory) payload.medicalHistory = { allergies, bloodGroup: form.bloodGroup, notes: form.medicalHistory.trim(), medications: selectedPatient?.medications || [], chronicConditions: selectedPatient?.chronicConditions || [] };
    if (canAssignDentist) payload.assignedDentist = form.assignedDentist || null;
    const validation = patientSchema.safeParse(payload);
    if (!validation.success) { setFormError(firstValidationMessage(validation)); return; }
    setSaving(true);
    try {
      if (selectedPatient) await patientService.update(selectedPatient._id || selectedPatient.id, validation.data);
      else await patientService.create(validation.data);
      toast.success(selectedPatient ? 'Patient record updated.' : 'Patient added.'); setIsModalOpen(false); setSelectedPatient(null); await loadPatients();
    } catch (err) { const message = getApiErrorMessage(err, 'Patient record could not be saved.'); setFormError(message); toast.error(message); }
    finally { setSaving(false); }
  };

  const deletePatient = async () => {
    if (!selectedPatient) return;
    setSaving(true);
    try { await patientService.delete(selectedPatient._id || selectedPatient.id); toast.success('Patient record deleted.'); setConfirmDelete(false); setSelectedPatient(null); await loadPatients(); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Patient record could not be deleted.')); }
    finally { setSaving(false); }
  };

  const changeSort = (key) => { if (sort === key) setOrder((value) => value === 'asc' ? 'desc' : 'asc'); else { setSort(key); setOrder('asc'); } setPage(1); };
  const sortHeader = (key, label) => <button type="button" onClick={() => changeSort(key)} className="inline-flex min-h-8 items-center gap-1.5 hover:text-dental-deep" aria-label={`Sort by ${label}`}><span>{label}</span><ArrowUpDown size={13} /></button>;
  const columns = [
    { key: 'name', label: sortHeader('name', 'Patient'), sortable: false, render: (_, row) => <span><span className="font-semibold text-dental-ink">{patientName(row)}</span><span className="mt-1 block font-mono text-[11px] text-dental-accent">{row.patientNumber || row.patientId || ''}</span></span> },
    { key: 'phone', label: sortHeader('phone', 'Phone'), sortable: false },
    { key: 'email', label: 'Email', sortable: false },
    { key: 'gender', label: 'Gender', sortable: false, render: (value) => value ? value.charAt(0).toUpperCase() + value.slice(1) : '—' },
    { key: 'status', label: 'Status', sortable: false, render: (value) => value || '�' },
    { key: 'createdAt', label: sortHeader('createdAt', 'Registered'), sortable: false, render: dateLabel },
    { key: 'actions', label: 'Actions', sortable: false, render: (_, row) => <div className="flex items-center gap-1">{(user?.role !== 'dentist' || row.canViewProfile) && <button type="button" className="icon-button h-10 w-10" title="View patient" aria-label={`View ${patientName(row)}`} onClick={(event) => { event.stopPropagation(); navigate(`/patients/${row._id || row.id}`); }}><Eye size={17} /></button>}{canEditPatient && (user?.role !== 'dentist' || row.canAccessClinical) && <button type="button" className="icon-button h-10 w-10 text-dental-accent" title="Edit patient" aria-label={`Edit ${patientName(row)}`} onClick={(event) => { event.stopPropagation(); openForm(row); }}><UserRoundPen size={17} /></button>}{isAdmin && <button type="button" className="icon-button h-10 w-10 text-rose-700 hover:bg-rose-50" title="Delete patient" aria-label={`Delete ${patientName(row)}`} onClick={(event) => { event.stopPropagation(); setSelectedPatient(row); setConfirmDelete(true); }}><Trash2 size={17} /></button>}</div> },
  ];

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">Patients</h1><p className="page-subtitle">Search and manage patient demographics and care records.</p></div><button type="button" className="btn-primary" onClick={() => openForm()}><Plus size={17} />Add patient</button></div>
    <section className="panel mb-5 grid gap-3 p-4 sm:grid-cols-[1fr_200px] sm:p-5"><label className="relative block"><Search size={17} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><span className="sr-only">Search name, phone, email, or patient number</span><input type="search" className="control pl-10" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} placeholder="Search name, phone, email, or patient number" /></label><label><span className="sr-only">Filter by patient status</span><select className="control" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}><option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option><option value="archived">Archived</option></select></label></section>
    <DataTable columns={columns} data={patients} loading={loading} error={error} onRetry={loadPatients} searchable={false} onRowClick={(row) => { if (user?.role !== 'dentist' || row.canViewProfile) navigate(`/patients/${row._id || row.id}`); }} currentPage={page} totalPages={totalPages} total={total} pageSize={10} onPageChange={setPage} emptyMessage="No patients match this search. Add a patient record to get started." />

    <Modal isOpen={isModalOpen} onClose={() => !saving && setIsModalOpen(false)} title={selectedPatient ? 'Edit patient record' : 'Add patient'} size="lg">
      <form onSubmit={savePatient} className="space-y-5">
        <section><h3 className="mb-3 text-sm font-semibold text-dental-deep">Personal information</h3><div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">First name *</span><input required className="control" value={form.firstName} onChange={(e) => setForm((current) => ({ ...current, firstName: e.target.value }))} /></label><label><span className="field-label">Last name *</span><input required className="control" value={form.lastName} onChange={(e) => setForm((current) => ({ ...current, lastName: e.target.value }))} /></label><label><span className="field-label">Phone *</span><input required type="tel" className="control" value={form.phone} onChange={(e) => setForm((current) => ({ ...current, phone: e.target.value }))} /></label><label><span className="field-label">Email</span><input type="email" className="control" value={form.email} onChange={(e) => setForm((current) => ({ ...current, email: e.target.value }))} /></label><label><span className="field-label">Date of birth *</span><input required type="date" className="control" value={form.dateOfBirth} onChange={(e) => setForm((current) => ({ ...current, dateOfBirth: e.target.value }))} /></label><label><span className="field-label">Gender *</span><select required className="control" value={form.gender} onChange={(e) => setForm((current) => ({ ...current, gender: e.target.value }))}><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option></select></label></div></section>
        {canAssignDentist && <section className="border-t border-dental-border pt-5"><h3 className="mb-3 text-sm font-semibold text-dental-deep">Care team</h3><label><span className="field-label">Assigned doctor</span><select className="control" value={form.assignedDentist} onChange={(event) => setForm((current) => ({ ...current, assignedDentist: event.target.value }))}><option value="">Unassigned</option>{dentists.map((dentist) => <option key={dentist._id || dentist.id} value={dentist._id || dentist.id}>{dentist.name}{dentist.specialization ? ` · ${dentist.specialization}` : ''}</option>)}</select><span className="field-help">The assigned doctor can access this patient’s clinical chart and X-rays.</span></label></section>}
        {(!selectedPatient || canEditMedicalHistory) && <section className="border-t border-dental-border pt-5"><h3 className="mb-3 text-sm font-semibold text-dental-deep">Medical information</h3><div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Blood group</span><select className="control" value={form.bloodGroup} onChange={(e) => setForm((current) => ({ ...current, bloodGroup: e.target.value }))}><option value="">Not recorded</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((group) => <option key={group}>{group}</option>)}</select></label><label><span className="field-label">Allergies</span><input className="control" value={form.allergies} onChange={(e) => setForm((current) => ({ ...current, allergies: e.target.value }))} placeholder="Separate items with commas" /><span className="field-help">Add each allergy separated by a comma.</span></label><label className="sm:col-span-2"><span className="field-label">Medical history</span><textarea rows="3" className="control min-h-24" value={form.medicalHistory} onChange={(e) => setForm((current) => ({ ...current, medicalHistory: e.target.value }))} /></label></div></section>}
        <label><span className="field-label">Patient status</span><select className="control" value={form.status} onChange={(e) => setForm((current) => ({ ...current, status: e.target.value }))}><option value="active">Active</option><option value="inactive">Inactive</option><option value="archived">Archived</option></select></label>
        <section className="border-t border-dental-border pt-5"><h3 className="mb-3 text-sm font-semibold text-dental-deep">Address and emergency contact</h3><div className="grid gap-4 sm:grid-cols-2"><label className="sm:col-span-2"><span className="field-label">Street address</span><input className="control" value={form.street} onChange={(e) => setForm((current) => ({ ...current, street: e.target.value }))} /></label><label><span className="field-label">City</span><input className="control" value={form.city} onChange={(e) => setForm((current) => ({ ...current, city: e.target.value }))} /></label><label><span className="field-label">State</span><input className="control" value={form.state} onChange={(e) => setForm((current) => ({ ...current, state: e.target.value }))} /></label><label><span className="field-label">ZIP / postal code</span><input className="control" value={form.zipCode} onChange={(e) => setForm((current) => ({ ...current, zipCode: e.target.value }))} /></label><label><span className="field-label">Emergency contact</span><input className="control" value={form.emergencyName} onChange={(e) => setForm((current) => ({ ...current, emergencyName: e.target.value }))} /></label><label><span className="field-label">Contact phone</span><input type="tel" className="control" value={form.emergencyPhone} onChange={(e) => setForm((current) => ({ ...current, emergencyPhone: e.target.value }))} /></label><label><span className="field-label">Relationship</span><input className="control" value={form.emergencyRelation} onChange={(e) => setForm((current) => ({ ...current, emergencyRelation: e.target.value }))} /></label></div></section>
        {formError && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{formError}</p>}
        <div className="flex flex-col-reverse gap-3 border-t border-dental-border pt-4 sm:flex-row sm:justify-end"><button type="button" className="btn-secondary" onClick={() => setIsModalOpen(false)} disabled={saving}>Cancel</button><button type="submit" className="btn-primary" disabled={saving}>{saving ? <RotateCw size={16} className="animate-spin" /> : <Plus size={16} />}{selectedPatient ? 'Save changes' : 'Save patient'}</button></div>
      </form>
    </Modal>
    <DeleteConfirmModal isOpen={confirmDelete} onClose={() => !saving && setConfirmDelete(false)} onConfirm={deletePatient} itemName={patientName(selectedPatient)} isDeleting={saving} title="Delete patient record" />
  </div>;
}
