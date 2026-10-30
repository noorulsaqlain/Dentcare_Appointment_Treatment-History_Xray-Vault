import React from 'react';
import { FiLoader } from 'react-icons/fi';

const LoadingSpinner = ({ size = 'md', fullPage = false }) => {
  const sizeClasses = {
    sm: 'w-4 h-4 text-primary-500',
    md: 'w-8 h-8 text-primary-500',
    lg: 'w-12 h-12 text-primary-500',
    xl: 'w-16 h-16 text-primary-500'
  };

  const spinner = (
    <div className="flex flex-col items-center justify-center animate-pulse-slow">
      <FiLoader className={`animate-spin ${sizeClasses[size] || sizeClasses.md}`} />
    </div>
  );

  if (fullPage) {
    return (
      <div className="flex items-center justify-center h-screen w-full bg-slate-50/80 backdrop-blur-sm z-50 fixed inset-0">
        {spinner}
      </div>
    );
  }

  return spinner;
};

export default LoadingSpinner;
