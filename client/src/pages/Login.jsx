import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { toast } from 'react-hot-toast';
import { FiEye, FiEyeOff, FiCheckCircle, FiShield, FiCalendar, FiActivity, FiImage } from 'react-icons/fi';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { user, login } = useAuth();

  useEffect(() => {
    if (user) {
      navigate('/dashboard');
    }
  }, [user, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      toast.error('Please enter both email and password');
      return;
    }
    
    setLoading(true);
    try {
      await login(email, password);
      toast.success('Welcome back to DentCare!');
      navigate('/dashboard');
    } catch (error) {
      const msg = error.response?.data?.error || error.message || 'Login failed';
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const fillCredentials = (roleEmail, rolePass) => {
    setEmail(roleEmail);
    setPassword(rolePass);
  };

  return (
    <div className="flex min-h-screen bg-[#F7FAF9]">
      {/* Left Panel - Deep Clinical Teal */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-gradient-to-br from-[#123C43] to-[#0E2E34] text-white p-14 relative overflow-hidden">
        {/* Subtle geometric circles */}
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-[#287D78]/20 blur-3xl pointer-events-none" />
        <div className="absolute -left-24 -bottom-24 w-96 h-96 rounded-full bg-[#E5F4F1]/10 blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-[#287D78] flex items-center justify-center text-2xl shadow-lg shadow-[#0C2A2F]/40">
              🦷
            </div>
            <div>
              <span className="text-2xl font-bold tracking-tight text-[#F7FAF9]">DentCare</span>
              <span className="block text-xs uppercase tracking-wider text-[#94CFCE] font-semibold">Clinical Management & Vault</span>
            </div>
          </div>
        </div>

        <div className="relative z-10 max-w-md my-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#184F4C] border border-[#287D78]/40 text-[#C2E5DE] text-xs font-semibold mb-6">
            <FiShield className="text-[#8AC1BC]" />
            <span>Enterprise EHR & Diagnostic Suite</span>
          </div>
          <h1 className="text-4xl font-extrabold text-[#F7FAF9] leading-tight mb-4">
            Clinical Precision.<br />
            Seamless Patient Care.
          </h1>
          <p className="text-base text-[#C2E5DE] leading-relaxed mb-8">
            Purpose-built dental clinic architecture combining electronic health records, conflict-free scheduling, treatment tracking, and high-definition radiograph storage.
          </p>

          <div className="space-y-4">
            <div className="flex items-start gap-3 bg-[#184F4C]/50 p-3.5 rounded-xl border border-[#287D78]/30">
              <div className="p-2 rounded-lg bg-[#287D78] text-white mt-0.5">
                <FiCalendar size={18} />
              </div>
              <div>
                <h4 className="font-semibold text-sm text-[#F7FAF9]">Intelligent Scheduling</h4>
                <p className="text-xs text-[#94CFCE]">Double-booking prevention with instant conflict detection</p>
              </div>
            </div>

            <div className="flex items-start gap-3 bg-[#184F4C]/50 p-3.5 rounded-xl border border-[#287D78]/30">
              <div className="p-2 rounded-lg bg-[#287D78] text-white mt-0.5">
                <FiActivity size={18} />
              </div>
              <div>
                <h4 className="font-semibold text-sm text-[#F7FAF9]">Treatment History</h4>
                <p className="text-xs text-[#94CFCE]">FDI two-digit tooth notation with full procedure logs</p>
              </div>
            </div>

            <div className="flex items-start gap-3 bg-[#184F4C]/50 p-3.5 rounded-xl border border-[#287D78]/30">
              <div className="p-2 rounded-lg bg-[#287D78] text-white mt-0.5">
                <FiImage size={18} />
              </div>
              <div>
                <h4 className="font-semibold text-sm text-[#F7FAF9]">X-Ray Vault</h4>
                <p className="text-xs text-[#94CFCE]">Cloud-backed radiographic repository with diagnostic findings</p>
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 text-xs text-[#8AC1BC] border-t border-[#184F4C] pt-6 flex justify-between items-center">
          <span>Project Code: PTUT-PRJ-060</span>
          <span>Role-Based Access Control</span>
        </div>
      </div>

      {/* Right Panel - Sign In Form */}
      <div className="flex flex-1 flex-col justify-center px-6 py-12 sm:px-10 lg:px-16 xl:px-24 bg-white">
        <div className="mx-auto w-full max-w-md">
          {/* Mobile Header */}
          <div className="lg:hidden flex items-center gap-3 mb-8">
            <div className="w-10 h-10 rounded-xl bg-[#287D78] flex items-center justify-center text-xl shadow">
              🦷
            </div>
            <div>
              <span className="text-xl font-bold text-[#123C43]">DentCare</span>
              <span className="block text-xs text-slate-500">Dental Clinic Management</span>
            </div>
          </div>

          <div className="mb-8">
            <h2 className="text-3xl font-extrabold text-[#123C43] tracking-tight">Sign in to your account</h2>
            <p className="mt-2 text-sm text-slate-600">
              Enter your clinical credentials to access your portal, or{' '}
              <Link to="/register" className="font-semibold text-[#287D78] hover:text-[#123C43] transition-colors underline decoration-2 underline-offset-4">
                create an account
              </Link>
            </p>
          </div>

          {/* Quick Demo Credentials Banner */}
          <div className="mb-6 p-4 rounded-xl bg-[#E5F4F1] border border-[#C2E5DE]">
            <p className="text-xs font-bold text-[#123C43] uppercase tracking-wide mb-2">⚡ Quick Evaluation Sign-In:</p>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => fillCredentials('admin@dentcare.com', 'Admin@123')}
                className="px-2.5 py-1 text-xs font-semibold bg-white text-[#123C43] border border-[#287D78]/30 rounded-lg shadow-2xs hover:bg-[#287D78] hover:text-white transition-colors"
              >
                Admin
              </button>
              <button
                type="button"
                onClick={() => fillCredentials('dr.sarah@dentcare.com', 'Doctor@123')}
                className="px-2.5 py-1 text-xs font-semibold bg-white text-[#123C43] border border-[#287D78]/30 rounded-lg shadow-2xs hover:bg-[#287D78] hover:text-white transition-colors"
              >
                Dentist
              </button>
              <button
                type="button"
                onClick={() => fillCredentials('reception@dentcare.com', 'Reception@123')}
                className="px-2.5 py-1 text-xs font-semibold bg-white text-[#123C43] border border-[#287D78]/30 rounded-lg shadow-2xs hover:bg-[#287D78] hover:text-white transition-colors"
              >
                Receptionist
              </button>
              <button
                type="button"
                onClick={() => fillCredentials('john.doe@example.com', 'Patient@123')}
                className="px-2.5 py-1 text-xs font-semibold bg-white text-[#123C43] border border-[#287D78]/30 rounded-lg shadow-2xs hover:bg-[#287D78] hover:text-white transition-colors"
              >
                Patient
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label htmlFor="email" className="block text-sm font-semibold text-slate-700 mb-1.5">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                placeholder="name@dentcare.com"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="password" className="block text-sm font-semibold text-slate-700">
                  Password
                </label>
              </div>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-4 py-3 pr-11 text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                  placeholder="••••••••"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-slate-400 hover:text-slate-600"
                >
                  {showPassword ? <FiEyeOff className="h-5 w-5" /> : <FiEye className="h-5 w-5" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between pt-1">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  className="h-4 w-4 rounded border-slate-300 text-[#287D78] focus:ring-[#287D78]"
                />
                <span className="ml-2 text-xs font-medium text-slate-600">Remember on this device</span>
              </label>
            </div>

            <div>
              <button
                type="submit"
                disabled={loading}
                className="w-full flex justify-center items-center py-3.5 px-4 rounded-xl text-sm font-semibold text-white bg-[#287D78] hover:bg-[#123C43] shadow-md shadow-[#287D78]/25 transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
              >
                {loading ? (
                  <div className="flex items-center gap-2">
                    <svg className="animate-spin h-4 w-4 text-white" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    <span>Authenticating...</span>
                  </div>
                ) : (
                  'Sign In to DentCare'
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
