import React from 'react';

export default function BrandLogo({ className = 'h-11 w-11' }) {
  return <img src="/images/dentcare-mark.svg" alt="" aria-hidden="true" className={`shrink-0 object-contain ${className}`} />;
}
