import React from 'react';
import { Link } from 'react-router-dom';
import { RotateCw, TriangleAlert } from 'lucide-react';

export default class AppErrorBoundary extends React.Component {
  constructor(props) { super(props); this.state = { hasError: false }; }
  static getDerivedStateFromError() { return { hasError: true }; }
  componentDidUpdate(previousProps) { if (this.state.hasError && previousProps.resetKey !== this.props.resetKey) this.setState({ hasError: false }); }
  render() {
    if (!this.state.hasError) return this.props.children;
    return <main className="page-shell flex min-h-[70vh] items-center justify-center"><section className="panel max-w-lg p-8 text-center"><span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-rose-50 text-rose-700"><TriangleAlert size={26} /></span><h1 className="mt-5 text-2xl font-bold text-dental-deep">Something went wrong</h1><p className="mt-2 text-sm leading-6 text-dental-slate">This page encountered an unexpected error. You can try again or return to your dashboard.</p><div className="mt-6 flex flex-col justify-center gap-3 sm:flex-row"><button type="button" onClick={() => this.setState({ hasError: false })} className="btn-secondary"><RotateCw size={16} />Try again</button><Link to="/dashboard" className="btn-primary">Go to dashboard</Link></div></section></main>;
  }
}
