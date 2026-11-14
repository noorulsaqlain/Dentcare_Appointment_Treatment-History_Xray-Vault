import React, { useCallback, useEffect, useState } from 'react';
import { RotateCw, ScrollText, Search } from 'lucide-react';
import { format, isValid } from 'date-fns';
import { auditService, getApiErrorMessage } from '../services/api';
import { DataTable, EmptyState } from '../components/common';

const unwrapList = (result) => result?.data?.data ?? result?.data ?? [];
const dateTime = (value) => { const date = value ? new Date(value) : null; return date && isValid(date) ? format(date, 'MMM d, yyyy · h:mm a') : '—'; };

export default function AuditLog() {
  const [filters, setFilters] = useState({ action: '', entity: '', user: '', startDate: '', endDate: '' });
  const [applied, setApplied] = useState(filters);
  const [page, setPage] = useState(1);
  const [events, setEvents] = useState([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadEvents = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const params = Object.fromEntries(Object.entries(applied).filter(([, value]) => value));
      const response = await auditService.getAll({ ...params, page, limit: 25 });
      const rows = unwrapList(response);
      const pagination = response?.pagination || response?.data?.pagination || {};
      setEvents(Array.isArray(rows) ? rows : []);
      setTotal(Number(pagination.total ?? rows.length));
      setTotalPages(Number(pagination.totalPages || 1));
    } catch (err) { setError(getApiErrorMessage(err, 'Audit activity could not be loaded.')); }
    finally { setLoading(false); }
  }, [applied, page]);
  useEffect(() => { loadEvents(); }, [loadEvents]);
  const submitFilters = (event) => { event.preventDefault(); setPage(1); setApplied({ ...filters }); };

  const columns = [
    { key: 'timestamp', label: 'Date & time', sortable: false, render: (value) => <span className="whitespace-nowrap">{dateTime(value)}</span> },
    { key: 'action', label: 'Action', sortable: false, render: (value) => <span className="font-semibold text-dental-deep">{String(value || 'Activity').replaceAll('_', ' ')}</span> },
    { key: 'entity', label: 'Record type', sortable: false },
    { key: 'entityId', label: 'Record ID', sortable: false, render: (value) => <span className="font-mono text-xs text-dental-slate">{value || '—'}</span> },
    { key: 'userName', label: 'User', sortable: false, render: (value, row) => <span>{value || 'Unknown'}{row.userRole && <span className="mt-0.5 block text-xs capitalize text-dental-slate">{row.userRole}</span>}</span> },
    { key: 'details', label: 'Details', sortable: false, render: (value) => <span className="block max-w-[280px] truncate text-dental-slate" title={JSON.stringify(value || {})}>{value && Object.keys(value).length ? Object.entries(value).map(([key, item]) => `${key}: ${String(item)}`).join(' · ') : '—'}</span> },
  ];

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><p className="eyebrow">Administrator</p><h1 className="page-heading mt-2">Audit log</h1><p className="page-subtitle">Review system activity recorded by the clinic workspace.</p></div><div className="rounded-xl border border-dental-border bg-white px-4 py-2 text-sm text-dental-slate"><span className="font-semibold text-dental-deep">{total}</span> matching events</div></div>
    <form onSubmit={submitFilters} className="panel mb-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-6 lg:p-5">
      <label className="lg:col-span-2"><span className="field-label">Action</span><input className="control" placeholder="e.g. UPDATE_PATIENT" value={filters.action} onChange={(e) => setFilters((current) => ({ ...current, action: e.target.value }))} /></label>
      <label><span className="field-label">Record type</span><input className="control" placeholder="Patient, Invoice…" value={filters.entity} onChange={(e) => setFilters((current) => ({ ...current, entity: e.target.value }))} /></label>
      <label><span className="field-label">User</span><input className="control" placeholder="Name or ID" value={filters.user} onChange={(e) => setFilters((current) => ({ ...current, user: e.target.value }))} /></label>
      <label><span className="field-label">From</span><input type="date" className="control" value={filters.startDate} onChange={(e) => setFilters((current) => ({ ...current, startDate: e.target.value }))} /></label>
      <label><span className="field-label">To</span><input type="date" className="control" value={filters.endDate} onChange={(e) => setFilters((current) => ({ ...current, endDate: e.target.value }))} /></label>
      <div className="flex items-end gap-2 lg:col-span-6"><button type="submit" className="btn-primary"><Search size={16} />Apply filters</button><button type="button" className="btn-secondary" onClick={() => { const cleared = { action: '', entity: '', user: '', startDate: '', endDate: '' }; setFilters(cleared); setApplied(cleared); setPage(1); }}>Clear</button></div>
    </form>
    {error ? <div className="panel flex flex-col items-center p-10 text-center"><p className="text-sm text-rose-700">{error}</p><button className="btn-secondary mt-4" type="button" onClick={loadEvents}><RotateCw size={16} />Retry</button></div> : events.length || loading ? <DataTable columns={columns} data={events} loading={loading} searchable={false} error={error} onRetry={loadEvents} currentPage={page} totalPages={totalPages} total={total} pageSize={25} onPageChange={setPage} emptyMessage="No activity matches these filters." /> : <EmptyState icon={ScrollText} title="No audit events found" description="Changes recorded in the clinic workspace will appear here." />}
  </div>;
}
