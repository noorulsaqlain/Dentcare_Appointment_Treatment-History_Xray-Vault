import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { 
  FiHome, 
  FiUsers, 
  FiCalendar, 
  FiActivity, 
  FiImage, 
  FiSettings, 
  FiLogOut,
  FiShield
} from 'react-icons/fi';

const Sidebar = ({ isOpen, toggleSidebar }) => {
  const { user, logout } = useAuth();

  const navLinks = [
    { name: 'Dashboard', path: '/dashboard', icon: FiHome, roles: ['admin', 'dentist', 'receptionist', 'patient'] },
    { name: 'Patients', path: '/patients', icon: FiUsers, roles: ['admin', 'dentist', 'receptionist'] },
    { name: 'Appointments', path: '/appointments', icon: FiCalendar, roles: ['admin', 'dentist', 'receptionist', 'patient'] },
    { name: 'Treatments', path: '/treatments', icon: FiActivity, roles: ['admin', 'dentist'] },
    { name: 'X-Ray Vault', path: '/xray-vault', icon: FiImage, roles: ['admin', 'dentist'] },
    { name: 'Admin Panel', path: '/admin', icon: FiSettings, roles: ['admin'] },
  ];

  const filteredLinks = navLinks.filter(link => link.roles.includes(user?.role));

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-40 lg:hidden"
          onClick={toggleSidebar}
        />
      )}

      {/* Sidebar */}
      <aside 
        className={`fixed top-0 left-0 h-full w-64 bg-[#123C43] text-white z-50 transform transition-transform duration-300 ease-in-out flex flex-col border-r border-[#184F4C] shadow-xl ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Brand */}
        <div className="h-20 flex items-center px-6 border-b border-[#184F4C] gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#287D78] flex items-center justify-center text-xl shadow-inner">
            🦷
          </div>
          <div>
            <span className="text-xl font-bold tracking-tight text-[#F7FAF9] block">
              DentCare
            </span>
            <span className="text-xs text-[#94CFCE] font-medium tracking-wide">
              Dental Clinic & Vault
            </span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-6 px-3 space-y-1.5 overflow-y-auto scrollbar-thin">
          <div className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-wider text-[#8AC1BC]">
            Core Modules
          </div>
          {filteredLinks.map((link) => {
            const Icon = link.icon;
            return (
              <NavLink
                key={link.name}
                to={link.path}
                className={({ isActive }) => 
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-xl transition-all font-medium text-sm ${
                    isActive 
                      ? 'bg-[#287D78] text-white shadow-md shadow-[#0C2A2F]/30 font-semibold' 
                      : 'text-[#C2E5DE] hover:bg-[#184F4C] hover:text-white'
                  }`
                }
              >
                <Icon size={18} />
                <span>{link.name}</span>
              </NavLink>
            );
          })}
        </nav>

        {/* User Info & Logout */}
        <div className="p-4 border-t border-[#184F4C] bg-[#0E3238]/60">
          <div className="flex items-center gap-3 mb-3 px-1">
            <div className="w-10 h-10 rounded-full bg-[#287D78] text-white flex items-center justify-center font-bold text-sm shadow">
              {user?.name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-[#F7FAF9] truncate">{user?.name}</p>
              <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-[#184F4C] text-[#C2E5DE] capitalize">
                {user?.role}
              </span>
            </div>
          </div>
          <button
            onClick={logout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 text-xs font-semibold text-rose-300 hover:text-white hover:bg-rose-600/30 rounded-lg transition-colors"
          >
            <FiLogOut size={14} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
