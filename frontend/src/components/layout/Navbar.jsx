import React from 'react';
import { useLocation, Link } from 'react-router-dom';
import { FiMenu, FiBell, FiUser, FiShield } from 'react-icons/fi';
import { useAuth } from '../../context/AuthContext';

const Navbar = ({ toggleSidebar }) => {
  const location = useLocation();
  const { user } = useAuth();
  const [dropdownOpen, setDropdownOpen] = React.useState(false);

  // Capitalize path for title
  const pathName = location.pathname.split('/')[1] || 'dashboard';
  const title = pathName.charAt(0).toUpperCase() + pathName.slice(1).replace('-', ' ');

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between bg-white px-4 sm:px-6 border-b border-[#E5F4F1] shadow-xs">
      <div className="flex items-center gap-4">
        <button
          onClick={toggleSidebar}
          className="lg:hidden text-slate-500 hover:text-dental-deep hover:bg-dental-mint/30 p-2 rounded-lg transition-colors"
        >
          <FiMenu size={22} />
        </button>
        <div>
          <h1 className="text-xl font-bold text-dental-deep tracking-tight">{title}</h1>
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden sm:flex items-center gap-2 px-3 py-1 bg-dental-mint/60 border border-dental-mint rounded-full text-xs font-semibold text-dental-deep">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          <span>DentCare Vault Online</span>
        </div>

        <button className="relative p-2 text-slate-400 hover:text-dental-deep hover:bg-dental-mint/30 rounded-full transition-colors">
          <FiBell size={19} />
          <span className="absolute top-1 right-1 w-2.5 h-2.5 bg-rose-500 rounded-full border-2 border-white"></span>
        </button>

        <div className="relative">
          <button 
            className="flex items-center gap-2 p-1 rounded-full hover:bg-dental-mint/30 transition-colors"
            onClick={() => setDropdownOpen(!dropdownOpen)}
          >
            <div className="w-9 h-9 rounded-full bg-dental-mint text-dental-deep flex items-center justify-center font-bold text-sm border border-dental-accent/30 shadow-xs">
              {user?.name?.charAt(0).toUpperCase() || 'U'}
            </div>
          </button>

          {dropdownOpen && (
            <div className="absolute right-0 mt-2 w-52 bg-white rounded-xl shadow-lg border border-slate-100 py-1.5 z-50">
              <div className="px-4 py-2 border-b border-slate-100 text-xs">
                <p className="font-semibold text-slate-800 truncate">{user?.name}</p>
                <p className="text-slate-500 capitalize">{user?.role}</p>
              </div>
              <Link 
                to="/profile" 
                className="flex items-center gap-2 px-4 py-2.5 text-sm text-slate-700 hover:bg-dental-mint/30 hover:text-dental-deep transition-colors"
                onClick={() => setDropdownOpen(false)}
              >
                <FiUser size={16} />
                Profile Settings
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

export default Navbar;
