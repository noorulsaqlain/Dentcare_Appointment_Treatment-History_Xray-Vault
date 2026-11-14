import React from 'react';
import { ArcElement, CategoryScale, Chart as ChartJS, Filler, Legend, LinearScale, LineElement, PointElement, Tooltip } from 'chart.js';
import { Line, Doughnut } from 'react-chartjs-2';
import { EmptyState } from '../components/common';
import { BarChart3, ChartPie } from 'lucide-react';
import { format, parseISO } from 'date-fns';

ChartJS.register(ArcElement, CategoryScale, Filler, Legend, LinearScale, LineElement, PointElement, Tooltip);
const cssColor = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const colors = () => [cssColor('--dc-accent'), cssColor('--dc-success'), cssColor('--dc-warning'), cssColor('--dc-info'), cssColor('--dc-danger'), cssColor('--dc-muted')];
const money = (value) => `$${Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}`;

export default function DashboardCharts({ revenue = [], appointmentStatuses = [] }) {
  const revenuePoints = revenue.map((item) => ({ ...item, value: Number(item.revenue ?? item.total ?? 0) }));
  const statusPoints = appointmentStatuses.map((item) => ({ ...item, value: Number(item.count || 0), label: String(item.status || item._id || 'Unknown').replaceAll('-', ' ') }));
  const hasRevenue = revenuePoints.some((point) => point.value > 0);
  const hasStatus = statusPoints.some((point) => point.value > 0);
  const palette = colors();
  const revenueData = { labels: revenuePoints.map((point) => { try { return format(parseISO(`${point.month}-01`), 'MMM'); } catch { return point.month; } }), datasets: [{ label: 'Payments received', data: revenuePoints.map((point) => point.value), borderColor: palette[0], backgroundColor: `${palette[0]}1b`, pointBackgroundColor: palette[0], pointRadius: 4, pointHoverRadius: 6, borderWidth: 2.5, fill: true, tension: 0.36 }] };
  const statusData = { labels: statusPoints.map((point) => point.label), datasets: [{ data: statusPoints.map((point) => point.value), backgroundColor: palette, borderWidth: 0, hoverOffset: 5 }] };
  const commonOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { backgroundColor: cssColor('--dc-deep'), padding: 12, titleFont: { weight: '600' }, callbacks: { label: (context) => ` ${money(context.parsed.y ?? context.parsed)}` } } } };

  return <div className="grid gap-5 xl:grid-cols-[1.35fr_.85fr]">
    <section className="panel panel-pad"><div className="mb-5 flex items-start justify-between"><div><p className="eyebrow">Revenue</p><h2 className="section-heading mt-1">Payments over six months</h2></div><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><BarChart3 size={19} /></span></div>{hasRevenue ? <div className="h-64"><Line data={revenueData} options={{ ...commonOptions, scales: { x: { grid: { display: false }, ticks: { color: cssColor('--dc-muted') } }, y: { beginAtZero: true, grid: { color: cssColor('--dc-border') }, ticks: { color: cssColor('--dc-muted'), callback: money } } } }} /></div> : <EmptyState icon={BarChart3} title="No payments recorded" description="Invoice payments will appear here as they are recorded." />}</section>
    <section className="panel panel-pad"><div className="mb-5 flex items-start justify-between"><div><p className="eyebrow">Appointments</p><h2 className="section-heading mt-1">Status breakdown</h2></div><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><ChartPie size={19} /></span></div>{hasStatus ? <div className="mx-auto flex h-64 max-w-xs items-center justify-center"><Doughnut data={statusData} options={{ responsive: true, maintainAspectRatio: false, cutout: '72%', plugins: { legend: { position: 'bottom', labels: { usePointStyle: true, pointStyle: 'circle', padding: 14, color: cssColor('--dc-muted'), boxWidth: 8 } }, tooltip: { backgroundColor: cssColor('--dc-deep'), padding: 12 } } }} /></div> : <EmptyState icon={ChartPie} title="No appointment activity" description="Appointment counts will appear once visits are booked." />}</section>
  </div>;
}
