import React, { useState, useEffect } from 'react';
import { xrayService, patientService } from '../services/api';
import { Modal, LoadingSpinner, DeleteConfirmModal } from '../components/common';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiImage, FiUploadCloud, FiTrash2, FiSearch, FiZoomIn, FiShield } from 'react-icons/fi';

export default function XRayVault() {
  const [xrays, setXrays] = useState([]);
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isViewerModalOpen, setIsViewerModalOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [selectedXray, setSelectedXray] = useState(null);
  
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [formData, setFormData] = useState({
    patient: '',
    type: 'periapical',
    dateTaken: format(new Date(), 'yyyy-MM-dd'),
    notes: '',
    findings: ''
  });

  useEffect(() => {
    fetchXrays();
    fetchPatients();
  }, []);

  const fetchXrays = async () => {
    setLoading(true);
    try {
      const res = await xrayService.getAll();
      setXrays(res.data || res || []);
    } catch (error) {
      toast.error('Failed to fetch x-rays');
    } finally {
      setLoading(false);
    }
  };

  const fetchPatients = async () => {
    try {
      const res = await patientService.getAll({ limit: 100 });
      setPatients(res.data || res || []);
    } catch (error) {
      // ignore
    }
  };

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      const reader = new FileReader();
      reader.onloadend = () => setPreview(reader.result);
      reader.readAsDataURL(selectedFile);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return toast.error('Please select an image file');
    
    const uploadData = new FormData();
    uploadData.append('file', file);
    Object.keys(formData).forEach(key => uploadData.append(key, formData[key]));

    try {
      await xrayService.upload(uploadData);
      toast.success('X-Ray uploaded and indexed in Vault');
      setIsUploadModalOpen(false);
      setFile(null);
      setPreview(null);
      fetchXrays();
    } catch (error) {
      const msg = error.response?.data?.error || error.message || 'Upload failed';
      toast.error(msg);
    }
  };

  const handleDelete = async () => {
    try {
      await xrayService.delete(selectedXray._id);
      toast.success('X-Ray record removed from vault');
      setIsDeleteModalOpen(false);
      fetchXrays();
    } catch (error) {
      toast.error('Failed to delete X-Ray');
    }
  };

  return (
    <div className="p-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-8 gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#123C43] flex items-center gap-2.5">
            <FiShield className="text-[#287D78]" />
            <span>Digital Dental X-Ray Vault</span>
          </h1>
          <p className="text-sm text-slate-500 mt-1">Encrypted chairside radiograph storage, tooth tags, and diagnostic findings</p>
        </div>
        <button
          onClick={() => { setFile(null); setPreview(null); setIsUploadModalOpen(true); }}
          className="inline-flex items-center gap-2 bg-[#287D78] hover:bg-[#123C43] text-white font-medium px-4 py-2.5 rounded-xl shadow-sm transition-all cursor-pointer"
        >
          <FiUploadCloud size={18} />
          <span>Upload Radiograph</span>
        </button>
      </div>

      <div className="bg-white rounded-2xl shadow-xs border border-slate-100 p-6 min-h-[60vh]">
        {loading ? (
          <div className="flex justify-center p-16"><LoadingSpinner size="lg" /></div>
        ) : xrays.length === 0 ? (
          <div className="text-center py-20">
            <div className="w-16 h-16 rounded-2xl bg-[#E5F4F1] text-[#287D78] flex items-center justify-center mx-auto mb-4">
              <FiImage size={32} />
            </div>
            <h3 className="text-lg font-bold text-[#123C43]">No Radiographs in Vault</h3>
            <p className="text-sm text-slate-500 max-w-sm mx-auto mt-1 mb-6">
              Upload digital periapical, bitewing, or panoramic scans to attach diagnostic findings to patient records.
            </p>
            <button
              onClick={() => { setFile(null); setPreview(null); setIsUploadModalOpen(true); }}
              className="px-4 py-2 bg-[#287D78] text-white rounded-xl text-sm font-semibold hover:bg-[#123C43] transition-colors"
            >
              Upload First Radiograph
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
            {xrays.map(xray => (
              <div key={xray._id} className="bg-white rounded-2xl border border-slate-200 overflow-hidden hover:shadow-md transition-shadow group relative flex flex-col">
                <div className="aspect-w-4 aspect-h-3 bg-slate-900 relative">
                  <img
                    src={xray.imageUrl?.startsWith('http') ? xray.imageUrl : `http://localhost:5000${xray.imageUrl?.startsWith('/') ? '' : '/'}${xray.imageUrl}`}
                    alt={xray.type}
                    className="object-cover w-full h-48 filter grayscale contrast-125"
                    onError={(e) => {
                      e.target.onerror = null;
                      e.target.src = 'https://images.unsplash.com/photo-1588776814546-1ffcf47267a5?auto=format&fit=crop&w=500&q=80';
                    }}
                  />
                  <div className="absolute inset-0 bg-slate-950/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-2">
                    <button
                      onClick={() => { setSelectedXray(xray); setIsViewerModalOpen(true); }}
                      className="bg-white text-[#123C43] p-2.5 rounded-xl hover:bg-[#E5F4F1] transition-colors shadow"
                      title="Inspect Image"
                    >
                      <FiZoomIn size={18} />
                    </button>
                    <button
                      onClick={() => { setSelectedXray(xray); setIsDeleteModalOpen(true); }}
                      className="bg-white text-rose-600 p-2.5 rounded-xl hover:bg-rose-50 transition-colors shadow"
                      title="Delete Radiograph"
                    >
                      <FiTrash2 size={18} />
                    </button>
                  </div>
                </div>
                <div className="p-4 flex-1 flex flex-col justify-between">
                  <div>
                    <p className="font-semibold text-slate-800 truncate">
                      {xray.patient ? `${xray.patient.firstName} ${xray.patient.lastName}` : 'General Archive'}
                    </p>
                    {xray.findings && (
                      <p className="text-xs text-slate-500 mt-1 line-clamp-2">{xray.findings}</p>
                    )}
                  </div>
                  <div className="flex justify-between items-center mt-3 pt-2 border-t border-slate-100">
                    <span className="text-[11px] font-bold bg-[#E5F4F1] text-[#123C43] px-2.5 py-0.5 rounded-full capitalize">
                      {xray.type}
                    </span>
                    <span className="text-xs text-slate-400">
                      {format(new Date(xray.takenDate || xray.createdAt), 'MMM dd, yyyy')}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Upload Modal */}
      <Modal isOpen={isUploadModalOpen} onClose={() => setIsUploadModalOpen(false)} title="Upload Patient Radiograph" size="md">
        <form onSubmit={handleUpload} className="space-y-4">
          <div className="border-2 border-dashed border-slate-300 rounded-2xl p-6 text-center bg-[#F7FAF9]">
            {preview ? (
              <div className="relative">
                <img src={preview} alt="Preview" className="max-h-48 mx-auto rounded-xl shadow-sm filter grayscale" />
                <button
                  type="button"
                  onClick={() => { setFile(null); setPreview(null); }}
                  className="absolute top-2 right-2 bg-rose-500 text-white p-1 rounded-full text-xs hover:bg-rose-600"
                >
                  ✕
                </button>
              </div>
            ) : (
              <div>
                <FiUploadCloud className="mx-auto h-12 w-12 text-[#287D78] mb-2" />
                <label className="cursor-pointer text-[#287D78] hover:text-[#123C43] font-semibold text-sm">
                  <span>Choose file from device</span>
                  <input type="file" className="hidden" accept="image/*" onChange={handleFileChange} />
                </label>
                <p className="text-xs text-slate-400 mt-1">DICOM, PNG, JPG, or TIFF up to 10MB</p>
              </div>
            )}
          </div>
          
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">Patient *</label>
            <select
              required
              value={formData.patient}
              onChange={(e) => setFormData({ ...formData, patient: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            >
              <option value="">-- Choose Patient --</option>
              {patients.map(p => (
                <option key={p._id} value={p._id}>
                  {p.firstName} {p.lastName} {p.patientNumber ? `(${p.patientNumber})` : ''}
                </option>
              ))}
            </select>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">Radiograph Modality</label>
              <select
                value={formData.type}
                onChange={(e) => setFormData({ ...formData, type: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none capitalize"
              >
                <option value="periapical">Periapical (Single Tooth)</option>
                <option value="bitewing">Bitewing (Interproximal)</option>
                <option value="panoramic">Panoramic (Full Jaw OPG)</option>
                <option value="cephalometric">Cephalometric (Orthodontic)</option>
                <option value="cbct">CBCT 3D Volume</option>
                <option value="other">Other Dental Imaging</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">Exposure Date *</label>
              <input
                type="date"
                required
                value={formData.dateTaken}
                onChange={(e) => setFormData({ ...formData, dateTaken: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              />
            </div>
          </div>
          
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">Diagnostic Findings & Annotations</label>
            <textarea
              rows="3"
              placeholder="e.g. Radiolucency at apex of tooth #15 indicating periapical abscess. Bone level normal."
              value={formData.findings}
              onChange={(e) => setFormData({ ...formData, findings: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            ></textarea>
          </div>
          
          <div className="pt-2">
            <button
              type="submit"
              disabled={!file}
              className="w-full bg-[#287D78] hover:bg-[#123C43] text-white py-3 rounded-xl text-sm font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer shadow-sm"
            >
              Secure & Store in Vault
            </button>
          </div>
        </form>
      </Modal>

      {/* Viewer Modal */}
      <Modal isOpen={isViewerModalOpen} onClose={() => setIsViewerModalOpen(false)} title="Radiographic Lightbox Viewer" size="xl">
        {selectedXray && (
          <div className="bg-slate-950 rounded-2xl p-4 flex flex-col items-center">
            <div className="w-full flex justify-center bg-black rounded-xl p-2 border border-slate-800">
              <img
                src={selectedXray.imageUrl?.startsWith('http') ? selectedXray.imageUrl : `http://localhost:5000${selectedXray.imageUrl?.startsWith('/') ? '' : '/'}${selectedXray.imageUrl}`}
                alt="XRay Full Resolution"
                className="max-h-[65vh] object-contain filter contrast-125"
                onError={(e) => {
                  e.target.onerror = null;
                  e.target.src = 'https://images.unsplash.com/photo-1588776814546-1ffcf47267a5?auto=format&fit=crop&w=1200&q=80';
                }}
              />
            </div>
            <div className="w-full bg-white mt-4 p-5 rounded-xl text-sm text-slate-700 shadow-sm">
              <div className="flex flex-wrap justify-between items-center gap-2 mb-3 pb-3 border-b border-slate-100">
                <h4 className="font-bold text-base text-[#123C43]">
                  {selectedXray.patient?.firstName} {selectedXray.patient?.lastName}
                </h4>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#E5F4F1] text-[#123C43] capitalize">
                    {selectedXray.type}
                  </span>
                  <span className="text-xs text-slate-500">
                    Taken: {format(new Date(selectedXray.takenDate || selectedXray.createdAt), 'PPP')}
                  </span>
                </div>
              </div>
              {selectedXray.findings && (
                <div className="bg-[#F7FAF9] p-3 rounded-lg border border-slate-100">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-600 block mb-1">Radiologist & Clinical Findings:</span>
                  <p className="text-slate-800">{selectedXray.findings}</p>
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>

      <DeleteConfirmModal
        isOpen={isDeleteModalOpen}
        onClose={() => setIsDeleteModalOpen(false)}
        onConfirm={handleDelete}
        title="Delete Radiograph Record"
        message="Are you sure you want to permanently delete this dental radiograph from the vault? This action cannot be undone."
      />
    </div>
  );
}
