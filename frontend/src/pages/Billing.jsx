import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Check, FileText, Printer, ReceiptText, RotateCw, Search, WalletCards } from 'lucide-react';
import { format, isValid, parseISO } from 'date-fns';
import { toast } from 'react-hot-toast';
import { Badge, DataTable, EmptyState, LoadingSpinner, Modal } from '../components/common';
import { getApiErrorMessage, invoiceService, patientService, treatmentService } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { firstValidationMessage, invoiceSchema, paymentSchema } from '../schemas/formSchemas';

const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const asList = (response) => { const value = unwrap(response); return Array.isArray(value) ? value : []; };
const loadAllPages = async (fetchPage, filters = {}) => {
  const first = await fetchPage({ ...filters, page: 1, limit: 100 });
  const rows = [...asList(first)];
  const totalPages = Number(first?.pagination?.totalPages || 1);
  for (let page = 2; page <= totalPages; page += 4) {
    const batch = await Promise.all(Array.from({ length: Math.min(4, totalPages - page + 1) }, (_, index) =>
      fetchPage({ ...filters, page: page + index, limit: 100 })
    ));
    batch.forEach((response) => rows.push(...asList(response)));
  }
  return rows;
};
const patientName = (patient) => patient?.fullName || `${patient?.firstName || ''} ${patient?.lastName || ''}`.trim() || patient?.name || 'Patient';
const money = (value) => `$${Number(value || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const dateLabel = (value) => { const date = value ? (typeof value === 'string' ? parseISO(value) : new Date(value)) : null; return date && isValid(date) ? format(date, 'MMM d, yyyy') : '—'; };

export default function Billing({ patientPortal = false }) {
  const { user } = useAuth();
  const isPatient = patientPortal || user?.role === 'patient';
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [createLoading, setCreateLoading] = useState(false);
  const [isPaymentOpen, setIsPaymentOpen] = useState(false);
  const [paymentLoading, setPaymentLoading] = useState(false);
  const [detailInvoice, setDetailInvoice] = useState(null);
  const [paymentInvoice, setPaymentInvoice] = useState(null);
  const [patients, setPatients] = useState([]);
  const [completedTreatments, setCompletedTreatments] = useState([]);
  const [billedTreatmentIds, setBilledTreatmentIds] = useState(new Set());
  const [invoiceLoading, setInvoiceLoading] = useState(false);
  const [treatmentLoading, setTreatmentLoading] = useState(false);
  const [treatmentError, setTreatmentError] = useState('');
  const [treatmentRefresh, setTreatmentRefresh] = useState(0);
  const [form, setForm] = useState({ patientId: '', treatmentIds: [], taxRate: '0', discount: '0', dueDate: format(new Date(Date.now() + 14 * 86400000), 'yyyy-MM-dd'), notes: '' });
  const [payment, setPayment] = useState({ amount: '', method: 'card', notes: '' });

  const loadInvoices = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const response = await invoiceService.getAll({ page: 1, limit: 100, ...(statusFilter ? { status: statusFilter } : {}) });
      setInvoices(asList(response));
    } catch (err) { setError(getApiErrorMessage(err, 'Invoices could not be loaded.')); }
    finally { setLoading(false); }
  }, [statusFilter]);
  useEffect(() => { loadInvoices(); }, [loadInvoices]);

  const openCreate = async () => {
    setInvoiceLoading(true); setError('');
    try {
      const patientRows = await loadAllPages(patientService.getAll);
      setPatients(patientRows);
      setCompletedTreatments([]);
      setBilledTreatmentIds(new Set());
      setForm((current) => ({ ...current, patientId: '', treatmentIds: [] }));
      setIsCreateOpen(true);
    } catch (err) { toast.error(getApiErrorMessage(err, 'Invoice details could not be loaded.')); }
    finally { setInvoiceLoading(false); }
  };

  useEffect(() => {
    if (!isCreateOpen || !form.patientId) {
      setTreatmentLoading(false);
      setTreatmentError('');
      return undefined;
    }
    let active = true;
    setTreatmentLoading(true);
    setTreatmentError('');
    setCompletedTreatments([]);
    setBilledTreatmentIds(new Set());
    Promise.all([
      loadAllPages(treatmentService.getAll, { patient: form.patientId, status: 'completed' }),
      loadAllPages(invoiceService.getAll, { patient: form.patientId }),
    ]).then(([treatments, invoices]) => {
      if (!active) return;
      setCompletedTreatments(treatments);
      setBilledTreatmentIds(new Set(invoices.flatMap((invoice) => (invoice.items || []).map((item) => item.treatmentId).filter(Boolean)).map(String)));
    }).catch((err) => {
      if (active) setTreatmentError(getApiErrorMessage(err, 'Completed treatments could not be loaded.'));
    }).finally(() => { if (active) setTreatmentLoading(false); });
    return () => { active = false; };
  }, [isCreateOpen, form.patientId, treatmentRefresh]);

  const selectedPatientTreatments = useMemo(() => completedTreatments.filter((item) => String(item.patient?._id || item.patientId || item.patient) === String(form.patientId) && !billedTreatmentIds.has(String(item._id || item.id))), [completedTreatments, form.patientId, billedTreatmentIds]);
  const selectedTreatments = selectedPatientTreatments.filter((item) => form.treatmentIds.includes(String(item._id || item.id)));
  const subtotal = selectedTreatments.reduce((sum, item) => sum + Number(item.costDetails?.finalAmount ?? item.cost ?? 0), 0);
  const tax = Math.round(subtotal * Number(form.taxRate || 0)) / 100;
  const discount = Number(form.discount || 0);
  const total = Math.max(0, Math.round((subtotal + tax - discount) * 100) / 100);

  const createInvoice = async (event) => {
    event.preventDefault();
    if (!form.patientId || !selectedTreatments.length) { toast.error('Choose a patient and at least one completed treatment.'); return; }
    const items = selectedTreatments.map((item) => {
        const amount = Number(item.costDetails?.finalAmount ?? item.cost ?? 0);
        return { treatmentId: String(item._id || item.id), description: item.procedure || item.treatmentType || 'Dental treatment', unitPrice: amount, quantity: 1, total: amount };
      });
    const validation = invoiceSchema.safeParse({ patientId: form.patientId, items, subtotal, tax, discount, total, dueDate: form.dueDate, notes: form.notes });
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setCreateLoading(true);
    try {
      await invoiceService.create(validation.data);
      toast.success('Invoice created.'); setIsCreateOpen(false); await loadInvoices();
    } catch (err) { toast.error(getApiErrorMessage(err, 'Invoice could not be created.')); }
    finally { setCreateLoading(false); }
  };

  const openInvoice = async (invoice) => {
    setDetailInvoice(null);
    try { const result = await invoiceService.getById(invoice._id || invoice.id); setDetailInvoice(unwrap(result)); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Invoice details could not be loaded.')); }
  };

  const startPayment = (invoice) => { setPaymentInvoice(invoice); setPayment({ amount: String(invoice.balance || 0), method: 'card', notes: '' }); setIsPaymentOpen(true); };
  const recordPayment = async (event) => {
    event.preventDefault();
    const amount = Number(payment.amount);
    if (!paymentInvoice || amount > Number(paymentInvoice.balance || 0)) { toast.error('Enter an amount up to the outstanding balance.'); return; }
    const validation = paymentSchema.safeParse({ ...payment, amount });
    if (!validation.success) { toast.error(firstValidationMessage(validation)); return; }
    setPaymentLoading(true);
    try { await invoiceService.recordPayment(paymentInvoice._id || paymentInvoice.id, validation.data); toast.success('Payment recorded.'); setIsPaymentOpen(false); setPaymentInvoice(null); await loadInvoices(); }
    catch (err) { toast.error(getApiErrorMessage(err, 'Payment could not be recorded.')); }
    finally { setPaymentLoading(false); }
  };

  const printReceipt = () => {
    document.body.classList.add('print-receipt');
    window.print();
    window.setTimeout(() => document.body.classList.remove('print-receipt'), 500);
  };

  const visibleInvoices = invoices.filter((invoice) => {
    const haystack = `${invoice.invoiceNumber || ''} ${patientName(invoice.patient)} ${invoice.status || ''}`.toLowerCase();
    return haystack.includes(search.trim().toLowerCase());
  });
  const columns = [
    { key: 'invoiceNumber', label: 'Invoice', render: (value, row) => <button type="button" onClick={() => openInvoice(row)} className="font-semibold text-dental-accent hover:underline">{value || 'Invoice'}</button> },
    ...(!isPatient ? [{ key: 'patient', label: 'Patient', sortable: false, render: (_, row) => <span className="font-medium">{patientName(row.patient)}</span> }] : []),
    { key: 'createdAt', label: 'Issued', render: (value) => dateLabel(value) },
    { key: 'dueDate', label: 'Due date', render: (value) => dateLabel(value) },
    { key: 'total', label: 'Total', render: (value) => <span className="font-semibold">{money(value)}</span> },
    { key: 'balance', label: 'Balance', render: (value) => <span className={Number(value) > 0 ? 'font-semibold text-amber-700' : 'font-semibold text-emerald-700'}>{money(value)}</span> },
    { key: 'status', label: 'Status', render: (value) => <Badge status={value} /> },
    { key: 'actions', label: 'Actions', sortable: false, render: (_, row) => <div className="flex items-center gap-1"><button type="button" className="icon-button h-10 w-10" aria-label={`View ${row.invoiceNumber || 'invoice'}`} onClick={() => openInvoice(row)}><FileText size={17} /></button>{!isPatient && Number(row.balance) > 0 && <button type="button" className="btn-secondary min-h-10 px-3 text-xs" onClick={() => startPayment(row)}>Record payment</button>}</div> },
  ];

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">{isPatient ? 'My invoices' : 'Billing & invoices'}</h1><p className="page-subtitle">{isPatient ? 'Review balances, payment history, and printable receipts.' : 'Create invoices from completed care and keep payment balances up to date.'}</p></div>{!isPatient && <button className="btn-primary" type="button" onClick={openCreate} disabled={invoiceLoading}>{invoiceLoading ? <LoadingSpinner size="sm" /> : <ReceiptText size={17} />}Create invoice</button>}</div>

    <section className="panel mb-5 p-4 sm:p-5"><div className="grid gap-3 sm:grid-cols-[1fr_220px]"><label className="relative block"><Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><span className="sr-only">Search invoices</span><input className="control pl-10" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search invoice or patient" /></label><label><span className="sr-only">Filter by status</span><select className="control" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}><option value="">All statuses</option><option value="pending">Pending</option><option value="partial">Partial</option><option value="paid">Paid</option><option value="overdue">Overdue</option></select></label></div></section>

    {error && !loading ? <div className="panel flex flex-col items-center p-10 text-center"><p className="text-sm text-rose-700">{error}</p><button className="btn-secondary mt-4" onClick={loadInvoices}><RotateCw size={16} />Retry</button></div> : loading ? <div className="panel space-y-4 p-5">{Array.from({ length: 5 }, (_, index) => <div key={index} className="skeleton h-12 w-full" />)}</div> : visibleInvoices.length ? <DataTable columns={columns} data={visibleInvoices} searchable={false} emptyMessage="No invoices match these filters." /> : <EmptyState icon={WalletCards} title="No invoices found" description={isPatient ? 'When your clinic adds an invoice, it will appear here.' : 'Create an invoice from a patient’s completed treatments.'} actionButton={!isPatient ? <button type="button" className="btn-primary" onClick={openCreate}><ReceiptText size={16} />Create invoice</button> : null} />}

    <Modal isOpen={isCreateOpen} onClose={() => !createLoading && setIsCreateOpen(false)} title="Create invoice" size="lg">
      <form onSubmit={createInvoice} className="space-y-5">
        <div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Patient *</span><select required className="control" value={form.patientId} onChange={(e) => setForm((current) => ({ ...current, patientId: e.target.value, treatmentIds: [] }))}><option value="">Select a patient</option>{patients.map((patient) => <option key={patient._id || patient.id} value={patient._id || patient.id}>{patientName(patient)}{patient.patientNumber ? ` · ${patient.patientNumber}` : ''}</option>)}</select></label><label><span className="field-label">Due date *</span><input required type="date" min={format(new Date(), 'yyyy-MM-dd')} className="control" value={form.dueDate} onChange={(e) => setForm((current) => ({ ...current, dueDate: e.target.value }))} /></label></div>
        {treatmentLoading && <p role="status" className="text-sm text-dental-slate">Loading completed treatments…</p>}
        {treatmentError && <p role="alert" className="text-sm text-rose-700">{treatmentError} <button type="button" className="underline" onClick={() => setTreatmentRefresh((value) => value + 1)}>Retry</button></p>}
        <div hidden={treatmentLoading || Boolean(treatmentError)}>
        <fieldset><legend className="field-label">Completed treatments *</legend><div className="max-h-52 space-y-2 overflow-y-auto rounded-xl border border-dental-border p-3">{form.patientId ? selectedPatientTreatments.length ? selectedPatientTreatments.map((treatment) => { const id = String(treatment._id || treatment.id); const cost = Number(treatment.costDetails?.finalAmount ?? treatment.cost ?? 0); return <label key={id} className="flex min-h-12 cursor-pointer items-center gap-3 rounded-lg px-2 hover:bg-dental-porcelain"><input type="checkbox" checked={form.treatmentIds.includes(id)} onChange={(e) => setForm((current) => ({ ...current, treatmentIds: e.target.checked ? [...current.treatmentIds, id] : current.treatmentIds.filter((item) => item !== id) }))} className="h-4 w-4 accent-dental-accent" /><span className="min-w-0 flex-1"><span className="block truncate text-sm font-medium">{treatment.procedure || treatment.treatmentType || 'Dental treatment'}</span><span className="block text-xs text-dental-slate">{treatment.teethNumbers?.length ? `Tooth ${treatment.teethNumbers.join(', ')}` : 'Completed treatment'}</span></span><span className="text-sm font-semibold">{money(cost)}</span></label>; }) : <p className="px-2 py-5 text-sm text-dental-slate">No unbilled completed treatments are available for this patient.</p> : <p className="px-2 py-5 text-sm text-dental-slate">Select a patient to load completed treatments.</p>}</div></fieldset>
        </div>
        <div className="grid gap-4 sm:grid-cols-3"><label><span className="field-label">Tax rate (%)</span><input type="number" min="0" max="100" step="0.01" className="control" value={form.taxRate} onChange={(e) => setForm((current) => ({ ...current, taxRate: e.target.value }))} /></label><label><span className="field-label">Discount ($)</span><input type="number" min="0" step="0.01" className="control" value={form.discount} onChange={(e) => setForm((current) => ({ ...current, discount: e.target.value }))} /></label><label><span className="field-label">Tax amount</span><div className="control flex items-center bg-slate-50">{money(tax)}</div></label></div>
        <label><span className="field-label">Notes</span><textarea rows="2" className="control min-h-20" value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} /></label>
        <div className="rounded-2xl bg-dental-porcelain p-4"><div className="flex justify-between text-sm text-dental-slate"><span>Subtotal</span><span>{money(subtotal)}</span></div><div className="mt-2 flex justify-between text-sm text-dental-slate"><span>Tax</span><span>{money(tax)}</span></div><div className="mt-2 flex justify-between text-sm text-dental-slate"><span>Discount</span><span>−{money(discount)}</span></div><div className="mt-3 flex justify-between border-t border-dental-border pt-3 text-base font-bold text-dental-deep"><span>Total due</span><span>{money(total)}</span></div></div>
        <div className="flex flex-col-reverse gap-3 border-t border-dental-border pt-4 sm:flex-row sm:justify-end"><button type="button" className="btn-secondary" onClick={() => setIsCreateOpen(false)} disabled={createLoading}>Cancel</button><button type="submit" className="btn-primary" disabled={createLoading || !selectedTreatments.length}>{createLoading ? <LoadingSpinner size="sm" /> : <Check size={16} />}Save invoice</button></div>
      </form>
    </Modal>

    <Modal isOpen={isPaymentOpen} onClose={() => !paymentLoading && setIsPaymentOpen(false)} title={`Record payment${paymentInvoice?.invoiceNumber ? ` · ${paymentInvoice.invoiceNumber}` : ''}`} size="sm">
      <form onSubmit={recordPayment} className="space-y-4"><div className="rounded-xl bg-dental-porcelain p-4 text-sm"><div className="flex justify-between text-dental-slate"><span>Outstanding balance</span><span className="font-semibold text-dental-deep">{money(paymentInvoice?.balance)}</span></div></div><label><span className="field-label">Payment amount *</span><input required type="number" min="0.01" max={paymentInvoice?.balance || undefined} step="0.01" className="control" value={payment.amount} onChange={(e) => setPayment((current) => ({ ...current, amount: e.target.value }))} /></label><label><span className="field-label">Payment method *</span><select className="control" value={payment.method} onChange={(e) => setPayment((current) => ({ ...current, method: e.target.value }))}><option value="card">Card</option><option value="cash">Cash</option><option value="insurance">Insurance</option><option value="bank_transfer">Bank transfer</option><option value="other">Other</option></select></label><label><span className="field-label">Notes</span><input className="control" value={payment.notes} onChange={(e) => setPayment((current) => ({ ...current, notes: e.target.value }))} /></label><div className="flex justify-end gap-3 border-t border-dental-border pt-4"><button type="button" className="btn-secondary" onClick={() => setIsPaymentOpen(false)} disabled={paymentLoading}>Cancel</button><button type="submit" className="btn-primary" disabled={paymentLoading}>{paymentLoading ? <LoadingSpinner size="sm" /> : <Check size={16} />}Record payment</button></div></form>
    </Modal>

    <Modal isOpen={!!detailInvoice} onClose={() => setDetailInvoice(null)} title="Invoice receipt" size="md">
      {detailInvoice && <div id="invoice-receipt" className="space-y-5"><div className="flex flex-col justify-between gap-4 border-b border-dental-border pb-4 sm:flex-row sm:items-start"><div><p className="eyebrow">DentCare</p><h3 className="mt-1 text-xl font-bold text-dental-deep">{detailInvoice.invoiceNumber || 'Invoice'}</h3><p className="mt-1 text-sm text-dental-slate">Issued {dateLabel(detailInvoice.createdAt)}</p></div><Badge status={detailInvoice.status} /></div><div className="grid gap-3 text-sm sm:grid-cols-2"><div><p className="text-xs font-medium uppercase tracking-wide text-dental-slate">Bill to</p><p className="mt-1 font-semibold text-dental-ink">{patientName(detailInvoice.patient)}</p><p className="text-dental-slate">{detailInvoice.patient?.email || ''}</p></div><div><p className="text-xs font-medium uppercase tracking-wide text-dental-slate">Payment due</p><p className="mt-1 font-medium text-dental-ink">{dateLabel(detailInvoice.dueDate)}</p><p className="text-dental-slate">Balance {money(detailInvoice.balance)}</p></div></div><div className="table-wrap"><table className="data-table"><thead><tr><th>Description</th><th>Qty</th><th>Total</th></tr></thead><tbody>{(detailInvoice.items || []).map((item, index) => <tr key={item.treatmentId || index}><td>{item.description}</td><td>{item.quantity}</td><td>{money(item.total)}</td></tr>)}</tbody></table></div><div className="ml-auto max-w-xs space-y-2 text-sm"><div className="flex justify-between text-dental-slate"><span>Subtotal</span><span>{money(detailInvoice.subtotal)}</span></div><div className="flex justify-between text-dental-slate"><span>Tax</span><span>{money(detailInvoice.tax)}</span></div><div className="flex justify-between text-dental-slate"><span>Discount</span><span>−{money(detailInvoice.discount)}</span></div><div className="flex justify-between border-t border-dental-border pt-3 text-base font-bold text-dental-deep"><span>Total</span><span>{money(detailInvoice.total)}</span></div><div className="flex justify-between text-dental-slate"><span>Paid</span><span>{money(detailInvoice.amountPaid)}</span></div><div className="flex justify-between font-semibold text-dental-ink"><span>Balance</span><span>{money(detailInvoice.balance)}</span></div></div>{detailInvoice.notes && <p className="rounded-xl bg-dental-porcelain p-3 text-sm text-dental-slate">{detailInvoice.notes}</p>}{(detailInvoice.payments || []).length > 0 && <div><h4 className="mb-2 text-sm font-semibold text-dental-deep">Payment history</h4><div className="space-y-2">{detailInvoice.payments.map((item, index) => <div key={`${item.date}-${index}`} className="flex justify-between rounded-lg bg-dental-porcelain px-3 py-2 text-sm"><span>{item.method?.replace('_', ' ')} · {item.date}</span><span className="font-semibold">{money(item.amount)}</span></div>)}</div></div>}<div className="flex justify-end border-t border-dental-border pt-4"><button type="button" className="btn-secondary" onClick={printReceipt}><Printer size={16} />Print receipt</button></div></div>}
    </Modal>
  </div>;
}
