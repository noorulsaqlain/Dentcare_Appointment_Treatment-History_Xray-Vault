import React from 'react';

const Badge = ({ status, size = 'md' }) => {
  const normalizedStatus = status?.toLowerCase() || '';

  const colorMap = {
    scheduled: 'bg-[#E5F4F1] text-[#123C43] border border-[#C2E5DE]',
    confirmed: 'bg-emerald-50 text-emerald-800 border border-emerald-200',
    'in-progress': 'bg-amber-50 text-amber-800 border border-amber-200',
    completed: 'bg-teal-50 text-teal-900 border border-teal-200',
    cancelled: 'bg-rose-50 text-rose-800 border border-rose-200',
    'no-show': 'bg-slate-100 text-slate-700 border border-slate-200',
    pending: 'bg-amber-50 text-amber-800 border border-amber-200',
    active: 'bg-emerald-50 text-emerald-800 border border-emerald-200',
    inactive: 'bg-slate-100 text-slate-700 border border-slate-200',
    planned: 'bg-[#E5F4F1] text-[#287D78] border border-[#C2E5DE]',
  };

  const defaultColor = 'bg-slate-100 text-slate-800 border border-slate-200';
  const colorClass = colorMap[normalizedStatus] || defaultColor;

  const sizeClass = {
    sm: 'px-2 py-0.5 text-[11px]',
    md: 'px-2.5 py-1 text-xs',
    lg: 'px-3 py-1.5 text-sm',
  }[size] || 'px-2.5 py-1 text-xs';

  return (
    <span className={`inline-flex items-center font-medium rounded-full ${colorClass} ${sizeClass} capitalize shadow-2xs`}>
      {status || 'Unknown'}
    </span>
  );
};

export default Badge;
