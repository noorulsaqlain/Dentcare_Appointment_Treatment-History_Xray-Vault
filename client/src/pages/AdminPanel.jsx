import React, { useState, useEffect } from 'react';
import { adminService } from '../services/api';
import { DataTable, LoadingSpinner, Badge, Modal } from '../components/common';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { FiShield, FiUser, FiEdit2, FiTrash2 } from 'react-icons/fi';

export default function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [newRole, setNewRole] = useState('');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [usersRes, statsRes] = await Promise.all([
        adminService.getUsers(),
        adminService.getUserStats()
      ]);
      setUsers(usersRes.data || usersRes);
      setStats(statsRes);
    } catch (error) {
      toast.error('Failed to load admin data');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateRole = async () => {
    try {
      await adminService.updateUserRole(selectedUser._id, newRole);
      toast.success('Role updated successfully');
      setIsEditModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error('Failed to update role');
    }
  };

  const handleDeleteUser = async (id) => {
    if (window.confirm('Are you sure you want to delete this user?')) {
      try {
        await adminService.deleteUser(id);
        toast.success('User deleted');
        fetchData();
      } catch (error) {
        toast.error('Failed to delete user');
      }
    }
  };

  const columns = [
    { key: 'name', label: 'Name' },
    { key: 'email', label: 'Email' },
    { key: 'role', label: 'Role', render: (val) => <span className={`px-2 py-1 rounded text-xs font-medium uppercase ${val === 'admin' ? 'bg-purple-100 text-purple-800' : val === 'dentist' ? 'bg-sky-100 text-sky-800' : val === 'receptionist' ? 'bg-amber-100 text-amber-800' : 'bg-gray-100 text-gray-800'}`}>{val}</span> },
    { key: 'createdAt', label: 'Joined', render: (val) => format(new Date(val), 'MMM dd, yyyy') },
    {
      key: 'actions', label: 'Actions', render: (_, row) => (
        <div className="flex space-x-2">
          <button onClick={() => { setSelectedUser(row); setNewRole(row.role); setIsEditModalOpen(true); }} className="p-1 text-teal-600 hover:bg-teal-50 rounded"><FiEdit2 /></button>
          <button onClick={() => handleDeleteUser(row._id)} className="p-1 text-red-600 hover:bg-red-50 rounded"><FiTrash2 /></button>
        </div>
      )
    }
  ];

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-[#123C43] flex items-center">
          <FiShield className="mr-3 text-[#287D78]" /> Admin Portal & User Directory
        </h1>
        <p className="text-sm text-slate-500 mt-1">Multi-role authorization control and active staff management</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <div className="bg-white rounded-xl shadow-xs border border-slate-100 p-6 flex items-center">
          <div className="bg-[#E5F4F1] p-3 rounded-xl text-[#123C43] mr-4"><FiShield className="h-6 w-6" /></div>
          <div><p className="text-sm text-slate-500">Admins</p><h3 className="text-2xl font-bold text-[#123C43]">{stats?.admin || 0}</h3></div>
        </div>
        <div className="bg-white rounded-xl shadow-xs border border-slate-100 p-6 flex items-center">
          <div className="bg-teal-50 p-3 rounded-xl text-[#287D78] mr-4"><FiUser className="h-6 w-6" /></div>
          <div><p className="text-sm text-slate-500">Dentists</p><h3 className="text-2xl font-bold text-[#123C43]">{stats?.dentist || 0}</h3></div>
        </div>
        <div className="bg-white rounded-xl shadow-xs border border-slate-100 p-6 flex items-center">
          <div className="bg-amber-50 p-3 rounded-xl text-amber-600 mr-4"><FiUser className="h-6 w-6" /></div>
          <div><p className="text-sm text-slate-500">Receptionists</p><h3 className="text-2xl font-bold text-[#123C43]">{stats?.receptionist || 0}</h3></div>
        </div>
        <div className="bg-white rounded-xl shadow-xs border border-slate-100 p-6 flex items-center">
          <div className="bg-slate-100 p-3 rounded-xl text-slate-600 mr-4"><FiUser className="h-6 w-6" /></div>
          <div><p className="text-sm text-slate-500">Patients</p><h3 className="text-2xl font-bold text-[#123C43]">{stats?.patient || 0}</h3></div>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-xs border border-slate-100 p-6">
        <h3 className="text-lg font-bold text-[#123C43] mb-4">System User Directory</h3>
        {loading ? (
          <div className="flex justify-center p-8"><LoadingSpinner /></div>
        ) : (
          <DataTable columns={columns} data={users} />
        )}
      </div>

      <Modal isOpen={isEditModalOpen} onClose={() => setIsEditModalOpen(false)} title="Modify User Role">
        <div className="space-y-4">
          <p className="text-sm text-slate-600">Update role for <span className="font-semibold text-slate-900">{selectedUser?.name}</span> ({selectedUser?.email})</p>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5">New Role</label>
            <select value={newRole} onChange={(e) => setNewRole(e.target.value)} className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white text-slate-800 focus:ring-2 focus:ring-[#287D78] outline-none">
              <option value="admin">Admin</option>
              <option value="dentist">Dentist</option>
              <option value="receptionist">Receptionist</option>
              <option value="patient">Patient</option>
            </select>
          </div>
          <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
            <button onClick={() => setIsEditModalOpen(false)} className="px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 rounded-xl">Cancel</button>
            <button onClick={handleUpdateRole} className="bg-[#287D78] hover:bg-[#123C43] text-white px-5 py-2 rounded-xl text-sm font-semibold transition-colors shadow-sm">Save Changes</button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
