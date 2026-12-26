import React from 'react';

export default function PageSkeleton() {
  return (
    <main className="page-shell min-h-[55vh]" role="status" aria-label="Loading page" aria-busy="true">
      <span className="sr-only">Loading page content</span>
      <div className="mb-6 flex flex-col gap-4 sm:mb-8 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-3">
          <div className="skeleton h-3 w-28" />
          <div className="skeleton h-9 w-56 max-w-full" />
          <div className="skeleton h-4 w-72 max-w-full" />
        </div>
        <div className="skeleton h-11 w-40 rounded-full" />
      </div>
      <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((item) => <div key={item} className="panel h-28 p-4"><div className="skeleton h-full w-full" /></div>)}
      </div>
      <div className="panel space-y-3 p-4 sm:p-6">
        {[0, 1, 2, 3, 4].map((item) => <div key={item} className="skeleton h-12 w-full" />)}
      </div>
    </main>
  );
}
