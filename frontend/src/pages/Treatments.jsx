import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Activity, CircleDollarSign, Plus, RotateCw, Save, Trash2 } from 'lucide-react';
import { format, isValid, parseISO } from 'date-fns';
import { toast } from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';
import { appointmentService, getApiErrorMessage, patientService, treatmentService } from '../services/api';
import { Badge, DataTable, EmptyState, LoadingSpinner, Modal } from '../components/common';
import { firstValidationMessage, treatmentSchema } from '../schemas/formSchemas';
import { formatPKR } from '../utils/currency';

const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const asList = (response) => { const value = unwrap(response); return Array.isArray(value) ? value : []; };
const makeMedication = () => ({ medication: '', dosage: '', frequency: '', duration: '', instructions: '' });
const emptyForm = () => ({ patientId: '', dentistId: '', appointmentId: '', procedure: '', diagnosis: '', teeth: [], treatmentCost: '', discount: '0', insuranceCovered: '0', status: 'planned', notes: '', prescriptions: [makeMedication()] });
const patientName = (patient) => patient?.fullName || `${patient?.firstName || ''} ${patient?.lastName || ''}`.trim() || patient?.name || 'Patient';
const dateLabel = (value) => { const date = value ? (typeof value === 'string' ? parseISO(value) : new Date(value)) : null; return date && isValid(date) ? format(date, 'MMM d, yyyy') : '—'; };
const teeth = Array.from({ length: 32 }, (_, index) => index + 1);

export default function Treatments({ patientPortal = false }) {
  const { user } = useAuth();
  const isPatient = patientPortal || user?.role === 'patient';
  const readOnly = isPatient || user?.role === 'receptionist';
  const [treatments, setTreatments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [dentists, setDentists] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState({ patient: '', dentist: '', status: '' });
  const [modalOpen, setModalOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const [prescriptionError, setPrescriptionError] = useState(null);
  const formRef = useRef(null);
  const [form, setForm] = useState(emptyForm);

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      if (isPatient) {
        const patientRows = asList(await patientService.getAll({ page: 1, limit: 1 }));
        const ownPatient = patientRows[0];
        if (!ownPatient) { setTreatments([]); setLoading(false); return; }
        setTreatments(asList(await treatmentService.getByPatient(ownPatient._id || ownPatient.id)));
      } else {
        const response = await treatmentService.getAll({ page: 1, limit: 100, ...(filter.patient ? { patient: filter.patient } : {}), ...(filter.dentist ? { dentist: filter.dentist } : {}), ...(filter.status ? { status: filter.status } : {}) });
        setTreatments(asList(response));
      }
    } catch (err) { setError(getApiErrorMessage(err, 'Treatment records could not be loaded.')); }
    finally { setLoading(false); }
  }, [filter, isPatient]);
  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    if (readOnly) return undefined;
    let mounted = true;
    Promise.allSettled([patientService.getAll({ page: 1, limit: 100 }), appointmentService.getDentists()]).then(([patientResult, dentistResult]) => {
      if (!mounted) return;
      if (patientResult.status === 'fulfilled') setPatients(asList(patientResult.value).filter((p) => user?.role !== 'dentist' || p.canAccessClinical));
      else toast.error('Patient options could not be loaded.');
      if (dentistResult.status === 'fulfilled') setDentists(asList(dentistResult.value));
      else toast.error('Doctor options could not be loaded.');
    });
    return () => { mounted = false; };
  }, [readOnly, user?.role]);

  useEffect(() => {
    if (!modalOpen || !form.patientId) { setAppointments([]); return undefined; }
    let mounted = true;
    appointmentService.getAll({ patient: form.patientId }).then((response) => { if (mounted) setAppointments(asList(response)); }).catch(() => { if (mounted) setAppointments([]); });
    return () => { mounted = false; };
  }, [modalOpen, form.patientId]);

  const cost = useMemo(() => Math.max(0, Number(form.treatmentCost || 0) - Number(form.discount || 0) - Number(form.insuranceCovered || 0)), [form.treatmentCost, form.discount, form.insuranceCovered]);
  const estimatedTotal = treatments.filter((item) => ['planned', 'in-progress'].includes(item.status)).reduce((sum, item) => sum + Number(item.costDetails?.finalAmount ?? item.cost ?? 0), 0);

  const openForm = (treatment = null) => {
    setSelected(treatment); setFormError(''); setPrescriptionError(null);
    if (!treatment) { setForm(emptyForm()); setModalOpen(true); return; }
    const costDetails = treatment.costDetails || {};
    const prescriptions = Array.isArray(treatment.prescriptions) ? treatment.prescriptions : [];
    setForm({ patientId: treatment.patient?._id || treatment.patientId || treatment.patient || '', dentistId: treatment.dentist?._id || treatment.dentistId || '', appointmentId: treatment.appointment?._id || treatment.appointmentId || '', procedure: treatment.procedure || treatment.treatmentType || '', diagnosis: treatment.diagnosis || '', teeth: Array.isArray(treatment.teeth) ? treatment.teeth.map((tooth) => Number(tooth.toothNumber || tooth)) : Array.isArray(treatment.teethNumbers) ? treatment.teethNumbers.map(Number) : [], treatmentCost: String(costDetails.treatmentCost ?? treatment.cost ?? ''), discount: String(costDetails.discount ?? 0), insuranceCovered: String(costDetails.insuranceCovered ?? 0), status: treatment.status || 'planned', notes: treatment.notes || '', prescriptions: prescriptions.length ? prescriptions.map((item) => ({ medication: item.medication || '', dosage: item.dosage || '', frequency: item.frequency || '', duration: item.duration || '', instructions: item.instructions || '' })) : [makeMedication()] });
    setModalOpen(true);
  };

  const saveTreatment = async (event) => {
    event.preventDefault(); setFormError(''); setPrescriptionError(null);
    const requiredFields = { medication: 'Medication name', dosage: 'Dose', frequency: 'Frequency', duration: 'Duration' };
    for (const [index, row] of form.prescriptions.entries()) {
      if (!Object.keys(requiredFields).some((key) => String(row[key] || '').trim())) continue;
      const missing = Object.keys(requiredFields).find((key) => !String(row[key] || '').trim());
      if (missing) {
        const message = `${requiredFields[missing]} is required for medication ${index + 1}. Complete the row or remove it.`;
        setPrescriptionError({ index, field: missing, message });
        setFormError(message);
        formRef.current?.querySelector(`[data-prescription-field="${index}-${missing}"]`)?.focus();
        return;
      }
    }
    if (!form.patientId || !form.procedure.trim() || !form.diagnosis.trim()) { setFormError('Select a patient and enter a procedure and diagnosis.'); return; }
    if (user?.role === 'administrator' && !form.dentistId) { setFormError('Select the attending dentist.'); return; }
    const cleanPrescriptions = form.prescriptions.filter((item) => item.medication.trim()).map((item) => ({ ...item, medication: item.medication.trim(), dosage: item.dosage.trim(), frequency: item.frequency.trim(), duration: item.duration.trim() }));
    const treatmentCost = Number(form.treatmentCost || 0); const discount = Number(form.discount || 0); const insuranceCovered = Number(form.insuranceCovered || 0);
    if ([treatmentCost, discount, insuranceCovered].some((value) => value < 0) || discount + insuranceCovered > treatmentCost) { setFormError('Discount and insurance cannot exceed the treatment cost.'); return; }
    const payload = { patientId: form.patientId, dentistId: form.dentistId || undefined, appointmentId: form.appointmentId || undefined, treatmentType: form.procedure.trim(), diagnosis: form.diagnosis.trim(), teeth: form.teeth.map((toothNumber) => ({ toothNumber })), procedure: { description: form.procedure.trim(), notes: form.notes.trim() }, prescriptions: cleanPrescriptions, cost: { treatmentCost, discount, insuranceCovered, finalAmount: cost, paymentStatus: 'pending' }, status: form.status, notes: form.notes.trim() };
    const validation = treatmentSchema.safeParse(payload);
    if (!validation.success) { const message = firstValidationMessage(validation); setFormError(message); return; }
    setSaving(true);
    try { if (selected) await treatmentService.update(selected._id || selected.id, validation.data); else await treatmentService.create(validation.data); toast.success(selected ? 'Treatment updated.' : 'Treatment recorded.'); setModalOpen(false); await load(); }
    catch (err) { const message = getApiErrorMessage(err, 'Treatment could not be saved.'); setFormError(message); toast.error(message); }
    finally { setSaving(false); }
  };

  const columns = [
    { key: 'patient', label: 'Patient', sortable: false, render: (value) => <span className="font-semibold">{patientName(value)}</span> },
    { key: 'procedure', label: 'Procedure', render: (value, row) => value || row.treatmentType || 'Treatment' },
    { key: 'teethNumbers', label: 'Teeth', sortable: false, render: (value, row) => { const numbers = Array.isArray(value) ? value : row.teeth?.map((item) => item.toothNumber) || []; return numbers.length ? <span className="font-mono text-xs">{numbers.join(', ')}</span> : '—'; } },
    { key: 'dentist', label: 'Dentist', sortable: false, render: (value) => value?.name ? `Dr. ${value.name}` : '—' },
    { key: 'createdAt', label: 'Recorded', render: dateLabel },
    { key: 'cost', label: 'Estimated cost', render: (value, row) => formatPKR(row.costDetails?.finalAmount ?? value ?? 0) },
    { key: 'status', label: 'Status', render: (value) => <Badge status={value || 'planned'} /> },
    ...(!readOnly ? [{ key: 'actions', label: 'Actions', sortable: false, render: (_, row) => <button type="button" className="btn-ghost min-h-10 px-3 text-xs" onClick={() => openForm(row)}>Edit</button> }] : []),
  ];

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">{isPatient ? 'My treatments' : 'Treatments'}</h1><p className="page-subtitle">{isPatient ? 'Review the care and procedures in your record.' : readOnly ? 'View treatment records for the clinic.' : 'Track treatment plans, procedure notes, and estimated cost.'}</p></div>{!readOnly && <button type="button" className="btn-primary" onClick={() => openForm()}><Plus size={17} />Add treatment</button>}</div>
    {!readOnly && <div className="mb-5 grid gap-4 sm:grid-cols-[1fr_1fr_1fr_auto]"><label><span className="sr-only">Filter by patient</span><select className="control" value={filter.patient} onChange={(e) => setFilter((current) => ({ ...current, patient: e.target.value }))}><option value="">All patients</option>{patients.map((patient) => <option key={patient._id || patient.id} value={patient._id || patient.id}>{patientName(patient)}</option>)}</select></label><label><span className="sr-only">Filter by dentist</span><select className="control" value={filter.dentist} onChange={(e) => setFilter((current) => ({ ...current, dentist: e.target.value }))}><option value="">All dentists</option>{dentists.map((dentist) => <option key={dentist._id || dentist.id} value={dentist._id || dentist.id}>{dentist.name}</option>)}</select></label><label><span className="sr-only">Filter by treatment status</span><select className="control" value={filter.status} onChange={(e) => setFilter((current) => ({ ...current, status: e.target.value }))}><option value="">All statuses</option><option value="planned">Planned</option><option value="in-progress">In progress</option><option value="completed">Completed</option></select></label><div className="flex items-center gap-2 rounded-xl border border-dental-border bg-white px-4 text-sm"><CircleDollarSign size={18} className="text-dental-accent" /><span className="text-dental-slate">Estimated active:</span><b className="text-dental-deep">${estimatedTotal.toFixed(2)}</b></div></div>}
    {error ? <div className="panel flex flex-col items-center p-10 text-center"><p role="alert" className="text-sm text-rose-700">{error}</p><button className="btn-secondary mt-4" type="button" onClick={load}><RotateCw size={16} />Retry</button></div> : loading ? <div className="panel space-y-4 p-5">{[1, 2, 3, 4].map((item) => <div key={item} className="skeleton h-12 w-full" />)}</div> : treatments.length ? <DataTable columns={columns} data={treatments} emptyMessage="No treatment records match these filters." /> : <EmptyState icon={Activity} title="No treatment records found" description={isPatient ? 'Your treatment history will appear here when the clinic adds it to your record.' : 'Add a treatment plan to start a clinical record.'} actionButton={!readOnly ? <button type="button" className="btn-primary" onClick={() => openForm()}><Plus size={16} />Add treatment</button> : null} />}

    <Modal isOpen={modalOpen} onClose={() => !saving && setModalOpen(false)} title={selected ? 'Update treatment' : 'Record treatment'} size="xl">
      <form ref={formRef} onSubmit={saveTreatment} className="space-y-5">
        <div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Patient *</span><select required className="control" disabled={!!selected} value={form.patientId} onChange={(e) => setForm((current) => ({ ...current, patientId: e.target.value, appointmentId: '' }))}><option value="">Select patient</option>{patients.map((patient) => <option key={patient._id || patient.id} value={patient._id || patient.id}>{patientName(patient)}{patient.patientNumber ? ` · ${patient.patientNumber}` : ''}</option>)}</select></label><label><span className="field-label">Attending dentist {user?.role === 'administrator' ? '*' : ''}</span><select required={user?.role === 'administrator'} className="control" value={form.dentistId} onChange={(e) => setForm((current) => ({ ...current, dentistId: e.target.value }))}><option value="">{user?.role === 'administrator' ? 'Select a dentist' : 'Current clinician'}</option>{dentists.map((dentist) => <option key={dentist._id || dentist.id} value={dentist._id || dentist.id}>{dentist.name}</option>)}</select></label></div>
        <div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Related appointment</span><select className="control" value={form.appointmentId} onChange={(e) => setForm((current) => ({ ...current, appointmentId: e.target.value }))}><option value="">No appointment selected</option>{appointments.map((appointment) => <option key={appointment._id || appointment.id} value={appointment._id || appointment.id}>{dateLabel(appointment.date)} · {appointment.type || 'Visit'} ({appointment.status})</option>)}</select></label><label><span className="field-label">Status *</span><select className="control" value={form.status} onChange={(e) => setForm((current) => ({ ...current, status: e.target.value }))}>{(selected ? [selected.status, ...(selected.status === 'planned' ? ['in-progress'] : selected.status === 'in-progress' ? ['completed'] : [])] : ['planned']).filter(Boolean).map((status) => <option key={status} value={status}>{status.replace('-', ' ')}</option>)}</select></label></div>
        <label><span className="field-label">Procedure *</span><input required className="control" value={form.procedure} onChange={(e) => setForm((current) => ({ ...current, procedure: e.target.value }))} /></label>
        <section><div className="mb-3 flex items-center justify-between"><div><h3 className="field-label mb-0">Universal tooth chart</h3><p className="field-help">Select any teeth involved in this treatment.</p></div><span className="text-xs font-medium text-dental-slate">{form.teeth.length} selected</span></div><div className="grid grid-cols-8 gap-2 sm:grid-cols-11">{teeth.map((tooth) => <button key={tooth} type="button" aria-pressed={form.teeth.includes(tooth)} onClick={() => setForm((current) => ({ ...current, teeth: current.teeth.includes(tooth) ? current.teeth.filter((value) => value !== tooth) : [...current.teeth, tooth].sort((a, b) => a - b) }))} className={`min-h-11 rounded-xl border text-sm font-semibold transition ${form.teeth.includes(tooth) ? 'border-dental-accent bg-dental-accent text-white' : 'border-dental-border bg-white text-dental-ink hover:border-dental-accent hover:bg-dental-mint'}`}>{tooth}</button>)}</div></section>
        <label><span className="field-label">Diagnosis *</span><textarea required rows="3" className="control min-h-24" value={form.diagnosis} onChange={(e) => setForm((current) => ({ ...current, diagnosis: e.target.value }))} /></label>
        <section className="rounded-2xl border border-dental-border p-4"><div className="mb-3 flex items-center justify-between"><div><h3 className="text-sm font-semibold text-dental-deep">Medications</h3><p className="field-help">Optional prescription details for this treatment.</p></div><button type="button" className="btn-secondary min-h-10 px-3 text-xs" onClick={() => setForm((current) => ({ ...current, prescriptions: [...current.prescriptions, makeMedication()] }))}><Plus size={15} />Add row</button></div><div className="space-y-3">{form.prescriptions.map((item, index) => <div key={index} className="rounded-xl bg-dental-porcelain p-3"><div className="grid gap-2 sm:grid-cols-[1.2fr_1fr_1fr_1fr_40px]"><label><span className="field-label text-xs">Medication</span><input className="control min-h-10" data-prescription-field={`${index}-medication`} aria-invalid={prescriptionError?.index === index && prescriptionError?.field === 'medication'} value={item.medication} onChange={(e) => setForm((current) => ({ ...current, prescriptions: current.prescriptions.map((row, rowIndex) => rowIndex === index ? { ...row, medication: e.target.value } : row) }))} /></label><label><span className="field-label text-xs">Dose</span><input className="control min-h-10" data-prescription-field={`${index}-dosage`} aria-invalid={prescriptionError?.index === index && prescriptionError?.field === 'dosage'} value={item.dosage} onChange={(e) => setForm((current) => ({ ...current, prescriptions: current.prescriptions.map((row, rowIndex) => rowIndex === index ? { ...row, dosage: e.target.value } : row) }))} /></label><label><span className="field-label text-xs">Frequency</span><input className="control min-h-10" data-prescription-field={`${index}-frequency`} aria-invalid={prescriptionError?.index === index && prescriptionError?.field === 'frequency'} value={item.frequency} onChange={(e) => setForm((current) => ({ ...current, prescriptions: current.prescriptions.map((row, rowIndex) => rowIndex === index ? { ...row, frequency: e.target.value } : row) }))} /></label><label><span className="field-label text-xs">Duration</span><input className="control min-h-10" data-prescription-field={`${index}-duration`} aria-invalid={prescriptionError?.index === index && prescriptionError?.field === 'duration'} value={item.duration} onChange={(e) => setForm((current) => ({ ...current, prescriptions: current.prescriptions.map((row, rowIndex) => rowIndex === index ? { ...row, duration: e.target.value } : row) }))} /></label><button type="button" className="icon-button self-end text-rose-700 hover:bg-rose-50" aria-label={`Remove medication ${index + 1}`} onClick={() => setForm((current) => ({ ...current, prescriptions: current.prescriptions.length > 1 ? current.prescriptions.filter((_, rowIndex) => rowIndex !== index) : [makeMedication()] }))}><Trash2 size={16} /></button></div>{prescriptionError?.index === index && <p className="mt-2 text-sm text-rose-700">{prescriptionError.message}</p>}</div>)}</div></section>
        <section><h3 className="mb-3 text-sm font-semibold text-dental-deep">Estimated cost</h3><div className="grid gap-3 sm:grid-cols-3"><label><span className="field-label">Treatment cost (PKR)</span><input type="number" min="0" step="0.01" className="control" value={form.treatmentCost} onChange={(e) => setForm((current) => ({ ...current, treatmentCost: e.target.value }))} /></label><label><span className="field-label">Discount (PKR)</span><input type="number" min="0" step="0.01" className="control" value={form.discount} onChange={(e) => setForm((current) => ({ ...current, discount: e.target.value }))} /></label><label><span className="field-label">Insurance (PKR)</span><input type="number" min="0" step="0.01" className="control" value={form.insuranceCovered} onChange={(e) => setForm((current) => ({ ...current, insuranceCovered: e.target.value }))} /></label></div><p className="mt-3 rounded-xl bg-dental-mint/60 px-4 py-3 text-sm font-semibold text-dental-deep">Estimated patient cost: {formatPKR(cost)}</p></section>
        <label><span className="field-label">Treatment notes</span><textarea rows="2" className="control min-h-20" value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} /></label>
        {formError && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{formError}</p>}
        <div className="flex flex-col-reverse gap-3 border-t border-dental-border pt-4 sm:flex-row sm:justify-end"><button type="button" className="btn-secondary" onClick={() => setModalOpen(false)} disabled={saving}>Cancel</button><button type="submit" className="btn-primary" disabled={saving}>{saving ? <LoadingSpinner size="sm" /> : <Save size={16} />}{selected ? 'Save changes' : 'Record treatment'}</button></div>
      </form>
    </Modal>
  </div>;
}
