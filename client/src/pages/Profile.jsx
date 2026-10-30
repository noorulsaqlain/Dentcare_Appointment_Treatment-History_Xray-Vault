import React, { useState, useEffect } from 'react';
import { authService } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { toast } from 'react-hot-toast';
import { FiUser, FiLock, FiSave } from 'react-icons/fi';

export default function Profile() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: '', phone: '', specialization: ''
  });
  
  useEffect(() => {
    if (user) {
      setFormData({
        name: user.name || '',
        phone: user.phone || '',
        specialization: user.specialization || ''
      });
    }
  }, [user]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await authService.updateProfile(formData);
      toast.success('Profile updated successfully');
      // In a real app, you might want to refresh the user context here
    } catch (error) {
      toast.error('Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-[#123C43]">Account Profile & Staff Settings</h1>
        <p className="text-sm text-slate-500">Manage your clinical profile and credentials</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {/* Profile Summary Card */}
        <div className="md:col-span-1">
          <div className="bg-white rounded-2xl shadow-xs border border-slate-100 p-6 text-center">
            <div className="h-20 w-20 rounded-2xl bg-gradient-to-br from-[#123C43] to-[#287D78] mx-auto flex items-center justify-center text-white text-2xl font-bold mb-4 shadow-sm">
              {user?.name?.charAt(0)}
            </div>
            <h2 className="text-xl font-bold text-[#123C43]">{user?.name}</h2>
            <p className="text-xs text-slate-500 mb-3">{user?.email}</p>
            <span className="inline-block bg-[#E5F4F1] text-[#123C43] border border-[#C2E5DE] text-xs px-3 py-1 rounded-full uppercase font-bold tracking-wider">
              {user?.role}
            </span>
          </div>
        </div>

        {/* Edit Form */}
        <div className="md:col-span-2 space-y-6">
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <FiUser className="mr-2 text-gray-400" /> Personal Information
            </h3>
            <form onSubmit={handleSaveProfile} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Full Name</label>
                <input type="text" value={formData.name} onChange={(e) => setFormData({...formData, name: e.target.value})} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Email Address</label>
                <input type="email" value={user?.email || ''} disabled className="w-full rounded-lg border border-gray-300 px-4 py-2 bg-gray-50 text-gray-500 cursor-not-allowed" />
                <p className="text-xs text-gray-400 mt-1">Email cannot be changed.</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Phone Number</label>
                <input type="tel" value={formData.phone} onChange={(e) => setFormData({...formData, phone: e.target.value})} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
              </div>
              
              {user?.role === 'dentist' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Specialization</label>
                  <input type="text" value={formData.specialization} onChange={(e) => setFormData({...formData, specialization: e.target.value})} className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" placeholder="e.g. Orthodontist" />
                </div>
              )}

              <div className="pt-4 flex justify-end">
                <button type="submit" disabled={loading} className="bg-[#287D78] hover:bg-[#123C43] text-white px-5 py-2.5 rounded-xl flex items-center font-semibold text-sm transition-colors shadow-sm">
                  <FiSave className="mr-2" /> {loading ? 'Saving...' : 'Save Profile'}
                </button>
              </div>
            </form>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <FiLock className="mr-2 text-gray-400" /> Change Password
            </h3>
            <form className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Current Password</label>
                <input type="password" placeholder="••••••••" className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">New Password</label>
                <input type="password" placeholder="••••••••" className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Confirm New Password</label>
                <input type="password" placeholder="••••••••" className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:ring-2 focus:ring-sky-500 outline-none" />
              </div>
              <div className="pt-4 flex justify-end">
                <button type="button" className="bg-gray-800 hover:bg-gray-900 text-white px-4 py-2 rounded-lg transition">
                  Update Password
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
