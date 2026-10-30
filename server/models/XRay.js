const mongoose = require('mongoose');

const XRaySchema = new mongoose.Schema({
  patient: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Patient',
    required: true
  },
  uploadedBy: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  imageUrl: {
    type: String,
    required: true
  },
  originalName: {
    type: String
  },
  type: {
    type: String,
    enum: ['panoramic', 'periapical', 'bitewing', 'cephalometric', 'cbct', 'occlusal', 'other'],
    default: 'other'
  },
  teethNumbers: [{
    type: Number
  }],
  notes: {
    type: String
  },
  findings: {
    type: String
  },
  takenDate: {
    type: Date,
    default: Date.now
  },
  clinicId: {
    type: String,
    default: 'CLINIC-MAIN',
    index: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

XRaySchema.index({ patient: 1 });

module.exports = mongoose.model('XRay', XRaySchema);
