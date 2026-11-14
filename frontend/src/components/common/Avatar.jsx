import React, { useState } from 'react';

const sizes = { sm: 'h-9 w-9 text-xs', md: 'h-10 w-10 text-xs', lg: 'h-12 w-12 text-sm', xl: 'h-24 w-24 text-2xl' };

export default function Avatar({ name, src, size = 'md', className = '', shape = 'rounded-xl' }) {
  const [failed, setFailed] = useState(false);
  const initials = String(name || 'DentCare').trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
  const base = `inline-flex shrink-0 items-center justify-center overflow-hidden ${sizes[size] || sizes.md} ${shape} ${className}`;
  return src && !failed
    ? <img src={src} alt={name ? `${name} profile` : 'Profile'} onError={() => setFailed(true)} className={`${base} object-cover`} />
    : <span aria-label={name ? `${name} profile` : 'Profile'} className={`${base} bg-dental-mint font-semibold text-dental-deep`}>{initials}</span>;
}
