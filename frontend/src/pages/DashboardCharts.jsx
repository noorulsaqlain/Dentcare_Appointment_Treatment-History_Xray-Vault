import React from 'react';
import { ArcElement, Chart as ChartJS, Legend, Tooltip } from 'chart.js';
import { Doughnut } from 'react-chartjs-2';
import { EmptyState } from '../components/common';
import { ChartPie } from 'lucide-react';

ChartJS.register(ArcElement, Legend, Tooltip);
const cssColor = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const colors = () => [cssColor('--dc-accent'), cssColor('--dc-success'), cssColor('--dc-warning'), cssColor('--dc-info'), cssColor('--dc-danger'), cssColor('--dc-muted')];

export default function DashboardCharts({ appointmentStatuses = [] }) {
  const statusPoints = appointmentStatuses.map((item) => ({ ...item, value: Number(item.count || 0), label: String(item.status || item._id || 'Unknown').replaceAll('-', ' ') }));
  const hasStatus = statusPoints.some((point) => point.value > 0);
  const palette = colors();
  const statusData = { labels: statusPoints.map((point) => point.label), datasets: [{ data: statusPoints.map((point) => point.value), backgroundColor: palette, borderWidth: 0, hoverOffset: 5 }] };

  return <div className="grid gap-5 ">
    <section className="panel panel-pad"><div className="mb-5 flex items-start justify-between"><div><h2 className="section-heading mt-1">Appointment status</h2></div><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-dental-mint text-dental-accent"><ChartPie size={19} /></span></div>{hasStatus ? <div className="mx-auto flex h-64 max-w-xs items-center justify-center"><Doughnut data={statusData} options={{ responsive: true, maintainAspectRatio: false, cutout: '72%', plugins: { legend: { position: 'bottom', labels: { usePointStyle: true, pointStyle: 'circle', padding: 14, color: cssColor('--dc-muted'), boxWidth: 8 } }, tooltip: { backgroundColor: cssColor('--dc-deep'), padding: 12 } } }} /></div> : <EmptyState icon={ChartPie} title="No appointment activity" description="Appointment counts will appear once visits are booked." />}</section>
  </div>;
}
