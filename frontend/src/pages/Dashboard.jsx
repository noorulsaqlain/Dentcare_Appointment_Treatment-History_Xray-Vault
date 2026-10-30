import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { dashboardService, aiService } from '../services/api';
import { StatsCard, LoadingSpinner, DataTable, Badge, Modal } from '../components/common';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiUsers, FiCalendar, FiActivity, FiUserPlus, FiPlus, FiCpu, FiSend, FiImage } from 'react-icons/fi';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  PointElement,
  LineElement
} from 'chart.js';
import { Bar, Doughnut } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  PointElement,
  LineElement
);

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState(null);
  const [recentAppointments, setRecentAppointments] = useState([]);
  const [treatmentData, setTreatmentData] = useState({
    labels: ['May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct'],
    datasets: [{
      label: 'Treatments',
      data: [5, 8, 6, 12, 10, 14],
      backgroundColor: '#287D78',
      borderRadius: 6
    }]
  });
  const [statusData, setStatusData] = useState({
    labels: ['Scheduled', 'Confirmed', 'Completed', 'Cancelled'],
    datasets: [{
      data: [1, 1, 0, 0],
      backgroundColor: ['#287D78', '#14B8A6', '#22C55E', '#EF4444'],
      borderWidth: 0
    }]
  });

  // AI Assistant State
  const [isAiModalOpen, setIsAiModalOpen] = useState(false);
  const [symptomsInput, setSymptomsInput] = useState('');
  const [teethInput, setTeethInput] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState(null);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const results = await Promise.allSettled([
        dashboardService.getStats(),
        dashboardService.getRecentAppointments(),
        dashboardService.getTreatmentTrends(),
        dashboardService.getAppointmentsByStatus()
      ]);

      const [statsRes, appointmentsRes, trendsRes, statusRes] = results.map(r => (r.status === 'fulfilled' ? r.value : null));

      if (statsRes) {
        setStats(statsRes.data || statsRes || {});
      }

      if (appointmentsRes) {
        const rawAppts = appointmentsRes.data || appointmentsRes || [];
        setRecentAppointments(Array.isArray(rawAppts) ? rawAppts : []);
      }

      const trendItems = (trendsRes?.data || trendsRes) || [];
      const statusItems = (statusRes?.data || statusRes) || [];

      const monthNames = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

      if (Array.isArray(trendItems) && trendItems.length > 0) {
        setTreatmentData({
          labels: trendItems.map(r => monthNames[r._id?.month] || 'Month'),
          datasets: [{
            label: 'Treatments',
            data: trendItems.map(r => r.count || 0),
            backgroundColor: '#287D78',
            borderRadius: 6
          }]
        });
      }

      if (Array.isArray(statusItems) && statusItems.length > 0) {
        setStatusData({
          labels: statusItems.map(s => s._id || s.status || 'Status'),
          datasets: [{
            data: statusItems.map(s => s.count || 0),
            backgroundColor: ['#287D78', '#14B8A6', '#22C55E', '#EF4444'],
            borderWidth: 0
          }]
        });
      }
    } catch (error) {
      console.error('Dashboard load notice:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleRunAiAnalysis = async (e) => {
    e.preventDefault();
    if (!symptomsInput.trim()) {
      toast.error('Please describe patient symptoms');
      return;
    }
    setAiLoading(true);
    try {
      const res = await aiService.analyzeSymptoms({
        symptoms: symptomsInput,
        teethNumbers: teethInput,
        patientAge: 32
      });
      setAiResult(res.data);
      toast.success('Clinical analysis ready!');
    } catch (err) {
      toast.error('AI diagnosis analysis failed');
    } finally {
      setAiLoading(false);
    }
  };

  const columns = [
    {
      key: 'patient',
      header: 'Patient',
      render: (val, row) => {
        const p = val || row?.patient;
        return p && p.firstName ? `${p.firstName} ${p.lastName || ''}`.trim() : 'N/A';
      }
    },
    {
      key: 'dentist',
      header: 'Dentist',
      render: (val, row) => {
        const d = val || row?.dentist;
        return d && d.name ? d.name : 'N/A';
      }
    },
    {
      key: 'date',
      header: 'Date',
      render: (val, row) => {
        const rawDate = val || row?.date;
        if (!rawDate) return 'N/A';
        try {
          const d = new Date(rawDate);
          return isNaN(d.getTime()) ? 'N/A' : format(d, 'MMM dd, yyyy');
        } catch {
          return 'N/A';
        }
      }
    },
    { key: 'startTime', header: 'Time' },
    { key: 'type', header: 'Type', render: (val) => <span className="capitalize">{val || 'N/A'}</span> },
    { key: 'status', header: 'Status', render: (val, row) => <Badge status={val || row?.status || 'scheduled'} /> },
  ];

  if (loading) {
    return <div className="flex justify-center items-center h-full min-h-[60vh]"><LoadingSpinner size="lg" /></div>;
  }

  return (
    <div className="p-6">
      <div className="mb-8 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dental-deep">Welcome back, {user?.name}</h1>
          <p className="text-gray-500 text-sm mt-1">{format(new Date(), 'EEEE, MMMM do, yyyy')} — "A healthy smile reflects a healthy life."</p>
        </div>
        <button
          onClick={() => { setAiResult(null); setIsAiModalOpen(true); }}
          className="inline-flex items-center gap-2 bg-gradient-to-r from-dental-dark to-dental-accent hover:from-dental-deep hover:to-dental-dark text-white font-medium px-4 py-2.5 rounded-xl shadow-sm transition-all"
        >
          <FiCpu className="text-lg" />
          <span>Gemini AI Clinical Assistant</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <StatsCard title="Total Patients" value={stats?.totalPatients || 0} icon={FiUsers} color="text-dental-accent" />
        <StatsCard title="Today's Appointments" value={stats?.totalAppointmentsToday || 0} icon={FiCalendar} color="text-dental-dark" />
        <StatsCard title="Total Treatments" value={stats?.totalTreatments || 0} icon={FiActivity} color="text-emerald-500" />
        <StatsCard title="X-Ray Archive" value={stats?.totalXRays || 0} icon={FiImage} color="text-amber-500" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-semibold text-dental-deep mb-4">Monthly Treatment Trends</h3>
          <div className="h-64">
            <Bar data={treatmentData} options={{ maintainAspectRatio: false, responsive: true }} />
          </div>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-semibold text-dental-deep mb-4">Appointments Status</h3>
          <div className="h-64 flex justify-center">
            <Doughnut data={statusData} options={{ maintainAspectRatio: false, responsive: true }} />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-3 bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg font-semibold text-dental-deep">Recent Appointments</h3>
            <button onClick={() => navigate('/appointments')} className="text-sm text-dental-accent hover:text-dental-dark font-medium">View All</button>
          </div>
          <DataTable columns={columns} data={recentAppointments} />
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-semibold text-dental-deep mb-4">Quick Actions</h3>
          <div className="space-y-3">
            <button onClick={() => navigate('/patients')} className="w-full flex items-center p-3 rounded-lg border border-gray-200 hover:border-dental-mint hover:bg-dental-mint/20 transition-colors">
              <div className="bg-dental-mint text-dental-dark p-2 rounded-lg mr-3"><FiUserPlus /></div>
              <span className="font-medium text-gray-700">New Patient</span>
            </button>
            <button onClick={() => navigate('/appointments')} className="w-full flex items-center p-3 rounded-lg border border-gray-200 hover:border-dental-accent hover:bg-dental-porcelain transition-colors">
              <div className="bg-dental-porcelain text-dental-accent p-2 rounded-lg mr-3"><FiCalendar /></div>
              <span className="font-medium text-gray-700">Book Appointment</span>
            </button>
            <button onClick={() => navigate('/treatments')} className="w-full flex items-center p-3 rounded-lg border border-gray-200 hover:border-amber-300 hover:bg-amber-50 transition-colors">
              <div className="bg-amber-100 text-amber-600 p-2 rounded-lg mr-3"><FiPlus /></div>
              <span className="font-medium text-gray-700">Add Treatment</span>
            </button>
            <button onClick={() => { setAiResult(null); setIsAiModalOpen(true); }} className="w-full flex items-center p-3 rounded-lg border border-dental-accent/20 bg-dental-porcelain/50 hover:bg-dental-porcelain transition-colors">
              <div className="bg-gradient-to-tr from-dental-dark to-dental-accent text-white p-2 rounded-lg mr-3"><FiCpu /></div>
              <span className="font-medium text-dental-deep">AI Clinical Triage</span>
            </button>
          </div>
        </div>
      </div>

      {/* AI Assistant Modal */}
      <Modal
        isOpen={isAiModalOpen}
        onClose={() => setIsAiModalOpen(false)}
        title="🤖 DentCare Gemini AI Clinical Assistant"
        size="lg"
      >
        <form onSubmit={handleRunAiAnalysis} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Patient Symptoms & Clinical Notes
            </label>
            <textarea
              rows="3"
              value={symptomsInput}
              onChange={(e) => setSymptomsInput(e.target.value)}
              placeholder="e.g. Throbbing pain on upper right molar aggravated by cold liquids, lingering for 10 minutes..."
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-dental-accent focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Teeth # (Optional)</label>
              <input
                type="text"
                value={teethInput}
                onChange={(e) => setTeethInput(e.target.value)}
                placeholder="e.g. 14, 15, or Upper Right"
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-dental-accent focus:outline-none"
              />
            </div>
            <div className="flex items-end">
              <button
                type="button"
                onClick={() => setSymptomsInput('Severe throbbing pain in lower left molar keeping patient awake at night with lingering cold sensitivity')}
                className="text-xs text-dental-accent hover:text-dental-dark underline pb-2"
              >
                Insert Pulpitis Sample
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={aiLoading}
            className="w-full bg-gradient-to-r from-dental-dark to-dental-accent text-white py-2.5 rounded-lg font-medium text-sm hover:from-dental-deep hover:to-dental-dark transition flex items-center justify-center gap-2"
          >
            {aiLoading ? <LoadingSpinner size="sm" /> : <><FiCpu /> Run Clinical Diagnostic Analysis</>}
          </button>
        </form>

        {aiResult && (
          <div className="mt-6 pt-5 border-t border-slate-200 space-y-4 text-sm animate-fade-in">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-800">Diagnostic Urgency:</span>
              <span className={`px-2.5 py-1 rounded-full text-xs font-semibold uppercase ${
                aiResult.urgencyLevel === 'high' ? 'bg-red-100 text-red-700' :
                aiResult.urgencyLevel === 'moderate' ? 'bg-amber-100 text-amber-700' : 'bg-green-100 text-green-700'
              }`}>
                {aiResult.urgencyLevel || 'Standard'}
              </span>
            </div>

            <div>
              <p className="font-medium text-slate-700 mb-1">Differential Diagnosis:</p>
              <ul className="list-disc pl-5 text-slate-600 space-y-1">
                {aiResult.differentialDiagnosis?.map((d, idx) => (
                  <li key={idx}>{d}</li>
                ))}
              </ul>
            </div>

            <div>
              <p className="font-medium text-slate-700 mb-1">Recommended Procedures:</p>
              <ul className="list-disc pl-5 text-slate-600 space-y-1">
                {aiResult.recommendedProcedures?.map((p, idx) => (
                  <li key={idx}>{p}</li>
                ))}
              </ul>
            </div>

            {aiResult.suggestedMedications && (
              <div>
                <p className="font-medium text-slate-700 mb-1">Suggested Medications:</p>
                <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200 space-y-1 text-xs">
                  {aiResult.suggestedMedications.map((m, idx) => (
                    <div key={idx} className="flex justify-between font-mono">
                      <span className="font-semibold text-slate-800">{m.name}:</span>
                      <span className="text-slate-600">{m.dosage} ({m.duration})</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
