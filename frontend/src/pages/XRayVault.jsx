import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Columns2, Download, FileImage, Grid2X2, ImagePlus, List, Minus, Plus, RotateCcw, Search, Trash2, UploadCloud, X } from 'lucide-react';
import { format, isValid, parseISO } from 'date-fns';
import { toast } from 'react-hot-toast';
import { Badge, DeleteConfirmModal, EmptyState, LoadingSpinner, Modal } from '../components/common';
import { getApiErrorMessage, patientService, xrayService } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { firstValidationMessage, xrayMetadataSchema } from '../schemas/formSchemas';

const TYPES = [
  ['all', 'All'], ['periapical', 'Periapical'], ['bitewing', 'Bitewing'], ['panoramic', 'Panoramic'], ['cephalometric', 'Cephalometric'], ['cbct', 'CBCT'], ['other', 'Other'],
];
const unwrap = (response) => response?.data?.data ?? response?.data ?? response;
const asList = (response) => { const value = unwrap(response); return Array.isArray(value) ? value : []; };
const dateLabel = (value) => { const date = value ? (typeof value === 'string' && value.length === 10 ? parseISO(value) : new Date(value)) : null; return date && isValid(date) ? format(date, 'MMM d, yyyy') : 'Date not recorded'; };
const patientName = (patient) => patient?.fullName || `${patient?.firstName || ''} ${patient?.lastName || ''}`.trim() || patient?.name || 'Patient';
const isDicom = (xray) => /dicom|\.dcm$/i.test(`${xray?.mimeType || ''} ${xray?.originalFilename || ''}`);
const MAX_FILE_SIZE = 10 * 1024 * 1024;

export default function XRayVault({ patientPortal = false }) {
  const { user } = useAuth();
  const isPatient = patientPortal || user?.role === 'patient';
  const [xrays, setXrays] = useState([]);
  const [patients, setPatients] = useState([]);
  const [linkedPatient, setLinkedPatient] = useState(null);
  const [urls, setUrls] = useState({});
  const [previewErrors, setPreviewErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [type, setType] = useState('all');
  const [search, setSearch] = useState('');
  const [query, setQuery] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState({ total: 0, totalPages: 0 });
  const requestSequence = useRef(0);
  const [view, setView] = useState('grid');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [dragging, setDragging] = useState(false);
  const [formError, setFormError] = useState('');
  const [file, setFile] = useState(null);
  const [filePreview, setFilePreview] = useState('');
  const [form, setForm] = useState({ patientId: '', type: 'bitewing', takenDate: format(new Date(), 'yyyy-MM-dd'), teethNumbers: '', notes: '', findings: '' });
  const [lightboxIndex, setLightboxIndex] = useState(-1);
  const [compareMode, setCompareMode] = useState(false);
  const [compareId, setCompareId] = useState('');
  const [zoom, setZoom] = useState(1);
  const [contrast, setContrast] = useState(100);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const dragRef = useRef(null);
  const fileInputRef = useRef(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    const sequence = ++requestSequence.current;
    setLoading(true); setError('');
    try {
      if (isPatient) {
        const patientRows = asList(await patientService.getAll({ page: 1, limit: 1 }));
        if (sequence !== requestSequence.current) return;
        const ownPatient = patientRows[0] || null; setLinkedPatient(ownPatient);
        if (!ownPatient) { setXrays([]); setPagination({ total: 0, totalPages: 0 }); return; }
      }
      const response = await xrayService.getAll({ page, limit: 20, type: type === 'all' ? undefined : type, search: query || undefined, startDate: startDate || undefined, endDate: endDate || undefined });
      if (sequence !== requestSequence.current) return;
      setXrays(asList(response));
      setPagination(response.pagination || { total: 0, totalPages: 0 });
    } catch (err) { if (sequence === requestSequence.current) setError(getApiErrorMessage(err, 'X-Ray records could not be loaded.')); }
    finally { if (sequence === requestSequence.current) setLoading(false); }
  }, [isPatient, page, type, query, startDate, endDate]);
  useEffect(() => { load(); return () => { requestSequence.current += 1; }; }, [load]);
  useEffect(() => {
    const timer = window.setTimeout(() => { setQuery(search.trim()); setPage(1); }, 350);
    return () => window.clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    if (isPatient) return undefined;
    let active = true;
    patientService.getAll({ page: 1, limit: 100 }).then((response) => { if (active) setPatients(asList(response).filter((p) => user?.role !== 'dentist' || p.canAccessClinical)); }).catch(() => { if (active) toast.error('Patient options could not be loaded.'); });
    return () => { active = false; };
  }, [isPatient, user?.role]);

  useEffect(() => {
    if (!file || isDicom({ mimeType: file.type, originalFilename: file.name })) { setFilePreview(''); return undefined; }
    const preview = URL.createObjectURL(file); setFilePreview(preview);
    return () => URL.revokeObjectURL(preview);
  }, [file]);

  useEffect(() => {
    let active = true;
    const createdUrls = [];
    const previews = xrays.filter((xray) => !isDicom(xray));
    let nextIndex = 0;
    setUrls({});
    setPreviewErrors({});
    const loadPreview = async () => {
      while (active && nextIndex < previews.length) {
        const xray = previews[nextIndex++];
        const id = xray._id || xray.id;
        try {
          const blob = await xrayService.getFile(id);
          const url = URL.createObjectURL(blob);
          if (!active) { URL.revokeObjectURL(url); return; }
          createdUrls.push(url);
          setUrls((current) => ({ ...current, [id]: url }));
        } catch {
          if (active) setPreviewErrors((current) => ({ ...current, [id]: true }));
        }
      }
    };
    Promise.all(Array.from({ length: Math.min(4, previews.length) }, loadPreview));
    return () => { active = false; createdUrls.forEach((url) => URL.revokeObjectURL(url)); };
  }, [xrays]);

  const filteredXrays = useMemo(() => xrays, [xrays]);
  const selectedXray = lightboxIndex >= 0 ? filteredXrays[lightboxIndex] : null;

  const handleFile = (nextFile) => {
    setFormError('');
    if (!nextFile) { setFile(null); return; }
    const extension = nextFile.name.split('.').pop()?.toLowerCase();
    const allowedMimeByExtension = { jpg: ['image/jpeg'], jpeg: ['image/jpeg'], png: ['image/png'], webp: ['image/webp'], dcm: ['image/dicom', 'application/dicom', 'application/octet-stream'] };
    if (!allowedMimeByExtension[extension] || !allowedMimeByExtension[extension].includes(nextFile.type)) { setFile(null); setFormError('Choose a JPG, PNG, WEBP, or DICOM file with a matching file type.'); return; }
    if (nextFile.size > MAX_FILE_SIZE) { setFile(null); setFormError('The file is larger than the 10 MB limit.'); return; }
    setFile(nextFile);
  };
  const onDrop = (event) => { event.preventDefault(); setDragging(false); handleFile(event.dataTransfer.files?.[0]); };
  const resetUpload = () => { setFile(null); setFormError(''); setProgress(0); setForm({ patientId: '', type: 'bitewing', takenDate: format(new Date(), 'yyyy-MM-dd'), teethNumbers: '', notes: '', findings: '' }); };
  const upload = async (event) => {
    event.preventDefault(); setFormError('');
    if (!file) { setFormError('Choose an X-Ray file to upload.'); return; }
    const validation = xrayMetadataSchema.safeParse({ ...form, takenDate: form.takenDate || '', teethNumbers: form.teethNumbers.trim() || undefined, notes: form.notes.trim(), findings: form.findings.trim() });
    if (!validation.success) { const message = firstValidationMessage(validation); setFormError(message); toast.error(message); return; }
    const body = new FormData(); body.append('file', file); body.append('patientId', validation.data.patientId); body.append('type', validation.data.type); body.append('takenDate', validation.data.takenDate || ''); body.append('teethNumbers', validation.data.teethNumbers || ''); body.append('notes', validation.data.notes); body.append('findings', validation.data.findings);
    setUploading(true); setProgress(0);
    try { await xrayService.upload(body, setProgress); toast.success('X-Ray uploaded to the vault.'); setUploadOpen(false); resetUpload(); await load(); }
    catch (err) { const message = getApiErrorMessage(err, 'The X-Ray could not be uploaded.'); setFormError(message); toast.error(message); }
    finally { setUploading(false); }
  };

  const openViewer = (xray) => { setLightboxIndex(filteredXrays.findIndex((item) => (item._id || item.id) === (xray._id || xray.id))); setCompareMode(false); setCompareId(''); setZoom(1); setContrast(100); setOffset({ x: 0, y: 0 }); };
  const closeViewer = () => { setLightboxIndex(-1); setCompareMode(false); setOffset({ x: 0, y: 0 }); };
  const stepViewer = (direction) => { setLightboxIndex((current) => (current + direction + filteredXrays.length) % filteredXrays.length); setZoom(1); setOffset({ x: 0, y: 0 }); };
  const resetImage = () => { setZoom(1); setContrast(100); setOffset({ x: 0, y: 0 }); };
  const deleteXray = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try { await xrayService.delete(deleteTarget._id || deleteTarget.id); toast.success('X-Ray deleted.'); setDeleteTarget(null); closeViewer(); await load(); }
    catch (err) { toast.error(getApiErrorMessage(err, 'The X-Ray could not be deleted.')); }
    finally { setDeleting(false); }
  };

  const renderImage = (xray, transform = true) => {
    if (!xray) return <div className="flex flex-col items-center justify-center px-4 text-center text-white/70"><FileImage size={30} /><p className="mt-2 text-sm">Choose an image to compare.</p></div>;
    const id = xray._id || xray.id;
    if (isDicom(xray)) return <div className="flex flex-col items-center justify-center px-4 text-center text-white/75"><FileImage size={32} /><p className="mt-3 text-sm font-medium">DICOM preview unavailable</p><p className="mt-1 max-w-xs text-xs">This scan can be downloaded for review in compatible imaging software.</p></div>;
    if (!urls[id] || previewErrors[id]) return <div className="flex flex-col items-center justify-center px-4 text-center text-white/75"><FileImage size={32} /><p className="mt-3 text-sm font-medium">Image preview unavailable</p><p className="mt-1 text-xs">The secure image could not be loaded.</p></div>;
    return <img src={urls[id]} alt={`${xray.type || 'Dental'} X-Ray`} onError={() => setPreviewErrors((current) => ({ ...current, [id]: true }))} onPointerDown={(event) => { if (!transform) return; dragRef.current = { x: event.clientX, y: event.clientY, offset }; event.currentTarget.setPointerCapture(event.pointerId); }} onPointerMove={(event) => { if (!transform || !dragRef.current) return; const start = dragRef.current; setOffset({ x: start.offset.x + event.clientX - start.x, y: start.offset.y + event.clientY - start.y }); }} onPointerUp={() => { dragRef.current = null; }} onPointerCancel={() => { dragRef.current = null; }} className={`${transform ? 'max-h-[62vh] max-w-full touch-none select-none object-contain' : 'h-full w-full object-contain'} ${transform ? (zoom > 1 ? 'cursor-grab active:cursor-grabbing' : 'cursor-default') : ''}`} style={transform ? { transform: `translate(${offset.x}px, ${offset.y}px) scale(${zoom})`, filter: `contrast(${contrast}%)` } : undefined} />;
  };

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">{isPatient ? 'My X-Rays' : 'X-Ray Vault'}</h1><p className="page-subtitle">{isPatient ? 'Review imaging linked to your patient record.' : 'Securely store and review images alongside patient care.'}</p></div>{!isPatient && <button type="button" className="btn-primary" onClick={() => { resetUpload(); setUploadOpen(true); }}><ImagePlus size={17} />Upload X-Ray</button>}</div>
    <div className="panel mb-5 space-y-4 p-4 sm:p-5"><div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between"><label className="relative block w-full md:max-w-sm"><Search size={17} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><span className="sr-only">Search X-Rays by patient, tooth, type, or notes</span><input className="control pl-10" value={search} onChange={(e) => setSearch(e.target.value)} placeholder={isPatient ? 'Search by tooth or scan type' : 'Search by patient, tooth, or notes'} /></label><div className="inline-flex self-start rounded-xl border border-dental-border bg-dental-porcelain p-1" role="group" aria-label="X-Ray display"><button type="button" onClick={() => setView('grid')} aria-pressed={view === 'grid'} className={`flex min-h-9 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold ${view === 'grid' ? 'bg-white text-dental-deep shadow-sm' : 'text-dental-slate'}`}><Grid2X2 size={15} />Grid</button><button type="button" onClick={() => setView('list')} aria-pressed={view === 'list'} className={`flex min-h-9 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold ${view === 'list' ? 'bg-white text-dental-deep shadow-sm' : 'text-dental-slate'}`}><List size={15} />List</button></div></div><div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Filter by X-Ray type">{TYPES.map(([value, label]) => <button type="button" key={value} aria-pressed={type === value} onClick={() => { setType(value); setPage(1); }} className={`min-h-10 shrink-0 rounded-full border px-3.5 text-xs font-semibold transition ${type === value ? 'border-dental-deep bg-dental-deep text-white' : 'border-dental-border bg-white text-dental-slate hover:border-dental-accent hover:text-dental-deep'}`}>{label}</button>)}</div></div>

    <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <label><span className="field-label">Scan date from</span><input type="date" className="control" value={startDate} max={endDate || undefined} onChange={(event) => { setStartDate(event.target.value); setPage(1); }} /></label>
      <label><span className="field-label">Scan date to</span><input type="date" className="control" value={endDate} min={startDate || undefined} onChange={(event) => { setEndDate(event.target.value); setPage(1); }} /></label>
      {(startDate || endDate) && <button type="button" className="btn-secondary self-end" onClick={() => { setStartDate(''); setEndDate(''); setPage(1); }}>Clear dates</button>}
    </div>
    {error ? <div className="panel flex flex-col items-center p-10 text-center"><p role="alert" className="text-sm text-rose-700">{error}</p><button className="btn-secondary mt-4" type="button" onClick={load}><RotateCcw size={16} />Retry</button></div> : loading ? <div className={`grid gap-4 ${view === 'grid' ? 'sm:grid-cols-2 xl:grid-cols-3' : 'grid-cols-1'}`}>{[1, 2, 3].map((item) => <div key={item} className="panel p-4"><div className="skeleton aspect-[4/3] w-full" /><div className="skeleton mt-4 h-4 w-1/2" /></div>)}</div> : filteredXrays.length ? view === 'grid' ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{filteredXrays.map((xray) => { const id = xray._id || xray.id; return <button key={id} type="button" onClick={() => openViewer(xray)} className="panel group overflow-hidden text-left transition hover:-translate-y-0.5 hover:shadow-md"><div className="relative flex aspect-[4/3] items-center justify-center overflow-hidden bg-dental-deep p-3">{isDicom(xray) ? <FileImage size={34} className="text-white/60" /> : urls[id] && !previewErrors[id] ? <img src={urls[id]} alt="" onError={() => setPreviewErrors((current) => ({ ...current, [id]: true }))} className="h-full w-full object-contain transition duration-200 group-hover:scale-[1.02]" /> : <div className="text-white/65"><FileImage size={30} /><span className="mt-2 block text-xs">Preview unavailable</span></div>}<span className="absolute right-3 top-3"><Badge status={xray.type || 'x-ray'} size="sm" /></span></div><div className="p-4"><div className="flex items-center justify-between gap-2"><p className="truncate text-sm font-semibold text-dental-deep">{isPatient ? patientName(linkedPatient) : patientName(xray.patient)}</p><span className="shrink-0 text-xs text-dental-slate">{dateLabel(xray.takenDate || xray.createdAt)}</span></div><p className="mt-2 truncate text-xs text-dental-slate">{xray.teethNumbers ? `Teeth ${xray.teethNumbers}` : xray.findings || xray.notes || 'No findings recorded'}</p></div></button>; })}</div> : <div className="panel divide-y divide-dental-border">{filteredXrays.map((xray) => <button key={xray._id || xray.id} type="button" onClick={() => openViewer(xray)} className="flex w-full items-center gap-4 px-4 py-4 text-left hover:bg-dental-porcelain sm:px-5"><span className="flex h-14 w-16 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-dental-deep">{urls[xray._id || xray.id] && !isDicom(xray) ? <img src={urls[xray._id || xray.id]} alt="" className="h-full w-full object-cover" /> : <FileImage size={21} className="text-white/75" />}</span><span className="min-w-0 flex-1"><span className="block truncate text-sm font-semibold text-dental-deep">{isPatient ? patientName(linkedPatient) : patientName(xray.patient)}</span><span className="mt-1 block truncate text-xs text-dental-slate">{xray.type || 'X-Ray'} · {dateLabel(xray.takenDate || xray.createdAt)}{xray.teethNumbers ? ` · Teeth ${xray.teethNumbers}` : ''}</span></span><Badge status={xray.type || 'X-Ray'} size="sm" /></button>)}</div> : <EmptyState icon={FileImage} title="No X-Rays found" description={isPatient ? 'Imaging linked to your patient record will appear here.' : 'Upload an image to add it to the secure vault.'} actionButton={!isPatient ? <button className="btn-primary" type="button" onClick={() => setUploadOpen(true)}><ImagePlus size={16} />Upload X-Ray</button> : null} />}

    {!loading && !error && pagination.totalPages > 1 && <nav aria-label="X-Ray pages" className="mt-5 flex items-center justify-between gap-3">
      <button type="button" className="btn-secondary" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}><ArrowLeft size={16} />Previous</button>
      <span className="text-sm text-dental-slate">Page {page} of {pagination.totalPages} · {pagination.total} scans</span>
      <button type="button" className="btn-secondary" disabled={page >= pagination.totalPages} onClick={() => setPage((current) => current + 1)}>Next<ArrowRight size={16} /></button>
    </nav>}
    <Modal isOpen={uploadOpen} onClose={() => !uploading && setUploadOpen(false)} title="Upload an X-Ray" size="lg"><form onSubmit={upload} className="space-y-5">
      <div role="button" tabIndex={0} aria-label="Choose an X-Ray file, or drop one here" onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); fileInputRef.current?.click(); } }} onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={onDrop} className={`flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-5 py-6 text-center transition focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-dental-accent/20 ${dragging ? 'border-dental-accent bg-dental-mint/70' : 'border-dental-border bg-dental-porcelain hover:border-dental-accent/60'}`} onClick={() => fileInputRef.current?.click()}>
        {filePreview ? <img src={filePreview} alt="Selected X-Ray preview" className="mb-3 max-h-48 max-w-full rounded-xl object-contain shadow-sm" /> : <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white text-dental-accent shadow-sm"><UploadCloud size={23} /></span>}
        <p className="mt-3 max-w-full truncate text-sm font-semibold text-dental-deep">{file ? file.name : 'Drop a file here or browse'}</p><p className="mt-1 text-xs text-dental-slate">JPG, PNG, WEBP, or DICOM · Up to 10 MB</p><input ref={fileInputRef} type="file" accept="image/jpeg,image/png,image/webp,image/dicom,application/dicom,.dcm" className="sr-only" onChange={(e) => handleFile(e.target.files?.[0])} />
      </div>
      <div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Patient *</span><select required className="control" value={form.patientId} onChange={(e) => setForm((current) => ({ ...current, patientId: e.target.value }))}><option value="">Select patient</option>{patients.map((patient) => <option key={patient._id || patient.id} value={patient._id || patient.id}>{patientName(patient)}{patient.patientNumber ? ` · ${patient.patientNumber}` : ''}</option>)}</select></label><label><span className="field-label">Image type *</span><select required className="control capitalize" value={form.type} onChange={(e) => setForm((current) => ({ ...current, type: e.target.value }))}>{TYPES.filter(([value]) => value !== 'all').map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label><span className="field-label">Date taken</span><input type="date" className="control" value={form.takenDate} onChange={(e) => setForm((current) => ({ ...current, takenDate: e.target.value }))} /></label><label><span className="field-label">Tooth numbers</span><input className="control" value={form.teethNumbers} onChange={(e) => setForm((current) => ({ ...current, teethNumbers: e.target.value }))} placeholder="e.g. 14, 15" /></label></div>
      <label><span className="field-label">Findings</span><textarea rows="2" className="control min-h-20" value={form.findings} onChange={(e) => setForm((current) => ({ ...current, findings: e.target.value }))} /></label><label><span className="field-label">Notes</span><textarea rows="2" className="control min-h-20" value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} /></label>
      {uploading && <div aria-live="polite"><div className="mb-2 flex justify-between text-xs text-dental-slate"><span>Uploading securely</span><span>{progress}%</span></div><div className="h-2 overflow-hidden rounded-full bg-dental-mint"><div className="h-full rounded-full bg-dental-accent transition-[width]" style={{ width: `${progress}%` }} /></div></div>}
      {formError && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{formError}</p>}
      <div className="flex flex-col-reverse gap-3 border-t border-dental-border pt-4 sm:flex-row sm:justify-end"><button type="button" className="btn-secondary" onClick={() => setUploadOpen(false)} disabled={uploading}>Cancel</button><button type="submit" className="btn-primary" disabled={uploading}>{uploading ? <LoadingSpinner size="sm" /> : <UploadCloud size={16} />}Upload to vault</button></div>
    </form></Modal>

    <Modal isOpen={!!selectedXray} onClose={closeViewer} title={selectedXray ? `${selectedXray.type || 'X-Ray'} · ${dateLabel(selectedXray.takenDate || selectedXray.createdAt)}` : 'X-Ray viewer'} size="xl">
      {selectedXray && <div className="grid gap-5 xl:grid-cols-[minmax(0,1.4fr)_minmax(240px,.6fr)]"><section className="min-w-0"><div className={`grid min-h-[320px] overflow-hidden rounded-2xl bg-black ${compareMode ? 'gap-1 md:grid-cols-2' : 'grid-cols-1'}`}>{compareMode ? <><div className="relative flex min-h-[280px] items-center justify-center overflow-hidden p-2">{renderImage(selectedXray, false)}<span className="absolute left-3 top-3"><Badge status={selectedXray.type || 'X-Ray'} size="sm" /></span></div><div className="relative flex min-h-[280px] items-center justify-center overflow-hidden p-2">{compareId ? renderImage(filteredXrays.find((item) => (item._id || item.id) === compareId), false) : <p className="text-sm text-white/70">Choose an image to compare.</p>}<span className="absolute left-3 top-3"><Badge status={filteredXrays.find((item) => (item._id || item.id) === compareId)?.type || 'Compare'} size="sm" /></span></div></> : <div className="relative flex min-h-[320px] items-center justify-center overflow-hidden p-4">{renderImage(selectedXray)}{filteredXrays.length > 1 && <><button type="button" aria-label="Previous X-Ray" className="absolute left-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/15 text-white backdrop-blur hover:bg-white/25" onClick={() => stepViewer(-1)}><ArrowLeft size={19} /></button><button type="button" aria-label="Next X-Ray" className="absolute right-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/15 text-white backdrop-blur hover:bg-white/25" onClick={() => stepViewer(1)}><ArrowRight size={19} /></button></>}</div>}</div>
        {!compareMode && <div className="mt-3 flex flex-wrap items-center gap-2 rounded-2xl border border-dental-border bg-white p-2"><button type="button" className="icon-button" aria-label="Zoom out" onClick={() => setZoom((value) => Math.max(1, +(value - 0.25).toFixed(2)))}><Minus size={17} /></button><span className="min-w-12 text-center text-xs font-semibold text-dental-slate">{Math.round(zoom * 100)}%</span><button type="button" className="icon-button" aria-label="Zoom in" onClick={() => setZoom((value) => Math.min(4, +(value + 0.25).toFixed(2)))}><Plus size={17} /></button><button type="button" className="icon-button" aria-label="Reset image view" onClick={resetImage}><RotateCcw size={16} /></button><label className="ml-auto flex min-h-10 items-center gap-2 px-2 text-xs text-dental-slate"><span>Contrast</span><input type="range" min="50" max="200" step="5" value={contrast} onChange={(e) => setContrast(Number(e.target.value))} className="w-24 accent-dental-accent" aria-label="Adjust contrast" /></label></div>}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2"><button type="button" className="btn-secondary min-h-10 px-3 text-xs" onClick={() => { setCompareMode((value) => !value); const alternative = filteredXrays.find((item) => (item._id || item.id) !== (selectedXray._id || selectedXray.id)); setCompareId(alternative?._id || alternative?.id || ''); }}>{compareMode ? <X size={15} /> : <Columns2 size={15} />}{compareMode ? 'Close compare' : 'Compare images'}</button>{compareMode && <label className="flex min-h-10 items-center gap-2"><span className="sr-only">Choose comparison image</span><select className="control min-h-10 py-2" value={compareId} onChange={(e) => setCompareId(e.target.value)}><option value="">Choose image</option>{filteredXrays.filter((item) => (item._id || item.id) !== (selectedXray._id || selectedXray.id)).map((item) => <option key={item._id || item.id} value={item._id || item.id}>{item.type} · {dateLabel(item.takenDate || item.createdAt)}</option>)}</select></label>}{urls[selectedXray._id || selectedXray.id] && <a className="btn-secondary min-h-10 px-3 text-xs" href={urls[selectedXray._id || selectedXray.id]} download={selectedXray.originalFilename || 'xray'}><Download size={15} />Download</a>}{!isPatient && <button type="button" className="btn-ghost min-h-10 px-3 text-xs text-rose-700" onClick={() => setDeleteTarget(selectedXray)}><Trash2 size={15} />Delete</button>}</div>
      </section><aside className="space-y-4 rounded-2xl bg-dental-porcelain p-4"><div><p className="eyebrow">Patient</p><p className="mt-1 text-sm font-semibold text-dental-deep">{isPatient ? patientName(linkedPatient) : patientName(selectedXray.patient)}</p></div><div><p className="eyebrow">Scan type</p><p className="mt-1 text-sm capitalize text-dental-ink">{selectedXray.type || 'Not recorded'}</p></div><div><p className="eyebrow">Date taken</p><p className="mt-1 text-sm text-dental-ink">{dateLabel(selectedXray.takenDate || selectedXray.createdAt)}</p></div><div><p className="eyebrow">Teeth</p><p className="mt-1 text-sm text-dental-ink">{selectedXray.teethNumbers || 'Not recorded'}</p></div><div><p className="eyebrow">Findings</p><p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-dental-slate">{selectedXray.findings || 'No findings recorded.'}</p></div><div><p className="eyebrow">Notes</p><p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-dental-slate">{selectedXray.notes || 'No notes recorded.'}</p></div></aside></div>}
    </Modal>
    <DeleteConfirmModal isOpen={!!deleteTarget} onClose={() => !deleting && setDeleteTarget(null)} onConfirm={deleteXray} itemName={deleteTarget?.originalFilename || `${deleteTarget?.type || 'X-Ray'} scan`} isDeleting={deleting} title="Delete X-Ray" />
  </div>;
}
