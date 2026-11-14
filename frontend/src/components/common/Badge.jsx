import React from 'react';

const Badge = ({ status, size = 'md' }) => {
  const value = String(status || 'Unknown');
  const normalized = value.toLowerCase().replace(/[_\s]/g, '-');
  const tone = ['completed', 'paid', 'active', 'confirmed', 'success'].includes(normalized)
    ? 'status-success'
    : ['pending', 'partial', 'planned', 'in-progress', 'warning', 'overdue'].includes(normalized)
      ? 'status-warning'
      : ['cancelled', 'canceled', 'no-show', 'inactive', 'failed', 'emergency'].includes(normalized)
        ? 'status-danger'
        : ['scheduled', 'info', 'urgent', 'dentist'].includes(normalized)
          ? 'status-info'
          : 'status-neutral';
  const sizing = { sm: 'px-2 py-0.5 text-[11px]', md: 'px-2.5 py-1 text-xs', lg: 'px-3 py-1.5 text-sm' };
  return <span className={`status-pill ${tone} ${sizing[size] || sizing.md}`}>{value.replace(/[-_]/g, ' ')}</span>;
};

export default Badge;
