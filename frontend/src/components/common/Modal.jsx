import React, { useEffect, useId, useRef } from 'react';
import { X } from 'lucide-react';

const Modal = ({ isOpen, onClose, title, children, size = 'md', footer }) => {
  const dialogRef = useRef(null);
  const titleId = useId();

  useEffect(() => {
    if (!isOpen) return undefined;
    const previousFocus = document.activeElement;
    const dialog = dialogRef.current;
    const focusable = () => dialog?.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])') || [];
    const first = focusable()[0];
    (first || dialog)?.focus();
    const onKeyDown = (event) => {
      if (event.key === 'Escape') { event.preventDefault(); onClose?.(); return; }
      if (event.key === 'Tab') {
        const elements = [...focusable()];
        if (!elements.length) { event.preventDefault(); dialog?.focus(); return; }
        const firstElement = elements[0];
        const lastElement = elements[elements.length - 1];
        if (event.shiftKey && document.activeElement === firstElement) { event.preventDefault(); lastElement.focus(); }
        else if (!event.shiftKey && document.activeElement === lastElement) { event.preventDefault(); firstElement.focus(); }
      }
    };
    document.body.style.overflow = 'hidden';
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = '';
      document.removeEventListener('keydown', onKeyDown);
      previousFocus?.focus?.();
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;
  const sizeClasses = { sm: 'max-w-md', md: 'max-w-lg', lg: 'max-w-2xl', xl: 'max-w-5xl' };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-dental-deep/55 p-3 backdrop-blur-sm animate-fade-in sm:p-6" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose?.(); }}>
      <section ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1} className={`flex max-h-[92vh] w-full ${sizeClasses[size] || sizeClasses.md} flex-col overflow-hidden rounded-2xl border border-dental-border bg-white shadow-2xl animate-rise-in`}>
        <header className="flex min-h-16 items-center justify-between border-b border-dental-border px-5 py-4 sm:px-6">
          <h2 id={titleId} className="text-lg font-semibold text-dental-deep">{title}</h2>
          <button type="button" onClick={onClose} className="icon-button" aria-label="Close dialog"><X size={19} /></button>
        </header>
        <div className="overflow-y-auto p-5 scrollbar-thin sm:p-6">{children}</div>
        {footer && <footer className="flex justify-end gap-3 border-t border-dental-border bg-slate-50 px-5 py-4 sm:px-6">{footer}</footer>}
      </section>
    </div>
  );
};

export default Modal;
