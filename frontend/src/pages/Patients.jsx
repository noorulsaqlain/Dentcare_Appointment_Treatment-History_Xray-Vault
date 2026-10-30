import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { patientService } from '../services/api';
import { DataTable, Modal, DeleteConfirmModal, LoadingSpinner } from '../components/common';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiSearch, FiEdit2, FiTrash2, FiEye } from 'react-icons/fi';

export default function Patients() {
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [saving, setSaving] = useState(false);
  
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    firstName: '', lastName: '', email: '', phone: '', dateOfBirth: '',
    gender: 'male', bloodGroup: 'O+', allergies: '', medicalHistory: '',
    street: '', city: '', state: '', zipCode: '',
    emergencyName: '', emergencyPhone: '', emergencyRelation: ''
  });

  useEffect(() => {
    fetchPatients();
  }, [page, search]);

  const fetchPatients = async () => {
    setLoading(true);
    try {
      const res = await patientService.getAll({ page, search });
      setPatients(res.data || res); // Handle potentially different API response structures
      setTotalPages(res.totalPages || 1);
    } catch (error) {
      toast.error('Failed to fetch patients');
    } finally {
      setLoading(false);
    }
  };

  const handleOpenModal = (patient = null) => {
    if (patient) {
      setSelectedPatient(patient);
      setFormData({
        firstName: patient.firstName, lastName: patient.lastName, email: patient.email || '',
        phone: patient.phone, dateOfBirth: patient.dateOfBirth ? format(new Date(patient.dateOfBirth), 'yyyy-MM-dd') : '',
        gender: patient.gender, bloodGroup: patient.bloodGroup || '', allergies: patient.allergies?.join(', ') || '',
        medicalHistory: patient.medicalHistory || '',
        street: patient.address?.street || '', city: patient.address?.city || '',
        state: patient.address?.state || '', zipCode: patient.address?.zipCode || '',
        emergencyName: patient.emergencyContact?.name || '', emergencyPhone: patient.emergencyContact?.phone || '',
        emergencyRelation: patient.emergencyContact?.relation || ''
      });
    } else {
      setSelectedPatient(null);
      setFormData({
        firstName: '', lastName: '', email: '', phone: '', dateOfBirth: '',
        gender: 'male', bloodGroup: 'O+', allergies: '', medicalHistory: '',
        street: '', city: '', state: '', zipCode: '',
        emergencyName: '', emergencyPhone: '', emergencyRelation: ''
      });
    }
    setIsModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...formData,
        allergies: formData.allergies.split(',').map(a => a.trim()).filter(a => a),
        address: { street: formData.street, city: formData.city, state: formData.state, zipCode: formData.zipCode },
        emergencyContact: { name: formData.emergencyName, phone: formData.emergencyPhone, relation: formData.emergencyRelation }
      };

      if (selectedPatient) {
        await patientService.update(selectedPatient._id, payload);
        toast.success('Patient updated successfully');
      } else {
        await patientService.create(payload);
        toast.success('Patient added successfully');
      }
      setIsModalOpen(false);
      fetchPatients();
    } catch (error) {
      toast.error('Error saving patient');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    setSaving(true);
    try {
      await patientService.delete(selectedPatient._id);
      toast.success('Patient deleted successfully');
      setIsDeleteModalOpen(false);
      fetchPatients();
    } catch (error) {
      toast.error('Error deleting patient');
    } finally {
      setSaving(false);
    }
  };

  const columns = [
    {
      key: 'name',
      label: 'Patient',
      render: (_, row) => (
        <div>
          <span className="font-semibold text-slate-800">{row.firstName} {row.lastName}</span>
          {row.patientNumber && (
            <span className="block text-xs font-mono text-[#287D78]">{row.patientNumber}</span>
          )}
        </div>
      )
    },
    { key: 'phone', label: 'Phone' },
    { key: 'gender', label: 'Gender', render: (val) => val ? val.charAt(0).toUpperCase() + val.slice(1) : 'N/A' },
    {
      key: 'bloodGroup',
      label: 'Blood Group',
      render: (val) => val ? (
        <span className="px-2 py-0.5 rounded text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">{val}</span>
      ) : '-'
    },
    { key: 'createdAt', label: 'Registered', render: (val) => format(new Date(val), 'MMM dd, yyyy') },
    {
      key: 'actions', label: 'Actions', render: (_, row) => (
        <div className="flex space-x-2">
          <button onClick={(e) => { e.stopPropagation(); navigate(`/patients/${row._id}`); }} className="p-1.5 text-[#287D78] hover:bg-[#E5F4F1] rounded-lg transition-colors" title="View Patient Details"><FiEye size={16} /></button>
          <button onClick={(e) => { e.stopPropagation(); handleOpenModal(row); }} className="p-1.5 text-teal-700 hover:bg-teal-50 rounded-lg transition-colors" title="Edit Patient"><FiEdit2 size={16} /></button>
          <button onClick={(e) => { e.stopPropagation(); setSelectedPatient(row); setIsDeleteModalOpen(true); }} className="p-1.5 text-rose-600 hover:bg-rose-50 rounded-lg transition-colors" title="Delete Record"><FiTrash2 size={16} /></button>
        </div>
      )
    }
  ];

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-[#123C43]">Patient Electronic Health Records</h1>
          <p className="text-sm text-slate-500">Comprehensive patient registry and dental clinical profiles</p>
        </div>
        <button onClick={() => handleOpenModal()} className="bg-[#287D78] hover:bg-[#123C43] text-white rounded-xl px-4 py-2.5 transition-all flex items-center gap-2 font-medium shadow-sm">
          + Add Patient
        </button>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <div className="mb-4 relative w-full md:w-96">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <FiSearch className="text-gray-400" />
          </div>
          <input
            type="text"
            className="w-full rounded-lg border border-gray-300 pl-10 pr-4 py-2 focus:ring-2 focus:ring-sky-500 focus:border-sky-500 outline-none transition"
            placeholder="Search patients..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        {loading ? (
          <div className="flex justify-center p-8"><LoadingSpinner /></div>
        ) : (
          <DataTable
            columns={columns}
            data={patients}
            onRowClick={(row) => navigate(`/patients/${row._id}`)}
            pagination={{ currentPage: page, totalPages }}
            onPageChange={setPage}
          />
        )}
      </div>

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title={selectedPatient ? "Edit Patient" : "Add New Patient"} size="lg">
        <form onSubmit={handleSave} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">First Name</label>
              <input required type="text" name="firstName" value={formData.firstName} onChange={(e) => setFormData({ ...formData, firstName: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Last Name</label>
              <input required type="text" name="lastName" value={formData.lastName} onChange={(e) => setFormData({ ...formData, lastName: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input type="email" name="email" value={formData.email} onChange={(e) => setFormData({ ...formData, email: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Phone</label>
              <input required type="tel" name="phone" value={formData.phone} onChange={(e) => setFormData({ ...formData, phone: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Date of Birth</label>
              <input required type="date" name="dateOfBirth" value={formData.dateOfBirth} onChange={(e) => setFormData({ ...formData, dateOfBirth: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Gender</label>
              <select name="gender" value={formData.gender} onChange={(e) => setFormData({ ...formData, gender: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none bg-white">
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="other">Other</option>
              </select>
            </div>
          </div>
          
          <h4 className="font-semibold border-b pb-2">Medical Information</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
             <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Blood Group</label>
              <select name="bloodGroup" value={formData.bloodGroup} onChange={(e) => setFormData({ ...formData, bloodGroup: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none bg-white">
                <option value="A+">A+</option><option value="A-">A-</option><option value="B+">B+</option><option value="B-">B-</option>
                <option value="AB+">AB+</option><option value="AB-">AB-</option><option value="O+">O+</option><option value="O-">O-</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Allergies (comma separated)</label>
              <input type="text" name="allergies" value={formData.allergies} onChange={(e) => setFormData({ ...formData, allergies: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">Medical History</label>
              <textarea name="medicalHistory" rows="3" value={formData.medicalHistory} onChange={(e) => setFormData({ ...formData, medicalHistory: e.target.value })} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none"></textarea>
            </div>
          </div>

          <div className="flex justify-end space-x-3 pt-4 border-t">
            <button type="button" onClick={() => setIsModalOpen(false)} className="bg-gray-100 hover:bg-gray-200 text-gray-700 px-4 py-2 rounded-lg">Cancel</button>
            <button type="submit" disabled={saving} className="bg-[#287D78] hover:bg-[#123C43] text-white px-5 py-2 rounded-xl font-medium transition-colors shadow-sm">{saving ? 'Saving...' : 'Save Patient'}</button>
          </div>
        </form>
      </Modal>

      <DeleteConfirmModal
        isOpen={isDeleteModalOpen}
        onClose={() => setIsDeleteModalOpen(false)}
        onConfirm={handleDelete}
        title="Delete Patient"
        message={`Are you sure you want to delete ${selectedPatient?.firstName} ${selectedPatient?.lastName}? This action cannot be undone.`}
        loading={saving}
      />
    </div>
  );
}
