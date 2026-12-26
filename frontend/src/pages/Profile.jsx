import React, { useCallback, useEffect, useState } from 'react';
import { useClerk } from '@clerk/clerk-react';
import { Camera, Check, KeyRound, Mail, Phone, Save, ShieldCheck, UserRound } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';
import { getApiErrorMessage, patientService } from '../services/api';
import { Avatar } from '../components/common';
import { firstValidationMessage, medicalHistorySchema, profileSchema } from '../schemas/formSchemas';

const roleName = (role) => ({ administrator: 'Admin', admin: 'Admin', dentist: 'Doctor', receptionist: 'Receptionist', patient: 'Patient' }[role] || 'Clinic member');

export default function Profile() {
  const { user, clerkUser, updateProfile } = useAuth();
  const clerk = useClerk();
  const [form, setForm] = useState({ name: '', phone: '' });
  const [saving, setSaving] = useState(false);
  const [medical, setMedical] = useState({ allergies: '', medications: '', chronicConditions: '', bloodGroup: '', notes: '' });
  const [emergency, setEmergency] = useState({ name: '', relationship: '', phone: '' });
  const [medicalLoading, setMedicalLoading] = useState(false);
  const [medicalError, setMedicalError] = useState('');
  const isPatient = user?.role === 'patient';

  useEffect(() => setForm({ name: user?.name || '', phone: user?.phone || '' }), [user?.name, user?.phone]);
  const loadMedical = useCallback(async (isActive = () => true) => {
    if (!isPatient) return;
    setMedicalLoading(true); setMedicalError('');
    try {
      const response = await patientService.getMe();
      if (!isActive()) return;
      const record = response?.data || {};
      setEmergency({ name: record.emergencyContact?.name || '', relationship: record.emergencyContact?.relationship || '', phone: record.emergencyContact?.phone || '' });
      setMedical({ allergies: (record.allergies || []).join(', '), medications: (record.medications || []).join(', '), chronicConditions: (record.chronicConditions || []).join(', '), bloodGroup: record.bloodGroup || '', notes: record.medicalHistory || '' });
    } catch (error) { if (isActive()) setMedicalError(getApiErrorMessage(error, 'Medical information could not be loaded.')); }
    finally { if (isActive()) setMedicalLoading(false); }
  }, [isPatient]);
  useEffect(() => {
    let active = true;
    loadMedical(() => active);
    return () => { active = false; };
  }, [loadMedical]);

  const save = async (event) => {
    event.preventDefault();
    const validation = profileSchema.safeParse({ name: form.name.trim(), phone: form.phone.trim() });
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setSaving(true);
    try {
      await updateProfile(validation.data);
      toast.success('Profile details saved.');
    } catch (error) {
      toast.error(getApiErrorMessage(error, 'Profile details could not be saved.'));
    } finally { setSaving(false); }
  };
  const saveMedical = async (event) => {
    event.preventDefault();
    if (medicalLoading || medicalError) return;
    const split = (value) => value.split(',').map((item) => item.trim()).filter(Boolean);
    const validation = medicalHistorySchema.safeParse({ allergies: split(medical.allergies), medications: split(medical.medications), chronicConditions: split(medical.chronicConditions), bloodGroup: medical.bloodGroup, notes: medical.notes });
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setSaving(true);
    try {
      await patientService.updateMedicalHistory(validation.data);
      toast.success('Medical information saved for your care team.');
    } catch (error) { toast.error(getApiErrorMessage(error, 'Medical information could not be saved.')); }
    finally { setSaving(false); }
  };

  const openClerkProfile = () => {
    if (typeof clerk.openUserProfile === 'function') clerk.openUserProfile();
    else toast.error('Account settings are unavailable right now.');
  };
  const saveEmergency = async (event) => {
    event.preventDefault();
    if (medicalLoading || medicalError) return;
    setSaving(true);
    try {
      await patientService.updateEmergencyContact(emergency);
      toast.success('Emergency contact saved.');
    } catch (error) { toast.error(getApiErrorMessage(error, 'Emergency contact could not be saved.')); }
    finally { setSaving(false); }
  };
  const avatar = clerkUser?.imageUrl || user?.avatar;

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">Profile</h1><p className="page-subtitle">Update your contact details and manage your sign-in settings.</p></div></div>
    <div className="grid items-start gap-5 lg:grid-cols-[.72fr_1.28fr]">
      <section className="panel panel-pad text-center">
        <div className="relative mx-auto mb-4 h-24 w-24"><Avatar name={user?.name || user?.email} src={avatar} size="xl" shape="rounded-3xl" className="bg-dental-deep text-white" /><button type="button" onClick={openClerkProfile} className="absolute -bottom-2 -right-2 flex h-10 w-10 items-center justify-center rounded-xl border-2 border-white bg-dental-accent text-white shadow-sm transition hover:bg-dental-deep" aria-label="Change profile photo"><Camera size={17} /></button></div>
        <h2 className="text-lg font-semibold text-dental-deep">{user?.name || 'Your account'}</h2>
        <p className="mt-1 truncate text-sm text-dental-slate">{user?.email || 'Email not available'}</p>
        <span className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-dental-border bg-dental-mint px-3 py-1.5 text-xs font-semibold text-dental-deep"><ShieldCheck size={14} />{roleName(user?.role)}</span>
        <p className="mt-4 text-xs leading-5 text-dental-slate">Your clinic role is assigned by an administrator and cannot be edited here.</p>
      </section>

      <div className="space-y-5">
        <section className="panel panel-pad">
          <div className="mb-5 flex items-start gap-3"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><UserRound size={19} /></span><div><h2 className="section-heading">Personal information</h2><p className="mt-1 text-sm text-dental-slate">Details shown to your care team.</p></div></div>
          <form onSubmit={save} className="space-y-4">
            <label><span className="field-label">Full name <span className="text-rose-700">*</span></span><input required autoComplete="name" maxLength={120} className="control" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} /></label>
            <label><span className="field-label">Email address</span><span className="relative block"><Mail size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input type="email" autoComplete="email" className="control cursor-not-allowed bg-dental-porcelain pl-10" value={user?.email || ''} disabled /></span><span className="field-help">Email is managed by your secure sign-in account.</span></label>
            <label><span className="field-label">Phone number</span><span className="relative block"><Phone size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input type="tel" autoComplete="tel" maxLength={40} className="control pl-10" value={form.phone} onChange={(event) => setForm((current) => ({ ...current, phone: event.target.value }))} /></span></label>
            <div className="flex justify-end border-t border-dental-border pt-4"><button type="submit" className="btn-primary" disabled={saving}><Save size={16} />{saving ? 'Saving…' : 'Save changes'}</button></div>
          </form>
        </section>

        {isPatient && !medicalLoading && !medicalError && <section className="panel panel-pad">
          <h2 className="section-heading">Emergency contact</h2>
          <p className="mt-1 text-sm text-dental-slate">Add someone the clinic can contact in an emergency.</p>
          <form onSubmit={saveEmergency} className="mt-4 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              {[['name', 'Contact name', 100], ['relationship', 'Relationship', 60], ['phone', 'Phone number', 32]].map(([field, label, length]) => <label key={field}>
                <span className="field-label">{label}</span>
                <input className="control" type={field === 'phone' ? 'tel' : 'text'} maxLength={length} value={emergency[field]} onChange={(event) => setEmergency((current) => ({ ...current, [field]: event.target.value }))} />
              </label>)}
            </div>
            <div className="flex justify-end"><button className="btn-primary" type="submit" disabled={saving}><Save size={16} />{saving ? 'Saving…' : 'Save emergency contact'}</button></div>
          </form>
        </section>}
        {isPatient && medicalLoading && <div className="panel flex items-center gap-3 p-4 text-sm text-dental-slate" role="status" aria-busy="true"><span className="skeleton h-5 w-5 rounded-full" />Loading your medical information…</div>}
        {isPatient && medicalError && <div className="panel flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"><p role="alert" className="text-sm text-rose-800">{medicalError}</p><button type="button" className="btn-secondary" onClick={loadMedical}><Save size={16} />Retry</button></div>}

        {isPatient && <section className="panel panel-pad"><div className="mb-5 flex items-start gap-3"><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-50 text-amber-700"><ShieldCheck size={19} /></span><div><h2 className="section-heading">Medical information</h2><p className="mt-1 text-sm text-dental-slate">Keep your allergies, medicines, and health notes current for your dentist.</p></div></div><form onSubmit={saveMedical} className="space-y-4"><div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Allergies</span><input className="control" value={medical.allergies} onChange={(event) => setMedical((current) => ({ ...current, allergies: event.target.value }))} placeholder="Separate items with commas" /></label><label><span className="field-label">Current medications</span><input className="control" value={medical.medications} onChange={(event) => setMedical((current) => ({ ...current, medications: event.target.value }))} placeholder="Separate items with commas" /></label><label><span className="field-label">Ongoing conditions</span><input className="control" value={medical.chronicConditions} onChange={(event) => setMedical((current) => ({ ...current, chronicConditions: event.target.value }))} placeholder="Separate items with commas" /></label><label><span className="field-label">Blood group</span><select className="control" value={medical.bloodGroup} onChange={(event) => setMedical((current) => ({ ...current, bloodGroup: event.target.value }))}><option value="">Not recorded</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((group) => <option key={group}>{group}</option>)}</select></label></div><label><span className="field-label">Medical notes</span><textarea rows="4" maxLength={10000} className="control" value={medical.notes} onChange={(event) => setMedical((current) => ({ ...current, notes: event.target.value }))} /></label><div className="flex justify-end border-t border-dental-border pt-4"><button type="submit" className="btn-primary" disabled={saving}><Save size={16} />{saving ? 'Saving…' : 'Save medical info'}</button></div></form></section>}

        <section className="panel flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="flex items-start gap-3"><span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><KeyRound size={19} /></span><div><h2 className="text-base font-semibold text-dental-deep">Password and profile photo</h2><p className="mt-1 max-w-lg text-sm leading-6 text-dental-slate">Manage your password and account photo in Clerk’s secure account settings.</p></div></div>
          <button type="button" className="btn-secondary shrink-0" onClick={openClerkProfile}><Check size={16} />Open account settings</button>
        </section>
      </div>
    </div>
  </div>;
}
