import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { toast } from 'react-hot-toast';
import { FiEye, FiEyeOff, FiCheck, FiShield } from 'react-icons/fi';

export default function Register() {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    phone: '',
    password: '',
    confirmPassword: '',
    role: 'patient'
  });
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { user, register } = useAuth();

  useEffect(() => {
    if (user) {
      navigate('/dashboard');
    }
  }, [user, navigate]);

  const getPasswordStrength = (pass) => {
    let strength = 0;
    if (pass.length > 5) strength += 1;
    if (pass.length > 7) strength += 1;
    if (/[A-Z]/.test(pass)) strength += 1;
    if (/[0-9]/.test(pass)) strength += 1;
    if (/[^A-Za-z0-9]/.test(pass)) strength += 1;
    
    if (strength === 0) return { label: '', color: 'bg-slate-200', width: 'w-0' };
    if (strength < 3) return { label: 'Weak', color: 'bg-rose-500', width: 'w-1/3' };
    if (strength < 5) return { label: 'Medium', color: 'bg-amber-500', width: 'w-2/3' };
    return { label: 'Strong', color: 'bg-emerald-500', width: 'w-full' };
  };

  const strength = getPasswordStrength(formData.password);

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.password !== formData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }
    if (formData.password.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }
    
    setLoading(true);
    try {
      await register(formData.name, formData.email, formData.password, formData.role);
      toast.success('Registration successful! Welcome to DentCare.');
      navigate('/dashboard');
    } catch (error) {
      const msg = error.response?.data?.error || error.message || 'Registration failed';
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-[#F7FAF9]">
      {/* Left Panel */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-gradient-to-br from-[#123C43] to-[#0E2E34] text-white p-14 fixed h-full overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-[#287D78]/20 blur-3xl pointer-events-none" />
        <div className="absolute -left-24 -bottom-24 w-96 h-96 rounded-full bg-[#E5F4F1]/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-[#287D78] flex items-center justify-center text-2xl shadow-lg">
            🦷
          </div>
          <div>
            <span className="text-2xl font-bold tracking-tight text-[#F7FAF9]">DentCare</span>
            <span className="block text-xs uppercase tracking-wider text-[#94CFCE] font-semibold">Clinical Suite</span>
          </div>
        </div>

        <div className="relative z-10 max-w-md my-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#184F4C] border border-[#287D78]/40 text-[#C2E5DE] text-xs font-semibold mb-6">
            <FiShield className="text-[#8AC1BC]" />
            <span>Digital Dental Architecture</span>
          </div>
          <h1 className="text-4xl font-extrabold text-[#F7FAF9] leading-tight mb-4">
            Join the Modern Dental Network.
          </h1>
          <p className="text-base text-[#C2E5DE] leading-relaxed mb-8">
            Create an account to manage appointments, examine treatment timelines, and access high-definition dental imaging safely.
          </p>

          <div className="space-y-3 text-sm text-[#E5F4F1]">
            <div className="flex items-center gap-3 bg-[#184F4C]/40 p-3 rounded-xl border border-[#287D78]/20">
              <span className="w-6 h-6 rounded-full bg-[#287D78] flex items-center justify-center text-xs font-bold text-white">✓</span>
              <span>Patient self-service portal & digital history</span>
            </div>
            <div className="flex items-center gap-3 bg-[#184F4C]/40 p-3 rounded-xl border border-[#287D78]/20">
              <span className="w-6 h-6 rounded-full bg-[#287D78] flex items-center justify-center text-xs font-bold text-white">✓</span>
              <span>Real-time appointment availability</span>
            </div>
            <div className="flex items-center gap-3 bg-[#184F4C]/40 p-3 rounded-xl border border-[#287D78]/20">
              <span className="w-6 h-6 rounded-full bg-[#287D78] flex items-center justify-center text-xs font-bold text-white">✓</span>
              <span>Encrypted diagnostic vault access</span>
            </div>
          </div>
        </div>

        <div className="relative z-10 text-xs text-[#8AC1BC] border-t border-[#184F4C] pt-6">
          PTUT-PRJ-060 • Enterprise Dental Information System
        </div>
      </div>

      {/* Right Panel */}
      <div className="flex flex-1 flex-col justify-center px-6 py-12 sm:px-10 lg:px-16 xl:px-24 bg-white lg:ml-[50%]">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8">
            <h2 className="text-3xl font-extrabold text-[#123C43] tracking-tight">Create an account</h2>
            <p className="mt-2 text-sm text-slate-600">
              Already registered?{' '}
              <Link to="/login" className="font-semibold text-[#287D78] hover:text-[#123C43] transition-colors underline decoration-2 underline-offset-4">
                Sign in
              </Link>
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="name" className="block text-sm font-semibold text-slate-700 mb-1">Full Name</label>
              <input
                id="name"
                name="name"
                type="text"
                required
                value={formData.name}
                onChange={handleChange}
                className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                placeholder="Dr. Sarah Johnson or John Doe"
              />
            </div>

            <div>
              <label htmlFor="email" className="block text-sm font-semibold text-slate-700 mb-1">Email Address</label>
              <input
                id="email"
                name="email"
                type="email"
                required
                value={formData.email}
                onChange={handleChange}
                className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                placeholder="user@example.com"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="phone" className="block text-sm font-semibold text-slate-700 mb-1">Phone</label>
                <input
                  id="phone"
                  name="phone"
                  type="tel"
                  required
                  value={formData.phone}
                  onChange={handleChange}
                  className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                  placeholder="+1 (555) 000-0000"
                />
              </div>

              <div>
                <label htmlFor="role" className="block text-sm font-semibold text-slate-700 mb-1">Account Role</label>
                <select
                  id="role"
                  name="role"
                  value={formData.role}
                  onChange={handleChange}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-slate-800 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-white"
                >
                  <option value="patient">Patient</option>
                  <option value="dentist">Dentist</option>
                  <option value="receptionist">Receptionist</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-semibold text-slate-700 mb-1">Password</label>
              <div className="relative">
                <input
                  id="password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={formData.password}
                  onChange={handleChange}
                  className="w-full rounded-xl border border-slate-300 px-4 py-2.5 pr-11 text-slate-800 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                  placeholder="At least 6 characters"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-slate-400 hover:text-slate-600"
                >
                  {showPassword ? <FiEyeOff className="h-4 w-4" /> : <FiEye className="h-4 w-4" />}
                </button>
              </div>

              {formData.password && (
                <div className="mt-2">
                  <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                    <div className={`h-full ${strength.color} ${strength.width} transition-all duration-300`}></div>
                  </div>
                  <span className="text-xs text-slate-500 mt-1 block">Strength: {strength.label}</span>
                </div>
              )}
            </div>

            <div>
              <label htmlFor="confirmPassword" className="block text-sm font-semibold text-slate-700 mb-1">Confirm Password</label>
              <input
                id="confirmPassword"
                name="confirmPassword"
                type="password"
                required
                value={formData.confirmPassword}
                onChange={handleChange}
                className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-slate-800 focus:ring-2 focus:ring-[#287D78] focus:border-[#287D78] outline-none transition text-sm bg-[#F7FAF9]/40"
                placeholder="Confirm password"
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={loading}
                className="w-full flex justify-center items-center py-3.5 px-4 rounded-xl text-sm font-semibold text-white bg-[#287D78] hover:bg-[#123C43] shadow-md shadow-[#287D78]/25 transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
              >
                {loading ? 'Creating Account...' : 'Complete Registration'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
