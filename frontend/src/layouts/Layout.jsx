import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import Navbar from './Navbar';

export default function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  return (
    <div className="min-h-screen bg-dental-porcelain">
      <Sidebar isOpen={mobileOpen} onClose={() => setMobileOpen(false)} collapsed={collapsed} onCollapse={() => setCollapsed((current) => !current)} />
      <div className={`min-h-screen min-w-0 transition-[margin] duration-200 ${collapsed ? 'lg:ml-[88px]' : 'lg:ml-72'}`}>
        <Navbar onMenu={() => setMobileOpen(true)} />
        <main id="main-content" className="min-h-[calc(100vh-76px)]"><Outlet /></main>
      </div>
    </div>
  );
}
