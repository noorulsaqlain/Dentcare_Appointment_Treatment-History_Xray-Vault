import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { format, isValid } from 'date-fns';
import { toast } from 'react-hot-toast';
import { Activity, CircleUserRound, Search, ShieldCheck, Stethoscope, UsersRound, X } from 'lucide-react';
import { Avatar, Badge, DataTable, Modal, StatsCard } from '../components/common';
import { adminService, getApiErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import ClinicManagement from './ClinicManagement';
import { firstValidationMessage, staffProfileSchema } from '../schemas/formSchemas';

const ROLES = [
  ['administrator', 'Admin'], ['dentist', 'Doctor'], ['receptionist', 'Receptionist'], ['patient', 'Patient'],
];
const normalizeRole = (role) => role === 'admin' ? 'administrator' : String(role || 'patient').toLowerCase();
const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const safeDate = (value) => { const date = value ? new Date(value) : null; return date && isValid(date) ? format(date, 'MMM d, yyyy') : '—'; };

export default function AdminPanel() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('active');
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState({ total: 0, totalPages: 1 });
  const [sort, setSort] = useState({ key: 'createdAt', direction: 'desc' });
  const [confirmUser, setConfirmUser] = useState(null);
  const [pendingUserId, setPendingUserId] = useState('');
  const [editingStaff, setEditingStaff] = useState(null);
  const [staffForm, setStaffForm] = useState({ name: '', phone: '', specialization: '', degree: '', experienceYears: 0, consultationFeePKR: 0, bio: '' });

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [userResponse, statsResponse] = await Promise.all([
        adminService.getUsers({ page, limit: 10, search: search.trim() || undefined, role: roleFilter || undefined, status: statusFilter || undefined, sort_by: sort.key, order: sort.direction }),
        adminService.getUserStats(),
      ]);
      const userPayload = unwrap(userResponse);
      const statsPayload = unwrap(statsResponse);
      setUsers(Array.isArray(userPayload) ? userPayload : []);
      setPagination(userResponse?.pagination || { total: Array.isArray(userPayload) ? userPayload.length : 0, totalPages: 1 });
      setStats(statsPayload && typeof statsPayload === 'object' ? statsPayload : {});
    } catch (err) { setError(getApiErrorMessage(err, 'User directory could not be loaded.')); }
    finally { setLoading(false); }
  }, [page, search, roleFilter, statusFilter, sort]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (page !== 1) setPage(1); }, [search, roleFilter, statusFilter]);

  const setUserActive = async (target, isActive) => {
    const id = target.id || target._id;
    setPendingUserId(id);
    try {
      await adminService.setUserStatus(id, isActive);
      toast.success(isActive ? 'Account reactivated.' : 'Account deactivated.'); setConfirmUser(null); await load();
    } catch (err) { toast.error(getApiErrorMessage(err, 'Account status could not be changed.')); }
    finally { setPendingUserId(''); }
  };

  const saveStaffProfile = async (event) => {
    event.preventDefault();
    if (!editingStaff) return;
    const validation = staffProfileSchema.safeParse(staffForm);
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    const id = editingStaff.id || editingStaff._id; setPendingUserId(id);
    try { await adminService.updateStaffProfile(id, validation.data); toast.success('Staff profile updated.'); setEditingStaff(null); await load(); }
    catch (error) { toast.error(getApiErrorMessage(error, 'Staff profile could not be saved.')); }
    finally { setPendingUserId(''); }
  };
  const resetStaffPassword = async (target) => {
    const id = target.id || target._id; setPendingUserId(id);
    try { const response = await adminService.resetStaffPassword(id); toast.success(response?.message || 'Staff password reset to the configured value.'); }
    catch (error) { toast.error(getApiErrorMessage(error, 'Staff password could not be reset.')); }
    finally { setPendingUserId(''); }
  };

  const columns = useMemo(() => [
    { key: 'name', label: 'Name', render: (value, row) => <div className="flex min-w-44 items-center gap-3"><Avatar name={value || row.email} src={row.avatar} size="md" /><span className="min-w-0"><span className="block truncate font-semibold text-dental-deep">{value || 'Account holder'}</span><span className="mt-0.5 block truncate text-xs text-dental-slate">{row.phone || 'No phone on file'}</span></span></div> },
    { key: 'email', label: 'Email', render: (value) => <span className="whitespace-nowrap">{value || '—'}</span> },
    { key: 'role', label: 'Role', sortable: false, render: (value) => <Badge status={normalizeRole(value)} /> },
    { key: 'createdAt', label: 'Joined', render: (value) => safeDate(value) },
    { key: 'status', label: 'Status', sortable: false, render: (_, row) => <Badge status={row.isActive !== false && !['deactivated', 'suspended'].includes(row.status) ? 'active' : 'inactive'} /> },
    { key: 'actions', label: 'Actions', sortable: false, render: (_, row) => {
      const id = row.id || row._id;
      const isSelf = id === (currentUser?.id || currentUser?._id);
      const active = row.isActive !== false && !['deactivated', 'suspended'].includes(row.status);
      const staff = ['administrator', 'dentist', 'receptionist'].includes(normalizeRole(row.role));
      return <div className="flex min-w-32 flex-wrap items-center gap-1">
        {staff && <><button type="button" className="min-h-10 rounded-xl px-3 text-xs font-semibold text-dental-accent hover:bg-dental-mint" disabled={pendingUserId === id} onClick={() => { setEditingStaff(row); setStaffForm({ name: row.name || '', phone: row.phone || '', specialization: row.specialization || '', degree: row.degree || '', experienceYears: row.experienceYears || 0, consultationFeePKR: row.consultationFeePKR || 0, bio: row.bio || '' }); }}>Edit profile</button><button type="button" className="min-h-10 rounded-xl px-3 text-xs font-semibold text-dental-slate hover:bg-dental-porcelain" disabled={pendingUserId === id} onClick={() => resetStaffPassword(row)}>{pendingUserId === id ? 'Working…' : 'Reset password'}</button></>}
        {!isSelf && <button type="button" className={`min-h-10 rounded-xl px-3 text-xs font-semibold transition ${active ? 'text-rose-700 hover:bg-rose-50' : 'text-dental-accent hover:bg-dental-mint'}`} disabled={pendingUserId === id} onClick={() => active ? setConfirmUser(row) : setUserActive(row, true)}>{pendingUserId === id ? 'Saving…' : active ? 'Deactivate' : 'Reactivate'}</button>}
      </div>;
    } },
  ], [currentUser, pendingUserId]);

  const count = (role) => Number(stats[role] || (role === 'administrator' ? stats.admin : 0) || 0);

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">Users</h1><p className="page-subtitle">Review accounts and manage access. Staff accounts are configured by the clinic.</p></div></div>

    <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatsCard title="Administrators" value={count('administrator')} icon={ShieldCheck} color="primary" />
      <StatsCard title="Doctors" value={count('dentist')} icon={Stethoscope} color="secondary" />
      <StatsCard title="Receptionists" value={count('receptionist')} icon={CircleUserRound} color="warning" />
      <StatsCard title="Patients" value={count('patient')} icon={UsersRound} color="success" />
    </div>

    <section className="panel overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-dental-border p-4 sm:p-5 xl:flex-row xl:items-end xl:justify-between">
        <div><h2 className="section-heading">User directory</h2><p className="mt-1 text-sm text-dental-slate">Search accounts and manage active access.</p></div>
        <div className="grid gap-2 sm:grid-cols-3 xl:w-[min(760px,70%)]">
          <label className="relative"><span className="sr-only">Search users</span><Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input type="search" className="control pl-10" value={search} placeholder="Name, email, phone" onChange={(event) => setSearch(event.target.value)} /></label>
          <label><span className="sr-only">Filter by role</span><select className="control" value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)}><option value="">All roles</option>{ROLES.map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
          <label><span className="sr-only">Filter by account status</span><select className="control" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="active">Active accounts</option><option value="inactive">Inactive accounts</option><option value="">All accounts</option></select></label>
        </div>
      </div>
      <DataTable columns={columns} data={users} loading={loading} error={error} onRetry={load} searchable={false} pageSize={10} currentPage={page} totalPages={pagination.totalPages || 1} total={pagination.total || 0} onPageChange={setPage} onSort={(key, direction) => setSort({ key, direction })} sortKey={sort.key} sortDirection={sort.direction} emptyMessage="No accounts match these filters." />
    </section>

    <ClinicManagement />

    <Modal isOpen={!!editingStaff} onClose={() => !pendingUserId && setEditingStaff(null)} title="Edit staff profile" size="lg"><form onSubmit={saveStaffProfile} className="space-y-4"><div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Name</span><input required minLength={2} maxLength={120} className="control" value={staffForm.name} onChange={(event) => setStaffForm((current) => ({ ...current, name: event.target.value }))} /></label><label><span className="field-label">Phone</span><input maxLength={40} className="control" value={staffForm.phone} onChange={(event) => setStaffForm((current) => ({ ...current, phone: event.target.value }))} /></label>{normalizeRole(editingStaff?.role) === 'dentist' && <><label><span className="field-label">Specialization</span><input maxLength={120} className="control" value={staffForm.specialization} onChange={(event) => setStaffForm((current) => ({ ...current, specialization: event.target.value }))} /></label><label><span className="field-label">Degree</span><input maxLength={80} className="control" value={staffForm.degree} onChange={(event) => setStaffForm((current) => ({ ...current, degree: event.target.value }))} /></label><label><span className="field-label">Experience (years)</span><input type="number" min="0" max="70" className="control" value={staffForm.experienceYears} onChange={(event) => setStaffForm((current) => ({ ...current, experienceYears: Number(event.target.value) }))} /></label><label><span className="field-label">Consultation fee (PKR)</span><input type="number" min="0" className="control" value={staffForm.consultationFeePKR} onChange={(event) => setStaffForm((current) => ({ ...current, consultationFeePKR: Number(event.target.value) }))} /></label><label className="sm:col-span-2"><span className="field-label">Bio</span><textarea maxLength={2000} rows="3" className="control" value={staffForm.bio} onChange={(event) => setStaffForm((current) => ({ ...current, bio: event.target.value }))} /></label></>}</div><p className="text-xs text-dental-slate">Email, role, and sign-in credentials remain managed by clinic configuration.</p><div className="flex justify-end gap-3 border-t border-dental-border pt-4"><button type="button" className="btn-secondary" onClick={() => setEditingStaff(null)}>Cancel</button><button type="submit" className="btn-primary" disabled={!!pendingUserId}>{pendingUserId ? 'Saving…' : 'Save profile'}</button></div></form></Modal>

    <Modal isOpen={!!confirmUser} onClose={() => !pendingUserId && setConfirmUser(null)} title="Deactivate account" size="sm"><div className="space-y-5"><p className="text-sm leading-6 text-dental-slate">Deactivate <strong className="text-dental-deep">{confirmUser?.name || confirmUser?.email}</strong>? They will lose access at their next sign-in. You can reactivate this account later.</p><div className="flex justify-end gap-3 border-t border-dental-border pt-4"><button type="button" className="btn-secondary" disabled={!!pendingUserId} onClick={() => setConfirmUser(null)}>Cancel</button><button type="button" className="btn-danger" disabled={!!pendingUserId} onClick={() => confirmUser && setUserActive(confirmUser, false)}>{pendingUserId ? <Activity size={16} className="animate-pulse" /> : <X size={16} />} {pendingUserId ? 'Updating…' : 'Deactivate account'}</button></div></div></Modal>
  </div>;
}
