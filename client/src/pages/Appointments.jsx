import React, { useState, useEffect } from 'react';
import { appointmentService, patientService } from '../services/api';
import { DataTable, Modal, LoadingSpinner, Badge } from '../components/common';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiCalendar, FiList, FiEdit2, FiX, FiCheck, FiPlus, FiClock, FiUser } from 'react-icons/fi';

export default function Appointments() {
  const [appointments, setAppointments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [dentists, setDentists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState('list');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedAppt, setSelectedAppt] = useState(null);
  
  const [filters, setFilters] = useState({ status: '', date: '' });
  
  const [formData, setFormData] = useState({
    patient: '',
    dentist: '',
    date: '',
    startTime: '09:00',
    endTime: '09:30',
    type: 'checkup',
    notes: ''
  });

  useEffect(() => {
    fetchAppointments();
  }, [filters]);

  useEffect(() => {
    fetchPatients();
    fetchDentists();
  }, []);

  const fetchAppointments = async () => {
    setLoading(true);
    try {
      const res = await appointmentService.getAll(filters);
      setAppointments(res.data || res || []);
    } catch (error) {
      toast.error('Failed to fetch appointments');
    } finally {
      setLoading(false);
    }
  };

  const fetchPatients = async () => {
    try {
      const res = await patientService.getAll({ limit: 100 });
      setPatients(res.data || res || []);
    } catch (error) {
      console.error('Patient fetch notice:', error);
    }
  };

  const fetchDentists = async () => {
    try {
      const res = await appointmentService.getDentists();
      setDentists(res.data || res || []);
    } catch (error) {
      console.error('Dentist fetch notice:', error);
    }
  };

  const handleStartTimeChange = (newStartTime) => {
    let newEndTime = formData.endTime;
    if (newStartTime) {
      const parts = newStartTime.split(':');
      const h = parseInt(parts[0], 10) || 9;
      const m = parseInt(parts[1], 10) || 0;
      const totalMinutes = h * 60 + m + 30;
      const endH = String(Math.floor(totalMinutes / 60)).padStart(2, '0');
      const endM = String(totalMinutes % 60).padStart(2, '0');
      newEndTime = `${endH}:${endM}`;
    }
    setFormData({ ...formData, startTime: newStartTime, endTime: newEndTime });
  };

  const handleOpenModal = (appt = null) => {
    if (appt) {
      setSelectedAppt(appt);
      setFormData({
        patient: appt.patient?._id || appt.patient || '',
        dentist: appt.dentist?._id || appt.dentist || '',
        date: appt.date ? format(new Date(appt.date), 'yyyy-MM-dd') : '',
        startTime: appt.startTime || '09:00',
        endTime: appt.endTime || '09:30',
        type: appt.type || 'checkup',
        notes: appt.notes || ''
      });
    } else {
      setSelectedAppt(null);
      setFormData({
        patient: '',
        dentist: dentists.length > 0 ? dentists[0]._id : '',
        date: format(new Date(), 'yyyy-MM-dd'),
        startTime: '09:00',
        endTime: '09:30',
        type: 'checkup',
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
      if (selectedAppt) {
        await appointmentService.update(selectedAppt._id, formData);
        toast.success('Appointment updated successfully');
      } else {
        await appointmentService.create(formData);
        toast.success('Appointment booked successfully');
      }
      setIsModalOpen(false);
      fetchAppointments();
    } catch (error) {
      const msg = error.response?.data?.error || error.message || 'Error saving appointment';
      toast.error(msg);
    }
  };

  const handleUpdateStatus = async (id, status) => {
    try {
      await appointmentService.updateStatus(id, status);
      toast.success(`Appointment status updated to ${status}`);
      fetchAppointments();
    } catch (error) {
      toast.error('Error updating status');
    }
  };

  const columns = [
    {
      key: 'patient',
      header: 'Patient',
      render: (val, row) => {
        const p = val || row?.patient;
        return p && p.firstName ? (
          <div>
            <span className="font-semibold text-slate-800">{p.firstName} {p.lastName || ''}</span>
            {p.phone && <span className="block text-xs text-slate-500">{p.phone}</span>}
          </div>
        ) : 'N/A';
      }
    },
    {
      key: 'dentist',
      header: 'Attending Dentist',
      render: (val, row) => {
        const d = val || row?.dentist;
        return d && d.name ? (
          <div>
            <span className="font-medium text-slate-800">{d.name}</span>
            {d.specialization && <span className="block text-xs text-[#287D78]">{d.specialization}</span>}
          </div>
        ) : <span className="text-slate-400">General Practice</span>;
      }
    },
    {
      key: 'date',
      header: 'Date & Time',
      render: (val, row) => {
        const rawDate = val || row?.date;
        if (!rawDate) return 'N/A';
        try {
          const d = new Date(rawDate);
          return (
            <div>
              <span className="font-medium text-slate-800">{format(d, 'MMM dd, yyyy')}</span>
              <span className="block text-xs text-slate-500">{row.startTime || '09:00'} - {row.endTime || '09:30'}</span>
            </div>
          );
        } catch {
          return 'N/A';
        }
      }
    },
    {
      key: 'type',
      header: 'Procedure',
      render: (val, row) => (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#E5F4F1] text-[#123C43] capitalize">
          {val || row.type || 'checkup'}
        </span>
      )
    },
    {
      key: 'status',
      header: 'Status',
      render: (val, row) => <Badge status={val || row?.status || 'scheduled'} />
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (_, row) => (
        <div className="flex items-center gap-1.5">
          {row.status !== 'confirmed' && row.status !== 'completed' && row.status !== 'cancelled' && (
            <button
              onClick={() => handleUpdateStatus(row._id, 'confirmed')}
              className="p-1.5 text-emerald-600 hover:bg-emerald-50 rounded-lg transition-colors"
              title="Confirm Appointment"
            >
              <FiCheck size={16} />
            </button>
          )}
          {row.status === 'confirmed' && (
            <button
              onClick={() => handleUpdateStatus(row._id, 'completed')}
              className="p-1.5 text-sky-600 hover:bg-sky-50 rounded-lg transition-colors"
              title="Mark Completed"
            >
              <FiCheck size={16} />
            </button>
          )}
          <button
            onClick={() => handleOpenModal(row)}
            className="p-1.5 text-[#287D78] hover:bg-[#E5F4F1] rounded-lg transition-colors"
            title="Edit Details"
          >
            <FiEdit2 size={16} />
          </button>
          {row.status !== 'cancelled' && row.status !== 'completed' && (
            <button
              onClick={() => handleUpdateStatus(row._id, 'cancelled')}
              className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg transition-colors"
              title="Cancel Appointment"
            >
              <FiX size={16} />
            </button>
          )}
        </div>
      )
    }
  ];

  return (
    <div className="p-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-8 gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#123C43]">Clinic Schedule & Appointments</h1>
          <p className="text-sm text-slate-500 mt-1">Real-time dental chair booking with automated conflict protection</p>
        </div>
        <button
          onClick={() => handleOpenModal()}
          className="inline-flex items-center gap-2 bg-[#287D78] hover:bg-[#123C43] text-white font-medium px-4 py-2.5 rounded-xl shadow-sm transition-all cursor-pointer"
        >
          <FiPlus size={18} />
          <span>Book Appointment</span>
        </button>
      </div>

      {/* Main Container */}
      <div className="bg-white rounded-2xl shadow-xs border border-slate-100 p-6">
        {/* Filters and View Switcher */}
        <div className="flex flex-col md:flex-row justify-between items-center mb-6 gap-4">
          <div className="flex flex-wrap gap-3 w-full md:w-auto">
            <select
              className="rounded-xl border border-slate-200 px-3.5 py-2 text-sm bg-white text-slate-700 outline-none focus:ring-2 focus:ring-[#287D78]"
              value={filters.status}
              onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            >
              <option value="">All Statuses</option>
              <option value="scheduled">Scheduled</option>
              <option value="confirmed">Confirmed</option>
              <option value="in-progress">In-Progress</option>
              <option value="completed">Completed</option>
              <option value="cancelled">Cancelled</option>
            </select>
            <input
              type="date"
              className="rounded-xl border border-slate-200 px-3.5 py-2 text-sm text-slate-700 outline-none focus:ring-2 focus:ring-[#287D78]"
              value={filters.date}
              onChange={(e) => setFilters({ ...filters, date: e.target.value })}
            />
          </div>

          <div className="flex bg-slate-100 p-1 rounded-xl">
            <button
              onClick={() => setView('list')}
              className={`px-3.5 py-1.5 rounded-lg flex items-center text-xs font-semibold transition ${
                view === 'list' ? 'bg-white shadow-xs text-[#123C43]' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              <FiList className="mr-1.5" /> List View
            </button>
            <button
              onClick={() => setView('calendar')}
              className={`px-3.5 py-1.5 rounded-lg flex items-center text-xs font-semibold transition ${
                view === 'calendar' ? 'bg-white shadow-xs text-[#123C43]' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              <FiCalendar className="mr-1.5" /> Daily Timeline
            </button>
          </div>
        </div>

        {/* Content */}
        {loading ? (
          <div className="flex justify-center p-12"><LoadingSpinner size="lg" /></div>
        ) : view === 'list' ? (
          <DataTable columns={columns} data={appointments} />
        ) : (
          <div className="py-10 px-6 text-center border-2 border-dashed border-slate-200 rounded-2xl bg-[#F7FAF9]/60">
            <div className="w-12 h-12 rounded-2xl bg-[#E5F4F1] text-[#287D78] flex items-center justify-center mx-auto mb-3">
              <FiClock size={24} />
            </div>
            <h3 className="text-base font-semibold text-[#123C43] mb-1">Chairside Daily Schedule Overview</h3>
            <p className="text-xs text-slate-500 max-w-md mx-auto mb-4">
              Showing active bookings ({appointments.length} appointments). Bookings are conflict-checked automatically against dentist calendars.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 max-w-4xl mx-auto text-left">
              {appointments.slice(0, 6).map((appt) => (
                <div key={appt._id} className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs">
                  <div className="flex justify-between items-center mb-1.5">
                    <span className="text-xs font-bold text-[#287D78]">{appt.startTime || '09:00'} - {appt.endTime || '09:30'}</span>
                    <Badge status={appt.status} size="sm" />
                  </div>
                  <h4 className="font-semibold text-sm text-slate-800">{appt.patient?.firstName} {appt.patient?.lastName}</h4>
                  <p className="text-xs text-slate-500">Dr. {appt.dentist?.name || 'Assigned Staff'} • <span className="capitalize">{appt.type}</span></p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Booking / Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={selectedAppt ? "Edit Appointment Details" : "Book New Dental Appointment"}
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Select Patient *
            </label>
            <select
              required
              value={formData.patient}
              onChange={(e) => setFormData({ ...formData, patient: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            >
              <option value="">-- Choose Patient --</option>
              {patients.map((p) => (
                <option key={p._id} value={p._id}>
                  {p.firstName} {p.lastName} {p.patientNumber ? `(${p.patientNumber})` : ''} - {p.phone}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Attending Dentist *
            </label>
            <select
              required
              value={formData.dentist}
              onChange={(e) => setFormData({ ...formData, dentist: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
            >
              <option value="">-- Choose Dentist --</option>
              {dentists.map((d) => (
                <option key={d._id} value={d._id}>
                  {d.name} {d.specialization ? `(${d.specialization})` : ''}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                Date *
              </label>
              <input
                required
                type="date"
                value={formData.date}
                onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                Start Time *
              </label>
              <input
                required
                type="time"
                value={formData.startTime}
                onChange={(e) => handleStartTimeChange(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
                End Time *
              </label>
              <input
                required
                type="time"
                value={formData.endTime}
                onChange={(e) => setFormData({ ...formData, endTime: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Procedure Type *
            </label>
            <select
              value={formData.type}
              onChange={(e) => setFormData({ ...formData, type: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none capitalize"
            >
              <option value="checkup">Comprehensive Oral Checkup</option>
              <option value="cleaning">Dental Scaling & Polishing</option>
              <option value="filling">Composite Tooth Filling</option>
              <option value="root-canal">Endodontic Root Canal Therapy</option>
              <option value="extraction">Surgical / Simple Tooth Extraction</option>
              <option value="crown">Ceramic Crown / Bridge Placement</option>
              <option value="braces">Orthodontic Adjustment / Braces</option>
              <option value="whitening">Laser Teeth Whitening</option>
              <option value="implant">Dental Implant Consultation</option>
              <option value="other">Other Dental Consultation</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">
              Clinical Notes / Symptoms
            </label>
            <textarea
              rows="3"
              value={formData.notes}
              onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none"
              placeholder="e.g. Chief complaint: Sensitivity on lower right molar #46 upon cold exposure."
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
              {selectedAppt ? "Update Booking" : "Confirm Booking"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
