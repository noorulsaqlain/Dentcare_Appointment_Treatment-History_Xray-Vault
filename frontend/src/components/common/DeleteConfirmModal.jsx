import React from 'react';
import { AlertTriangle } from 'lucide-react';
import Modal from './Modal';
import LoadingSpinner from './LoadingSpinner';

const DeleteConfirmModal = ({ isOpen, onClose, onConfirm, itemName, isDeleting = false, title = 'Confirm deletion', deactivate = false }) => (
  <Modal isOpen={isOpen} onClose={onClose} title={title} size="sm">
    <div className="flex flex-col items-center py-2 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-rose-50 text-rose-700"><AlertTriangle size={25} /></div>
      <h3 className="mb-2 text-lg font-semibold text-dental-deep">Are you sure?</h3>
      <p className="mb-6 text-sm leading-6 text-dental-slate">{deactivate ? 'Deactivate' : 'Delete'} <span className="font-semibold text-dental-ink">{itemName || 'this record'}</span>? {deactivate ? 'Clinical history will be preserved.' : 'This action cannot be undone.'}</p>
      <div className="flex w-full gap-3"><button type="button" onClick={onClose} disabled={isDeleting} className="btn-secondary flex-1">Keep record</button><button type="button" onClick={onConfirm} disabled={isDeleting} className="btn-danger flex-1">{isDeleting ? <LoadingSpinner size="sm" label="Deleting" /> : deactivate ? 'Deactivate' : 'Delete'}</button></div>
    </div>
  </Modal>
);

export default DeleteConfirmModal;
