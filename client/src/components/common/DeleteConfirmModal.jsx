import React from 'react';
import Modal from './Modal';
import { FiAlertTriangle } from 'react-icons/fi';
import LoadingSpinner from './LoadingSpinner';

const DeleteConfirmModal = ({ isOpen, onClose, onConfirm, itemName, isDeleting = false }) => {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Confirm Deletion"
      size="sm"
    >
      <div className="flex flex-col items-center text-center py-4">
        <div className="w-16 h-16 bg-rose-100 text-rose-600 rounded-full flex items-center justify-center mb-4">
          <FiAlertTriangle size={32} />
        </div>
        <h4 className="text-lg font-bold text-slate-800 mb-2">Are you sure?</h4>
        <p className="text-slate-600 mb-6">
          Do you really want to delete <span className="font-semibold">{itemName}</span>? This process cannot be undone.
        </p>
        <div className="flex gap-3 w-full">
          <button
            onClick={onClose}
            disabled={isDeleting}
            className="flex-1 px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg font-medium transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            disabled={isDeleting}
            className="flex-1 px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50 flex items-center justify-center"
          >
            {isDeleting ? <LoadingSpinner size="sm" /> : 'Delete'}
          </button>
        </div>
      </div>
    </Modal>
  );
};

export default DeleteConfirmModal;
