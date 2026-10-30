import React from 'react';
import { FiTrendingUp, FiTrendingDown } from 'react-icons/fi';

const StatsCard = ({ title, value, icon: Icon, trend, trendValue, color = 'primary' }) => {
  const colorStyles = {
    primary: 'bg-primary-50 text-primary-600 border-primary-100',
    secondary: 'bg-secondary-50 text-secondary-600 border-secondary-100',
    success: 'bg-emerald-50 text-emerald-600 border-emerald-100',
    warning: 'bg-amber-50 text-amber-600 border-amber-100',
    danger: 'bg-rose-50 text-rose-600 border-rose-100',
  };

  const bgStyle = colorStyles[color] || colorStyles.primary;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 hover:-translate-y-1 hover:shadow-md transition-all duration-300">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-slate-500 text-sm font-medium">{title}</h3>
        <div className={`p-3 rounded-lg border ${bgStyle}`}>
          {Icon && <Icon size={20} />}
        </div>
      </div>
      <div className="flex flex-col gap-1">
        <span className="text-3xl font-bold text-slate-800">{value}</span>
        {trend && (
          <div className={`flex items-center text-sm font-medium ${trend === 'up' ? 'text-emerald-600' : 'text-rose-600'}`}>
            {trend === 'up' ? <FiTrendingUp className="mr-1" /> : <FiTrendingDown className="mr-1" />}
            <span>{trendValue}</span>
            <span className="text-slate-400 ml-1 font-normal">vs last month</span>
          </div>
        )}
      </div>
    </div>
  );
};

export default StatsCard;
