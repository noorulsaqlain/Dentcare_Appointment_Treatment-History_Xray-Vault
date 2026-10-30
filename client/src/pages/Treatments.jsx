import React, { useState, useEffect } from 'react';
import { treatmentService, patientService } from '../services/api';
import { DataTable, Modal, LoadingSpinner, Badge } from '../components/common';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiPlus, FiEdit2, FiActivity } from 'react-icons/fi';

export default function Treatments() {
  const [treatments, setTreatments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedTreatment, setSelectedTreatment] = useState(null);
  
  const [formData, setFormData] = useState({
    patient: '',
    procedure: '',
    diagnosis: '',
    teethNumbers: '', 
    description: '',
    cost: '',
    status: 'planned',
    notes: ''
  });

  useEffect(() => {
    fetchTreatments();
    fetchPatients();
  }, []);

  const fetchTreatments = async () => {
    setLoading(true);
    try {
      const res = await treatmentService.getAll();
      setTreatments(res.data || res || []);
    } catch (error) {
      toast.error('Failed to fetch treatments');
    } finally {
      setLoading(false);
    }
  };

  const fetchPatients = async () => {
    try {
      const res = await patientService.getAll({ limit: 100 });
      setPatients(res.data || res || []);
    } catch (error) {
      // Ignore
    }
  };

  const handleOpenModal = (treatment = null) => {
    if (treatment) {
      setSelectedTreatment(treatment);
      setFormData({
        patient: treatment.patient?._id || treatment.patient || '',
        procedure: treatment.procedure || '',
        diagnosis: treatment.diagnosis || '',
        teethNumbers: Array.isArray(treatment.teethNumbers) ? treatment.teethNumbers.join(', ') : '',
        description: treatment.description || '',
        cost: treatment.cost || '',
        status: treatment.status || 'planned',
        notes: treatment.notes || ''
      });
    } else {
      setSelectedTreatment(null);
      setFormData({
        patient: '',
        procedure: '',
        diagnosis: '',
        teethNumbers: '', 
        description: '',
        cost: '',
        status: 'planned',
        notes: ''
      });
    }
    setIsModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!formData.patient) {
      toast.error('Please select a patient');
      return;
    }
    try {
      const payload = {
        ...formData,
        teethNumbers: formData.teethNumbers
          ? formData.teethNumbers.split(',').map(t => parseInt(t.trim(), 10)).filter(n => !isNaN(n))
          : [],
        cost: Number(formData.cost) || 0
      };

      if (selectedTreatment) {
        await treatmentService.update(selectedTreatment._id, payload);
        toast.success('Treatment updated successfully');
      } else {
        await treatmentService.create(payload);
        toast.success('Treatment record created successfully');
      }
      setIsModalOpen(false);
      fetchTreatments();
    } catch (error) {
      const msg = error.response?.data?.error || error.message || 'Error saving treatment';
      toast.error(msg);
    }
  };

  const columns = [
    {
      key: 'patient',
      header: 'Patient',
      render: (val, row) => {
        const p = val || row.patient;
        return p && p.firstName ? `${p.firstName} ${p.lastName}` : 'N/A';
      }
    },
    { key: 'procedure', header: 'Dental Procedure' },
    {
      key: 'teethNumbers',
      header: 'Tooth #',
      render: (val) => Array.isArray(val) && val.length > 0 ? (
        <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
          {val.join(', ')}
        </span>
      ) : '-'
    },
    {
      key: 'dentist',
      header: 'Dentist',
      render: (val, row) => {
        const d = val || row.dentist;
        return d && d.name ? d.name : 'Attending Dentist';
      }
    },
    {
      key: 'date',
      header: 'Date',
      render: (val, row) => {
        const rawDate = val || row.createdAt;
        return rawDate ? format(new Date(rawDate), 'MMM dd, yyyy') : 'N/A';
      }
    },
    {
      key: 'cost',
      header: 'Estimated Cost',
      render: (val) => `$${Number(val || 0).toFixed(2)}`
    },
    {
      key: 'status',
      header: 'Status',
      render: (val) => <Badge status={val || 'planned'} />
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (_, row) => (
        <button
          onClick={() => handleOpenModal(row)}
          className="p-1.5 text-[#287D78] hover:bg-[#E5F4F1] rounded-lg transition-colors"
          title="Edit Treatment"
        >
          <FiEdit2 size={16} />
        </button>
      )
    }
  ];

  return (
    <div className="p-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-8 gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#123C43]">Treatment Plans & Clinical Procedures</h1>
          <p className="text-sm text-slate-500 mt-1">Chairside tooth-specific procedures with FDI two-digit notation</p>
        </div>
        <button
          onClick={() => handleOpenModal()}
          className="inline-flex items-center gap-2 bg-[#287D78] hover:bg-[#123C43] text-white font-medium px-4 py-2.5 rounded-xl shadow-sm transition-all cursor-pointer"
        >
          <FiPlus size={18} />
          <span>Add Treatment</span>
        </button>
      </div>

      <div className="bg-white rounded-2xl shadow-xs border border-slate-100 p-6">
        {loading ? (
          <div className="flex justify-center p-12"><LoadingSpinner size="lg" /></div>
        ) : (
          <DataTable columns={columns} data={treatments} />
        )}
      </div>

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={selectedTreatment ? "Edit Dental Treatment" : "Record Dental Treatment"}
        size="lg"
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                Patient *
              </label>
              <select
                required
                value={formData.patient}
                onChange={(e) => setFormData({ ...formData, patient: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              >
                <option value="">-- Select Patient --</option>
                {patients.map((p) => (
                  <option key={p._id} value={p._id}>
                    {p.firstName} {p.lastName} {p.patientNumber ? `(${p.patientNumber})` : ''}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                Status *
              </label>
              <select
                value={formData.status}
                onChange={(e) => setFormData({ ...formData, status: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none capitalize"
              >
                <option value="planned">Planned</option>
                <option value="in-progress">In-Progress</option>
                <option value="completed">Completed</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Procedure Name *
            </label>
            <input
              required
              type="text"
              placeholder="e.g. Posterior Composite Restoration, Endodontic Obturation"
              value={formData.procedure}
              onChange={(e) => setFormData({ ...formData, procedure: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                Teeth Numbers (Comma Separated)
              </label>
              <input
                type="text"
                placeholder="e.g. 14, 15, 46"
                value={formData.teethNumbers}
                onChange={(e) => setFormData({ ...formData, teethNumbers: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                Standard Fee / Cost ($) *
              </label>
              <input
                required
                type="number"
                step="0.01"
                placeholder="0.00"
                value={formData.cost}
                onChange={(e) => setFormData({ ...formData, cost: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Clinical Diagnosis
            </label>
            <textarea
              rows="2"
              placeholder="e.g. Class II interproximal caries on tooth #14 with reversible pulpitis"
              value={formData.diagnosis}
              onChange={(e) => setFormData({ ...formData, diagnosis: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            ></textarea>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Procedure Notes
            </label>
            <textarea
              rows="2"
              placeholder="e.g. Local anesthesia 2% lidocaine administered. Cavity prepared, etched and bonded."
              value={formData.notes}
              onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            ></textarea>
          </div>

          <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2.5 rounded-xl text-sm font-semibold text-slate-600 hover:bg-slate-100 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl text-sm font-semibold text-white bg-[#287D78] hover:bg-[#123C43] shadow-sm transition-all"
            >
              {selectedTreatment ? "Update Treatment" : "Save Treatment"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
