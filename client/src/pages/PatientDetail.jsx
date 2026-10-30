import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { patientService, xrayService } from '../services/api';
import { LoadingSpinner, Badge, Modal } from '../components/common';
import { format, differenceInYears } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiArrowLeft, FiEdit2, FiPhone, FiMail, FiMapPin, FiAlertCircle, FiDroplet } from 'react-icons/fi';

export default function PatientDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [patient, setPatient] = useState(null);
  const [history, setHistory] = useState({ treatments: [], appointments: [] });
  const [xrays, setXrays] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('treatments');
  const [selectedXray, setSelectedXray] = useState(null);
  const [isXrayModalOpen, setIsXrayModalOpen] = useState(false);

  useEffect(() => {
    fetchData();
  }, [id]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [patientData, historyData, xrayData] = await Promise.all([
        patientService.getById(id),
        patientService.getHistory(id),
        xrayService.getByPatient(id)
      ]);
      setPatient(patientData.data || patientData);
      setHistory(historyData.data || historyData || { treatments: [], appointments: [] });
      setXrays(xrayData.data || xrayData || []);
    } catch (error) {
      toast.error('Failed to load patient details');
      navigate('/patients');
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="flex justify-center items-center min-h-[60vh]"><LoadingSpinner size="lg" /></div>;
  if (!patient) return <div>Patient not found</div>;

  const age = patient.dateOfBirth ? differenceInYears(new Date(), new Date(patient.dateOfBirth)) : 'N/A';

  return (
    <div className="p-6">
      <div className="mb-6 flex justify-between items-center">
        <button onClick={() => navigate('/patients')} className="flex items-center text-gray-500 hover:text-gray-700">
          <FiArrowLeft className="mr-2" /> Back to Patients
        </button>
        <button className="bg-teal-50 text-teal-600 hover:bg-teal-100 px-4 py-2 rounded-lg flex items-center transition">
          <FiEdit2 className="mr-2" /> Edit Patient
        </button>
      </div>

      {/* Patient Info Card */}
      <div className="bg-white rounded-2xl shadow-xs border border-slate-100 p-6 mb-8">
        <div className="flex flex-col md:flex-row items-start md:items-center gap-6">
          <div className="h-20 w-20 rounded-2xl bg-[#E5F4F1] flex items-center justify-center text-[#123C43] text-2xl font-bold flex-shrink-0 border border-[#C2E5DE] shadow-xs">
            {patient.firstName[0]}{patient.lastName[0]}
          </div>
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-3xl font-extrabold text-[#123C43]">{patient.firstName} {patient.lastName}</h1>
              {patient.patientNumber && (
                <span className="font-mono text-xs font-bold px-2.5 py-1 rounded-lg bg-[#E5F4F1] text-[#123C43] border border-[#C2E5DE]">
                  {patient.patientNumber}
                </span>
              )}
            </div>
            <div className="mt-2 flex flex-wrap gap-4 text-sm text-slate-600">
              <span className="flex items-center"><FiPhone className="mr-1.5 text-[#287D78]" /> {patient.phone}</span>
              {patient.email && <span className="flex items-center"><FiMail className="mr-1.5 text-[#287D78]" /> {patient.email}</span>}
              <span className="flex items-center capitalize"><FiDroplet className="mr-1.5 text-rose-500" /> Blood Group: {patient.bloodGroup || 'N/A'} • {patient.gender} • Age: {age}</span>
            </div>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-6 pt-6 border-t border-slate-100">
           <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2 flex items-center"><FiMapPin className="mr-1.5 text-[#287D78]" /> Residential Address</h4>
            <p className="text-sm text-slate-600">
              {patient.address?.street || 'Not specified'}<br/>
              {patient.address?.city ? `${patient.address.city}, ` : ''}{patient.address?.state} {patient.address?.zipCode}
            </p>
          </div>
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2 flex items-center"><FiAlertCircle className="mr-1.5 text-rose-500" /> Allergies & Alerts</h4>
            <div className="flex flex-wrap gap-2">
              {patient.allergies?.length > 0 ? (
                patient.allergies.map((a, i) => <span key={i} className="bg-rose-50 text-rose-700 text-xs px-2.5 py-1 rounded-lg border border-rose-200 font-medium">{a}</span>)
              ) : (
                <span className="text-sm text-slate-400">None reported</span>
              )}
            </div>
          </div>
          <div>
             <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2">Emergency Contact</h4>
             <p className="text-sm text-slate-600">
               {patient.emergencyContact?.name || 'None listed'} {patient.emergencyContact?.relation ? `(${patient.emergencyContact.relation})` : ''}<br/>
               <span className="font-semibold text-slate-800">{patient.emergencyContact?.phone || ''}</span>
             </p>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="mb-6 border-b border-slate-200">
        <nav className="-mb-px flex space-x-8">
          {['treatments', 'appointments', 'xrays'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`${
                activeTab === tab
                  ? 'border-[#287D78] text-[#123C43] font-bold'
                  : 'border-transparent text-slate-500 hover:text-slate-800 hover:border-slate-300'
              } whitespace-nowrap py-3.5 px-1 border-b-2 font-medium text-sm capitalize transition-colors`}
            >
              {tab === 'xrays' ? 'X-Ray Vault Scans' : `${tab} Record`}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        {activeTab === 'treatments' && (
          <div>
            <div className="flex justify-between items-center mb-4">
               <h3 className="text-lg font-semibold text-gray-900">Treatment History</h3>
            </div>
            {history.treatments.length > 0 ? (
              <div className="space-y-4">
                {history.treatments.map(t => (
                  <div key={t._id} className="border border-gray-100 rounded-lg p-4 hover:shadow-md transition">
                    <div className="flex justify-between">
                      <h4 className="font-semibold text-lg">{t.procedure}</h4>
                      <Badge status={t.status} />
                    </div>
                    <p className="text-sm text-gray-500 mt-1">{format(new Date(t.createdAt), 'MMMM dd, yyyy')} • Dr. {t.dentist?.name}</p>
                    <p className="mt-2 text-gray-700">{t.diagnosis}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-gray-500 text-center py-8">No treatments found.</p>
            )}
          </div>
        )}

        {activeTab === 'appointments' && (
          <div>
             <h3 className="text-lg font-semibold text-gray-900 mb-4">Appointments</h3>
             {history.appointments.length > 0 ? (
               <div className="overflow-x-auto">
                 <table className="min-w-full divide-y divide-gray-200">
                   <thead>
                     <tr>
                       <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                       <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Time</th>
                       <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Type</th>
                       <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                     </tr>
                   </thead>
                   <tbody className="bg-white divide-y divide-gray-200">
                     {history.appointments.map(a => (
                       <tr key={a._id}>
                         <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{format(new Date(a.date), 'MMM dd, yyyy')}</td>
                         <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{a.time}</td>
                         <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{a.type}</td>
                         <td className="px-6 py-4 whitespace-nowrap"><Badge status={a.status} /></td>
                       </tr>
                     ))}
                   </tbody>
                 </table>
               </div>
             ) : (
               <p className="text-gray-500 text-center py-8">No appointments found.</p>
             )}
          </div>
        )}

        {activeTab === 'xrays' && (
          <div>
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-semibold text-gray-900">X-Ray Images</h3>
              <button onClick={() => navigate('/xrays')} className="text-sm text-sky-600 hover:text-sky-700">Upload New</button>
            </div>
            {xrays.length > 0 ? (
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                {xrays.map(xray => (
                  <div key={xray._id} className="cursor-pointer group rounded-lg overflow-hidden border border-gray-200" onClick={() => { setSelectedXray(xray); setIsXrayModalOpen(true); }}>
                    <div className="aspect-w-4 aspect-h-3 bg-gray-100">
                       <img src={xray.imageUrl?.startsWith('http') ? xray.imageUrl : `http://localhost:5000${xray.imageUrl?.startsWith('/') ? '' : '/'}${xray.imageUrl}`} alt="X-Ray" className="object-cover w-full h-48 group-hover:opacity-75 transition" />
                    </div>
                    <div className="p-3">
                      <p className="font-medium text-sm text-gray-900 capitalize">{xray.type}</p>
                      <p className="text-xs text-gray-500">{format(new Date(xray.takenDate || xray.createdAt), 'MMM dd, yyyy')}</p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-gray-500 text-center py-8">No x-rays found for this patient.</p>
            )}
          </div>
        )}
      </div>

      <Modal isOpen={isXrayModalOpen} onClose={() => setIsXrayModalOpen(false)} title="X-Ray Image" size="xl">
        {selectedXray && (
          <div>
            <img src={selectedXray.imageUrl?.startsWith('http') ? selectedXray.imageUrl : `http://localhost:5000${selectedXray.imageUrl?.startsWith('/') ? '' : '/'}${selectedXray.imageUrl}`} alt="Full X-Ray" className="w-full h-auto max-h-[70vh] object-contain rounded bg-black" />
            <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
              <div><span className="font-semibold">Type:</span> <span className="capitalize">{selectedXray.type}</span></div>
              <div><span className="font-semibold">Date Taken:</span> {format(new Date(selectedXray.takenDate || selectedXray.createdAt), 'MMM dd, yyyy')}</div>
              <div className="col-span-2"><span className="font-semibold">Findings:</span> {selectedXray.findings || 'None recorded'}</div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
