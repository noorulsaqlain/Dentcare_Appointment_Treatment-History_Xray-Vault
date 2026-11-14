import React from 'react';
import { Inbox } from 'lucide-react';

const EmptyState = ({ icon: Icon = Inbox, title, description, actionButton }) => (
  <div className="empty-state rounded-2xl border border-dashed border-dental-border bg-white">
    <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-dental-mint text-dental-accent"><Icon size={25} strokeWidth={1.8} /></div>
    <h3 className="mb-2 text-lg font-semibold text-dental-deep">{title || 'Nothing here yet'}</h3>
    {description && <p className="mb-5 max-w-sm text-sm leading-6 text-dental-slate">{description}</p>}
    {actionButton && <div>{actionButton}</div>}
  </div>
);

export default EmptyState;
