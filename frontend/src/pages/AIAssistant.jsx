import React, { useState } from 'react';
import { Activity, AlertCircle, AlertTriangle, CheckCircle2, Clock3, Image, RotateCw, ShieldAlert, Sparkles, Stethoscope } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { aiService, getApiErrorMessage } from '../services/api';
import { Badge, LoadingSpinner } from '../components/common';
import { firstValidationMessage, symptomAnalysisSchema } from '../schemas/formSchemas';

const urgencyTone = (level) => {
  const value = String(level || '').toLowerCase();
  if (value === 'emergency') return 'status-danger';
  if (value === 'high' || value === 'urgent') return 'status-warning';
  if (value === 'moderate') return 'status-info';
  return value === 'low' ? 'status-success' : 'status-info';
};
const list = (value) => Array.isArray(value) ? value : [];

export default function AIAssistant() {
  const [mode, setMode] = useState('symptoms');
  const [form, setForm] = useState({ symptoms: '', teethNumbers: '', patientAge: '', medicalHistory: '' });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [xrayFile, setXrayFile] = useState(null);
  const [xrayResult, setXrayResult] = useState(null);
  const [xrayLoading, setXrayLoading] = useState(false);
  const [xrayError, setXrayError] = useState('');
  const [xrayConsent, setXrayConsent] = useState(false);
  const [xrayTeeth, setXrayTeeth] = useState('');
  const [xrayNotes, setXrayNotes] = useState('');

  const analyze = async (event) => {
    event.preventDefault();
    const validation = symptomAnalysisSchema.safeParse({ symptoms: form.symptoms.trim(), teethNumbers: form.teethNumbers.trim() || undefined, patientAge: form.patientAge ? Number(form.patientAge) : 'Adult', medicalHistory: form.medicalHistory.trim() || undefined });
    if (!validation.success) { const message = firstValidationMessage(validation); setError(message); toast.error(message); return; }
    setLoading(true); setError(''); setResult(null);
    try {
      const response = await aiService.analyzeSymptoms(validation.data);
      const data = response?.data || response?.analysis;
      if (!data) throw new Error('The clinical decision support service returned no result.');
      setResult({ source: response.source || 'dentcare-clinical-rule-engine', data });
      toast.success('Decision support result is ready.');
    } catch (err) { const message = getApiErrorMessage(err, 'The analysis could not be completed.'); setError(message); toast.error(message); }
    finally { setLoading(false); }
  };

  const reviewXray = async (event) => {
    event.preventDefault();
    if (!xrayFile) { setXrayError('Choose a JPEG, PNG, or WebP X-ray image first.'); return; }
    if (xrayFile.size > 10 * 1024 * 1024) { setXrayError('The image must be 10 MB or smaller.'); return; }
    if (!xrayConsent) { setXrayError('Confirm that you want to send this image to Google’s AI service for review.'); return; }
    setXrayLoading(true); setXrayError(''); setXrayResult(null);
    try {
      const response = await aiService.interpretXRay(xrayFile, { teethNumbers: xrayTeeth.trim(), clinicalNotes: xrayNotes.trim() });
      if (!response?.data) throw new Error('The image review service returned no result.');
      setXrayResult(response);
      toast.success('Live X-ray review is ready.');
    } catch (err) {
      const message = getApiErrorMessage(err, 'X-ray review could not be completed.');
      setXrayError(message); toast.error(message);
    } finally { setXrayLoading(false); }
  };

  const sourceLabel = result?.source?.toLowerCase().includes('gemini') || result?.source?.toLowerCase().includes('ai') ? 'AI-assisted' : 'Offline guidance';

  return <div className="page-shell animate-fade-in">
    <div className="page-header"><div><h1 className="page-heading">AI assistant</h1><p className="page-subtitle">Review symptoms or request an AI-assisted X-ray review.</p></div><span className="inline-flex items-center gap-2 self-start rounded-full border border-dental-border bg-white px-3 py-2 text-xs font-semibold text-dental-slate sm:self-auto"><ShieldAlert size={15} className="text-dental-accent" />Decision support only</span></div>

    <div className="mb-5 inline-flex flex-wrap rounded-xl border border-dental-border bg-white p-1" role="tablist" aria-label="AI assistant tools">
      {[[ 'symptoms', 'Symptom triage', Activity ], [ 'xray', 'X-ray review', Image ]].map(([value, label, Icon]) =>
        <button key={value} type="button" role="tab" aria-selected={mode === value} onClick={() => setMode(value)} className={`flex min-h-10 items-center gap-2 rounded-lg px-3.5 text-sm font-semibold transition ${mode === value ? 'bg-dental-deep text-white' : 'text-dental-slate hover:bg-dental-porcelain'}`}><Icon size={16} />{label}</button>
      )}
    </div>

    {mode === 'symptoms' ? <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,.95fr)_minmax(420px,1.05fr)]">
      <section className="panel panel-pad"><div className="mb-5 flex items-center gap-3"><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-dental-mint text-dental-accent"><Stethoscope size={21} /></span><div><h2 className="section-heading">Describe the concern</h2><p className="mt-1 text-xs text-dental-slate">Avoid including identifying information.</p></div></div>
        <form onSubmit={analyze} className="space-y-4">
          <label><span className="field-label">Symptoms and clinical notes *</span><textarea required rows="5" className="control min-h-32 resize-y" value={form.symptoms} onChange={(e) => setForm((current) => ({ ...current, symptoms: e.target.value }))} placeholder="Describe the reported symptoms and duration." /></label>
          <div className="grid gap-4 sm:grid-cols-2"><label><span className="field-label">Tooth numbers</span><input className="control" value={form.teethNumbers} onChange={(e) => setForm((current) => ({ ...current, teethNumbers: e.target.value }))} placeholder="For example, 14 or 14, 15" /></label><label><span className="field-label">Patient age</span><input type="number" min="1" max="120" className="control" value={form.patientAge} onChange={(e) => setForm((current) => ({ ...current, patientAge: e.target.value }))} placeholder="Age in years" /></label></div>
          <label><span className="field-label">Relevant medical history</span><textarea rows="2" className="control min-h-20" value={form.medicalHistory} onChange={(e) => setForm((current) => ({ ...current, medicalHistory: e.target.value }))} placeholder="Include only details needed for this review." /></label>
          {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{error}</p>}
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs leading-5 text-amber-900"><span className="font-semibold">Clinical review required.</span> This output is decision support. It does not diagnose a patient or replace a licensed clinician’s examination.</div>
          <button type="submit" disabled={loading} className="btn-primary w-full sm:w-auto">{loading ? <LoadingSpinner size="sm" label="Analyzing" /> : <Sparkles size={17} />}Run symptom analysis</button>
        </form>
      </section>

      <section aria-live="polite" aria-busy={loading}>
        {loading ? <div className="panel space-y-4 p-6"><div className="skeleton h-7 w-1/3" /><div className="skeleton h-24 w-full" /><div className="skeleton h-20 w-full" /><div className="skeleton h-16 w-full" /></div> : result ? <article className="panel overflow-hidden"><div className="flex flex-col gap-4 border-b border-dental-border bg-dental-porcelain/70 p-5 sm:flex-row sm:items-center sm:justify-between"><div><p className="eyebrow">Analysis result</p><div className="mt-2 flex flex-wrap items-center gap-2"><Badge status={result.data.urgencyLevel || 'routine'} /><span className="inline-flex items-center gap-1.5 rounded-full border border-dental-border bg-white px-2.5 py-1 text-xs font-medium text-dental-slate"><span className={`h-2 w-2 rounded-full ${sourceLabel === 'AI-assisted' ? 'bg-dental-accent' : 'bg-amber-500'}`} />{sourceLabel}</span></div></div><span className="text-xs text-dental-slate">{form.teethNumbers ? `Teeth ${form.teethNumbers}` : 'No tooth specified'}</span></div>
          <div className="space-y-5 p-5 sm:p-6">{sourceLabel === 'Offline guidance' && <p role="status" className="rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-sm text-amber-900">Live AI was unavailable. This is basic guidance. Run the analysis again to retry.</p>}<div><h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-dental-deep"><AlertCircle size={17} className="text-dental-accent" />Possible diagnoses</h3><ul className="space-y-2">{list(result.data.differentialDiagnosis || result.data.potentialConditions).map((item, index) => <li key={index} className="rounded-xl border border-dental-border bg-white px-3.5 py-2.5 text-sm text-dental-ink">{item}</li>)}</ul></div><div><h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-dental-deep"><CheckCircle2 size={17} className="text-dental-accent" />Suggested next steps</h3><ul className="space-y-2">{list(result.data.recommendedProcedures || result.data.recommendedActions).map((item, index) => <li key={index} className="flex gap-2.5 text-sm leading-6 text-dental-ink"><CheckCircle2 size={16} className="mt-1 shrink-0 text-emerald-700" />{item}</li>)}</ul></div>{list(result.data.suggestedMedications).length > 0 && <div><h3 className="mb-2 text-sm font-semibold text-dental-deep">Medication suggestions</h3><p className="mb-2 text-xs text-dental-slate">Verify allergies, contraindications, and dosing before any prescribing decision.</p><div className="space-y-2">{list(result.data.suggestedMedications).map((item, index) => <div key={index} className="rounded-xl bg-dental-porcelain px-3.5 py-3 text-sm"><p className="font-semibold text-dental-ink">{item.name}</p><p className="mt-1 text-xs text-dental-slate">{item.generalAdvice || item.advice || 'Ask a dentist or pharmacist before using any medicine.'}</p></div>)}</div></div>}<div className="flex gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs leading-5 text-amber-900"><AlertTriangle size={16} className="mt-0.5 shrink-0" />{result.data.disclaimer || 'Decision support only. A licensed clinician must review this information.'}</div></div>
        </article> : <div className="panel flex min-h-[340px] flex-col items-center justify-center p-8 text-center"><div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-dental-mint text-dental-accent"><Clock3 size={25} /></div><h2 className="text-lg font-semibold text-dental-deep">Your result will appear here</h2><p className="mt-2 max-w-sm text-sm leading-6 text-dental-slate">Enter the symptoms and select “Run symptom analysis” to request a result from the clinical support service.</p></div>}
      </section>
    </div> : <div className="grid items-start gap-5 xl:grid-cols-2">
      <section className="panel panel-pad"><div className="mb-5 flex items-center gap-3"><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-dental-mint text-dental-accent"><Image size={21} /></span><div><h2 className="section-heading">Review an X-ray image</h2><p className="mt-1 text-xs text-dental-slate">JPEG, PNG, or WebP · up to 10 MB</p></div></div>
        <form onSubmit={reviewXray} className="space-y-4">
          <label><span className="field-label">Choose image *</span><input type="file" required accept="image/jpeg,image/png,image/webp" className="control file:mr-3 file:rounded-lg file:border-0 file:bg-dental-mint file:px-3 file:py-2 file:text-sm file:font-semibold file:text-dental-deep" onChange={(event) => { setXrayFile(event.target.files?.[0] || null); setXrayError(''); setXrayResult(null); }} /></label>
          <label><span className="field-label">Tooth numbers (optional)</span><input className="control" value={xrayTeeth} onChange={(event) => setXrayTeeth(event.target.value)} maxLength={100} placeholder="For example, 14 or 14, 15" /></label>
          <label><span className="field-label">Additional context (optional)</span><textarea className="control min-h-20" rows="3" maxLength={2000} value={xrayNotes} onChange={(event) => setXrayNotes(event.target.value)} placeholder="Only include details relevant to the image review." /></label>
          <label className="flex items-start gap-2.5 rounded-xl border border-dental-border bg-dental-porcelain p-3.5 text-xs leading-5 text-dental-slate"><input type="checkbox" checked={xrayConsent} onChange={(event) => setXrayConsent(event.target.checked)} className="mt-1 accent-teal-700" /><span>I understand this image and notes will be sent to Google’s AI service to generate the review. I will not include my name or other identifying details.</span></label>
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs leading-5 text-amber-900"><span className="font-semibold">Not a diagnosis.</span> AI may miss or misread findings. A licensed dentist must review the original X-ray before care decisions.</div>
          {xrayError && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm text-rose-800">{xrayError}</p>}
          <button type="submit" disabled={xrayLoading} className="btn-primary w-full sm:w-auto">{xrayLoading ? <LoadingSpinner size="sm" label="Reviewing image" /> : <Sparkles size={17} />}Review X-ray with AI</button>
        </form>
      </section>
      <section aria-live="polite" aria-busy={xrayLoading}>
        {xrayLoading ? <div className="panel space-y-4 p-6"><div className="skeleton h-7 w-1/3" /><div className="skeleton h-24 w-full" /><div className="skeleton h-20 w-full" /></div> : xrayResult ? <article className="panel overflow-hidden"><div className="border-b border-dental-border bg-dental-porcelain/70 p-5"><p className="eyebrow">Live image review</p><div className="mt-2 flex flex-wrap items-center gap-2"><Badge status={xrayResult.data.imageQuality || 'uncertain'} /><span className="rounded-full border border-dental-border bg-white px-2.5 py-1 text-xs text-dental-slate">AI-assisted review</span></div></div><div className="space-y-5 p-5 sm:p-6">{[['Visible observations', xrayResult.data.observations], ['Possible concerns (not diagnoses)', xrayResult.data.possibleConcerns], ['Suggested follow-up', xrayResult.data.recommendedFollowUp], ['Image limitations', xrayResult.data.limitations]].map(([heading, items]) => <div key={heading}><h3 className="mb-2 text-sm font-semibold text-dental-deep">{heading}</h3>{list(items).length ? <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6 text-dental-ink">{items.map((item, index) => <li key={index}>{item}</li>)}</ul> : <p className="text-sm text-dental-slate">No additional details returned.</p>}</div>)}<div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs leading-5 text-amber-900"><AlertTriangle size={16} className="mr-2 inline" />{xrayResult.data.disclaimer}</div></div></article> : <div className="panel flex min-h-[300px] flex-col items-center justify-center p-8 text-center"><div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-dental-mint text-dental-accent"><Image size={24} /></div><h2 className="text-lg font-semibold text-dental-deep">Your X-ray review will appear here</h2><p className="mt-2 max-w-sm text-sm leading-6 text-dental-slate">Choose an image and confirm the sharing notice to request an AI-assisted review.</p></div>}
      </section>
    </div>}
  </div>;
}
