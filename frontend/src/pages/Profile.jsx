import React, { useEffect, useState } from 'react';
import { useClerk } from '@clerk/clerk-react';
import { Camera, Check, KeyRound, Mail, Phone, Save, ShieldCheck, UserRound } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';
import { getApiErrorMessage } from '../services/api';
import { Avatar } from '../components/common';

const roleName = (role) => ({ administrator: 'Admin', admin: 'Admin', dentist: 'Doctor', receptionist: 'Receptionist', patient: 'Patient' }[role] || 'Clinic member');

export default function Profile() {
  const { user, clerkUser, updateProfile } = useAuth();
  const clerk = useClerk();
  const [form, setForm] = useState({ name: '', phone: '' });
  const [saving, setSaving] = useState(false);

  useEffect(() => setForm({ name: user?.name || '', phone: user?.phone || '' }), [user?.name, user?.phone]);

  const save = async (event) => {
    event.preventDefault();
    if (!form.name.trim()) { toast.error('Enter your name.'); return; }
    setSaving(true);
    try {
      await updateProfile({ name: form.name.trim(), phone: form.phone.trim() });
      toast.success('Profile details saved.');
    } catch (error) {
      toast.error(getApiErrorMessage(error, 'Profile details could not be saved.'));
    } finally { setSaving(false); }
  };

  const openClerkProfile = () => {
    if (typeof clerk.openUserProfile === 'function') clerk.openUserProfile();
    else toast.error('Account settings are unavailable right now.');
  };
  const avatar = clerkUser?.imageUrl || user?.avatar;

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><p className="eyebrow">Account settings</p><h1 className="page-heading mt-2">Profile</h1><p className="page-subtitle">Update your contact details and manage your sign-in settings.</p></div></div>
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

        <section className="panel flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="flex items-start gap-3"><span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><KeyRound size={19} /></span><div><h2 className="text-base font-semibold text-dental-deep">Password and profile photo</h2><p className="mt-1 max-w-lg text-sm leading-6 text-dental-slate">Manage your password and account photo in Clerk’s secure account settings.</p></div></div>
          <button type="button" className="btn-secondary shrink-0" onClick={openClerkProfile}><Check size={16} />Open account settings</button>
        </section>
      </div>
    </div>
  </div>;
}
