import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { format, isValid } from 'date-fns';
import { toast } from 'react-hot-toast';
import { Activity, Check, ChevronDown, CircleUserRound, Mail, Search, ShieldCheck, Stethoscope, UserRoundPlus, UsersRound, X } from 'lucide-react';
import { Avatar, Badge, DataTable, Modal, StatsCard } from '../components/common';
import { adminService, getApiErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';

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
  const [editUser, setEditUser] = useState(null);
  const [editRole, setEditRole] = useState('patient');
  const [saving, setSaving] = useState(false);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [invite, setInvite] = useState({ name: '', email: '', role: 'dentist' });
  const [confirmUser, setConfirmUser] = useState(null);
  const [pendingUserId, setPendingUserId] = useState('');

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

  const saveRole = async (event) => {
    event.preventDefault();
    if (!editUser) return;
    setSaving(true);
    try {
      await adminService.updateUserRole(editUser.id || editUser._id, editRole);
      toast.success('User role updated.'); setEditUser(null); await load();
    } catch (err) { toast.error(getApiErrorMessage(err, 'The role could not be updated.')); }
    finally { setSaving(false); }
  };

  const sendInvite = async (event) => {
    event.preventDefault();
    if (!invite.name.trim() || !invite.email.trim()) return;
    setSaving(true);
    try {
      await adminService.inviteUser({ ...invite, name: invite.name.trim(), email: invite.email.trim() });
      toast.success(`Invitation sent to ${invite.email.trim()}.`); setInviteOpen(false); setInvite({ name: '', email: '', role: 'dentist' }); setPage(1); await load();
    } catch (err) { toast.error(getApiErrorMessage(err, 'The staff invitation could not be sent.')); }
    finally { setSaving(false); }
  };

  const setUserActive = async (target, isActive) => {
    const id = target.id || target._id;
    setPendingUserId(id);
    try {
      await adminService.setUserStatus(id, isActive);
      toast.success(isActive ? 'Account reactivated.' : 'Account deactivated.'); setConfirmUser(null); await load();
    } catch (err) { toast.error(getApiErrorMessage(err, 'Account status could not be changed.')); }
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
      return <div className="flex min-w-32 items-center gap-1">
        <button type="button" className="icon-button h-10 w-10" disabled={isSelf} aria-label={`Change ${row.name || row.email} role`} title={isSelf ? 'You cannot change your own role' : 'Change role'} onClick={() => { setEditUser(row); setEditRole(normalizeRole(row.role)); }}><ChevronDown size={17} /></button>
        {!isSelf && <button type="button" className={`min-h-10 rounded-xl px-3 text-xs font-semibold transition ${active ? 'text-rose-700 hover:bg-rose-50' : 'text-dental-accent hover:bg-dental-mint'}`} disabled={pendingUserId === id} onClick={() => active ? setConfirmUser(row) : setUserActive(row, true)}>{pendingUserId === id ? 'Saving…' : active ? 'Deactivate' : 'Reactivate'}</button>}
      </div>;
    } },
  ], [currentUser, pendingUserId]);

  const count = (role) => Number(stats[role] || (role === 'administrator' ? stats.admin : 0) || 0);

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><p className="eyebrow">Clinic administration</p><h1 className="page-heading mt-2">Users</h1><p className="page-subtitle">Manage clinic access and invite staff members.</p></div><button type="button" className="btn-primary" onClick={() => setInviteOpen(true)}><UserRoundPlus size={17} />Invite staff</button></div>

    <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatsCard title="Administrators" value={count('administrator')} icon={ShieldCheck} color="primary" />
      <StatsCard title="Doctors" value={count('dentist')} icon={Stethoscope} color="secondary" />
      <StatsCard title="Receptionists" value={count('receptionist')} icon={CircleUserRound} color="warning" />
      <StatsCard title="Patients" value={count('patient')} icon={UsersRound} color="success" />
    </div>

    <section className="panel overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-dental-border p-4 sm:p-5 xl:flex-row xl:items-end xl:justify-between">
        <div><h2 className="section-heading">User directory</h2><p className="mt-1 text-sm text-dental-slate">Search accounts, update roles, and manage access.</p></div>
        <div className="grid gap-2 sm:grid-cols-3 xl:w-[min(760px,70%)]">
          <label className="relative"><span className="sr-only">Search users</span><Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input type="search" className="control pl-10" value={search} placeholder="Name, email, phone" onChange={(event) => setSearch(event.target.value)} /></label>
          <label><span className="sr-only">Filter by role</span><select className="control" value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)}><option value="">All roles</option>{ROLES.map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
          <label><span className="sr-only">Filter by account status</span><select className="control" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="active">Active accounts</option><option value="inactive">Inactive accounts</option><option value="">All accounts</option></select></label>
        </div>
      </div>
      <DataTable columns={columns} data={users} loading={loading} error={error} onRetry={load} searchable={false} pageSize={10} currentPage={page} totalPages={pagination.totalPages || 1} total={pagination.total || 0} onPageChange={setPage} onSort={(key, direction) => setSort({ key, direction })} sortKey={sort.key} sortDirection={sort.direction} emptyMessage="No accounts match these filters." />
    </section>

    <Modal isOpen={!!editUser} onClose={() => !saving && setEditUser(null)} title="Change user role" size="sm"><form onSubmit={saveRole} className="space-y-5"><p className="text-sm leading-6 text-dental-slate">Choose the workspace role for <strong className="text-dental-deep">{editUser?.name || editUser?.email}</strong>. Permissions update on the next request.</p><label><span className="field-label">Role</span><select required className="control" value={editRole} onChange={(event) => setEditRole(event.target.value)}>{ROLES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><div className="flex justify-end gap-3 border-t border-dental-border pt-4"><button type="button" className="btn-secondary" disabled={saving} onClick={() => setEditUser(null)}>Cancel</button><button type="submit" className="btn-primary" disabled={saving}><Check size={16} />{saving ? 'Saving…' : 'Save role'}</button></div></form></Modal>

    <Modal isOpen={inviteOpen} onClose={() => !saving && setInviteOpen(false)} title="Invite a staff member" size="md"><form onSubmit={sendInvite} className="space-y-4"><p className="text-sm leading-6 text-dental-slate">DentCare will send a secure Clerk invitation. The selected role is assigned to the invited account.</p><label><span className="field-label">Full name *</span><input required autoComplete="name" maxLength={120} className="control" value={invite.name} onChange={(event) => setInvite((current) => ({ ...current, name: event.target.value }))} /></label><label><span className="field-label">Work email *</span><span className="relative block"><Mail size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><input required type="email" autoComplete="email" className="control pl-10" value={invite.email} onChange={(event) => setInvite((current) => ({ ...current, email: event.target.value }))} /></span></label><label><span className="field-label">Role *</span><select required className="control" value={invite.role} onChange={(event) => setInvite((current) => ({ ...current, role: event.target.value }))}><option value="dentist">Doctor</option><option value="receptionist">Receptionist</option><option value="administrator">Admin</option></select></label><div className="flex flex-col-reverse gap-3 border-t border-dental-border pt-4 sm:flex-row sm:justify-end"><button type="button" className="btn-secondary" disabled={saving} onClick={() => setInviteOpen(false)}>Cancel</button><button type="submit" className="btn-primary" disabled={saving}><Mail size={16} />{saving ? 'Sending invitation…' : 'Send invitation'}</button></div></form></Modal>

    <Modal isOpen={!!confirmUser} onClose={() => !pendingUserId && setConfirmUser(null)} title="Deactivate account" size="sm"><div className="space-y-5"><p className="text-sm leading-6 text-dental-slate">Deactivate <strong className="text-dental-deep">{confirmUser?.name || confirmUser?.email}</strong>? They will lose access at their next sign-in. You can reactivate this account later.</p><div className="flex justify-end gap-3 border-t border-dental-border pt-4"><button type="button" className="btn-secondary" disabled={!!pendingUserId} onClick={() => setConfirmUser(null)}>Cancel</button><button type="button" className="btn-danger" disabled={!!pendingUserId} onClick={() => confirmUser && setUserActive(confirmUser, false)}>{pendingUserId ? <Activity size={16} className="animate-pulse" /> : <X size={16} />} {pendingUserId ? 'Updating…' : 'Deactivate account'}</button></div></div></Modal>
  </div>;
}
