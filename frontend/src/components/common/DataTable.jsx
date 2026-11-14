import React, { useMemo, useState } from 'react';
import { Search, ChevronLeft, ChevronRight, ArrowDownUp, RotateCw } from 'lucide-react';

const getNestedValue = (object, path) => !path || !object ? undefined : path.split('.').reduce((value, part) => value?.[part], object);
const searchableText = (value) => {
  if (value == null) return '';
  if (Array.isArray(value)) return value.map(searchableText).join(' ');
  if (typeof value === 'object') return Object.values(value).map(searchableText).join(' ');
  return String(value);
};

const DataTable = ({ columns = [], data = [], loading = false, error = '', onRetry, emptyMessage = 'No records found', onRowClick, searchable = true, striped = false, pageSize = 10, searchPlaceholder = 'Search records', currentPage: controlledPage, totalPages: controlledTotalPages, total: controlledTotal, onPageChange, onSort, sortKey, sortDirection = 'asc' }) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [sort, setSort] = useState({ key: '', direction: 'asc' });
  const safeData = useMemo(() => Array.isArray(data) ? data : [], [data]);
  const filtered = useMemo(() => {
    const term = searchTerm.trim().toLowerCase();
    const rows = term ? safeData.filter((row) => searchableText(row).toLowerCase().includes(term)) : [...safeData];
    if (onSort) return rows;
    const activeSort = onSort ? { key: sortKey || '', direction: sortDirection } : sort;
    if (!activeSort.key) return rows;
    const column = columns.find((item) => (item.accessor || item.key) === activeSort.key);
    if (column?.sortable === false) return rows;
    return rows.sort((a, b) => {
      const av = getNestedValue(a, activeSort.key); const bv = getNestedValue(b, activeSort.key);
      const result = String(av ?? '').localeCompare(String(bv ?? ''), undefined, { numeric: true, sensitivity: 'base' });
      return activeSort.direction === 'asc' ? result : -result;
    });
  }, [safeData, searchTerm, sort, columns, onSort, sortKey, sortDirection]);
  const internalTotalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const totalPages = controlledTotalPages ?? internalTotalPages;
  const page = Math.min(controlledPage ?? currentPage, totalPages);
  const rows = controlledPage != null ? filtered : filtered.slice((page - 1) * pageSize, page * pageSize);
  const toggleSort = (key) => {
    const column = columns.find((item) => (item.accessor || item.key) === key);
    if (column?.sortable === false) return;
    const currentKey = onSort ? sortKey : sort.key;
    const currentDirection = onSort ? sortDirection : sort.direction;
    const nextDirection = currentKey === key && currentDirection === 'asc' ? 'desc' : 'asc';
    if (onSort) { onSort(key, nextDirection); onPageChange?.(1); }
    else { setSort({ key, direction: nextDirection }); setCurrentPage(1); }
  };

  return (
    <div className="overflow-hidden rounded-2xl border border-dental-border bg-white">
      {searchable && <div className="border-b border-dental-border p-4 sm:p-5"><label className="relative block w-full sm:max-w-sm"><Search size={17} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-dental-slate" /><span className="sr-only">{searchPlaceholder}</span><input className="control pl-10" type="search" value={searchTerm} placeholder={searchPlaceholder} onChange={(event) => { setSearchTerm(event.target.value); setCurrentPage(1); }} /></label></div>}
      <div className="overflow-x-auto scrollbar-thin">
        <table className="data-table">
          <thead className="sticky top-0 z-10"><tr>{columns.map((column, index) => {
            const key = column.accessor || column.key;
            const activeSortKey = onSort ? sortKey : sort.key;
            const activeSortDirection = onSort ? sortDirection : sort.direction;
            const sortable = column.sortable !== false && key !== 'actions';
            const header = column.header || column.label || column.title || '';
            return <th key={key || index} aria-sort={activeSortKey === key ? (activeSortDirection === 'asc' ? 'ascending' : 'descending') : 'none'}>{sortable ? <button type="button" onClick={() => toggleSort(key)} className="inline-flex min-h-8 items-center gap-1.5 text-left hover:text-dental-deep">{header}<ArrowDownUp size={13} className={activeSortKey === key ? 'text-dental-accent' : 'opacity-35'} /></button> : header}</th>;
          })}</tr></thead>
          <tbody>
            {loading ? Array.from({ length: 5 }, (_, row) => <tr key={`skeleton-${row}`}>{columns.map((column, col) => <td key={column.key || col}><div className="skeleton h-4 w-3/4" /></td>)}</tr>) : error ? <tr><td colSpan={columns.length || 1} className="px-6 py-12 text-center"><p className="mb-3 text-sm text-rose-700">{error}</p>{onRetry && <button className="btn-secondary" onClick={onRetry}><RotateCw size={15} />Retry</button>}</td></tr> : rows.length === 0 ? <tr><td colSpan={columns.length || 1} className="px-6 py-12 text-center text-sm text-dental-slate">{searchTerm ? 'No results match your search.' : emptyMessage}</td></tr> : rows.map((row, rowIndex) => <tr key={row._id || row.id || rowIndex} onClick={() => onRowClick?.(row)} onKeyDown={(event) => { if (onRowClick && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); onRowClick(row); } }} tabIndex={onRowClick ? 0 : undefined} className={`${onRowClick ? 'cursor-pointer focus-visible:bg-dental-mint/40' : ''} ${striped && rowIndex % 2 ? 'bg-slate-50/70' : ''}`}>
              {columns.map((column, colIndex) => {
                const value = getNestedValue(row, column.accessor || column.key);
                return <td key={column.key || colIndex}>{column.render ? column.render(value !== undefined ? value : row, row) : value == null || value === '' ? '—' : typeof value === 'object' ? searchableText(value) : String(value)}</td>;
              })}
            </tr>)}
          </tbody>
        </table>
      </div>
      {!loading && !error && (controlledTotal ?? filtered.length) > 0 && <footer className="flex flex-col gap-3 border-t border-dental-border px-4 py-4 text-sm sm:flex-row sm:items-center sm:justify-between sm:px-5"><p className="text-dental-slate">Showing <span className="font-medium text-dental-ink">{(page - 1) * pageSize + 1}–{Math.min((page - 1) * pageSize + rows.length, controlledTotal ?? filtered.length)}</span> of <span className="font-medium text-dental-ink">{controlledTotal ?? filtered.length}</span></p><nav aria-label="Table pages" className="flex items-center gap-2"><button type="button" onClick={() => onPageChange ? onPageChange(Math.max(1, page - 1)) : setCurrentPage((current) => Math.max(1, current - 1))} disabled={page <= 1} className="icon-button h-10 w-10 border border-dental-border disabled:opacity-40" aria-label="Previous page"><ChevronLeft size={18} /></button><span className="px-2 text-xs text-dental-slate">Page {page} of {totalPages}</span><button type="button" onClick={() => onPageChange ? onPageChange(Math.min(totalPages, page + 1)) : setCurrentPage((current) => Math.min(totalPages, current + 1))} disabled={page >= totalPages} className="icon-button h-10 w-10 border border-dental-border disabled:opacity-40" aria-label="Next page"><ChevronRight size={18} /></button></nav></footer>}
    </div>
  );
};

export default DataTable;
