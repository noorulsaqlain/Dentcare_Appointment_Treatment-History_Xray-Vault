import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { Activity, CalendarDays, CalendarHeart, CreditCard, House, Image, LogOut, PanelLeftClose, PanelLeftOpen, ScrollText, ShieldCheck, Sparkles, Stethoscope, UserRound, UsersRound, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Avatar } from '../components/common';

const iconSize = 19;
const menus = {
  administrator: [
    ['Dashboard', '/dashboard', House], ['Patients', '/patients', UsersRound], ['Appointments', '/appointments', CalendarDays], ['Treatments', '/treatments', Activity], ['X-Ray Vault', '/xray-vault', Image], ['Billing', '/billing', CreditCard], ['AI Assistant', '/ai-assistant', Sparkles], ['Users', '/admin', ShieldCheck], ['Audit Log', '/audit-log', ScrollText],
  ],
  dentist: [
    ['Dashboard', '/dashboard', House], ['Patients', '/patients', UsersRound], ['Appointments', '/appointments', CalendarDays], ['Treatments', '/treatments', Activity], ['X-Ray Vault', '/xray-vault', Image], ['AI Assistant', '/ai-assistant', Sparkles],
  ],
  receptionist: [
    ['Dashboard', '/dashboard', House], ['Patients', '/patients', UsersRound], ['Appointments', '/appointments', CalendarDays], ['Billing', '/billing', CreditCard], ['Treatments', '/treatments', Activity],
  ],
  patient: [
    ['Dashboard', '/dashboard', House], ['My Appointments', '/my-appointments', CalendarHeart], ['My Treatments', '/my-treatments', Stethoscope], ['My X-Rays', '/my-xrays', Image], ['My Invoices', '/my-invoices', CreditCard],
  ],
};

const displayRole = (role) => role === 'administrator' ? 'Admin' : role === 'dentist' ? 'Doctor' : role ? role.charAt(0).toUpperCase() + role.slice(1) : 'Patient';

export default function Sidebar({ isOpen, onClose, collapsed, onCollapse }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const role = user?.role === 'admin' ? 'administrator' : user?.role || 'patient';
  const links = menus[role] || menus.patient;
  const name = user?.name || user?.email || 'DentCare user';

  return <>
    {isOpen && <button type="button" className="fixed inset-0 z-40 bg-dental-deep/55 backdrop-blur-sm lg:hidden" onClick={onClose} aria-label="Close navigation" />}
    <aside className={`fixed inset-y-0 left-0 z-50 flex w-[288px] flex-col bg-dental-deep text-white shadow-2xl transition-all duration-200 ${collapsed ? 'lg:w-[88px]' : 'lg:w-72'} ${isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`} aria-label="Primary navigation">
      <div className={`flex h-[76px] shrink-0 items-center border-b border-white/10 px-5 ${collapsed ? 'lg:justify-center lg:px-2' : ''}`}>
        <NavLink to="/dashboard" onClick={onClose} className="flex min-w-0 items-center gap-3" aria-label="DentCare dashboard">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-dental-accent text-white shadow-lg shadow-black/15"><Stethoscope size={23} strokeWidth={1.9} /></span>
          <span className={collapsed ? 'lg:hidden' : ''}><span className="block text-lg font-bold tracking-tight">DentCare</span><span className="block text-[11px] text-teal-100/65">Practice workspace</span></span>
        </NavLink>
        <button onClick={onClose} className="ml-auto flex h-10 w-10 items-center justify-center rounded-xl text-teal-50/80 hover:bg-white/10 lg:hidden" aria-label="Close menu"><X size={20} /></button>
        <button onClick={onCollapse} className="ml-auto hidden h-10 w-10 items-center justify-center rounded-xl text-teal-50/80 hover:bg-white/10 lg:flex" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>{collapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}</button>
      </div>
      <div className={`px-5 pb-2 pt-6 ${collapsed ? 'lg:hidden' : ''}`}><p className="text-[11px] font-semibold uppercase tracking-[.15em] text-teal-100/55">Workspace</p></div>
      <nav className={`scrollbar-thin flex-1 space-y-1 overflow-y-auto px-3 pb-5 ${collapsed ? 'lg:px-2' : ''}`}>
        {links.map(([label, path, Icon]) => <NavLink key={path} to={path} end={path === '/dashboard'} onClick={onClose} title={collapsed ? label : undefined} className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-link-active' : ''} ${collapsed ? 'lg:justify-center lg:px-0' : ''}`}>
          <Icon size={iconSize} strokeWidth={1.8} className="shrink-0" /><span className={collapsed ? 'lg:hidden' : ''}>{label}</span>
        </NavLink>)}
        <NavLink to="/profile" onClick={onClose} title={collapsed ? 'Profile' : undefined} className={({ isActive }) => `sidebar-link ${location.pathname === '/profile' || isActive ? 'sidebar-link-active' : ''} ${collapsed ? 'lg:justify-center lg:px-0' : ''}`}><UserRound size={iconSize} strokeWidth={1.8} /><span className={collapsed ? 'lg:hidden' : ''}>Profile</span></NavLink>
      </nav>
      <div className={`border-t border-white/10 p-4 ${collapsed ? 'lg:px-2' : ''}`}>
        <div className={`flex min-w-0 items-center gap-3 rounded-xl bg-white/[.07] p-3 ${collapsed ? 'lg:justify-center lg:p-2' : ''}`}>
          <Avatar name={name} src={user?.avatar} size="md" shape="rounded-full" className="bg-teal-100/15 text-sm text-teal-50" />
          <div className={`min-w-0 flex-1 ${collapsed ? 'lg:hidden' : ''}`}><p className="truncate text-sm font-semibold text-white">{name}</p><p className="mt-0.5 truncate text-xs text-teal-100/65">{displayRole(role)}</p></div>
          <button onClick={logout} title="Sign out" aria-label="Sign out" className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-teal-50/75 transition hover:bg-rose-500/20 hover:text-rose-100 ${collapsed ? 'lg:hidden' : ''}`}><LogOut size={18} /></button>
        </div>
        {collapsed && <button onClick={logout} title="Sign out" aria-label="Sign out" className="mt-2 hidden h-10 w-full items-center justify-center rounded-xl text-teal-50/75 hover:bg-rose-500/20 hover:text-rose-100 lg:flex"><LogOut size={18} /></button>}
      </div>
    </aside>
  </>;
}
