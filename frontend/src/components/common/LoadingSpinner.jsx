import React from 'react';
import { LoaderCircle } from 'lucide-react';

const LoadingSpinner = ({ size = 'md', label = 'Loading' }) => {
  const sizes = { sm: 15, md: 22, lg: 32 };
  return <span className="inline-flex items-center gap-2 text-dental-accent" role="status" aria-label={label}><LoaderCircle size={sizes[size] || sizes.md} className="animate-spin" /><span className="sr-only">{label}</span></span>;
};

export default LoadingSpinner;
