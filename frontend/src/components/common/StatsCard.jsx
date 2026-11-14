import React from 'react';
import { ArrowDownRight, ArrowUpRight } from 'lucide-react';

const tones = {
  primary: 'bg-dental-mint text-dental-accent',
  secondary: 'bg-dental-info-soft text-dental-info',
  success: 'bg-dental-success-soft text-dental-success',
  warning: 'bg-dental-warning-soft text-dental-warning',
  danger: 'bg-dental-danger-soft text-dental-danger',
};

const StatsCard = ({ title, value, icon: Icon, trend, trendValue, color = 'primary', detail }) => (
  <article className="panel surface-hover p-5 sm:p-6">
    <div className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-sm font-medium text-dental-slate">{title}</p>
        <p className="mt-3 text-3xl font-bold tracking-tight text-dental-deep">{value ?? '—'}</p>
        {(detail || trendValue) && <p className="mt-2 text-xs text-dental-slate">{detail || trendValue}</p>}
      </div>
      {Icon && <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl ${tones[color] || tones.primary}`}><Icon size={21} strokeWidth={1.8} /></span>}
    </div>
    {trend && <div className={`mt-3 flex items-center gap-1 text-xs font-medium ${trend === 'up' ? 'text-dental-success' : 'text-dental-danger'}`}>{trend === 'up' ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}{trendValue}</div>}
  </article>
);

export default StatsCard;
