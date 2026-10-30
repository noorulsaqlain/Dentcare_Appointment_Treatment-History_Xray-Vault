const mongoose = require('mongoose');

const TreatmentSchema = new mongoose.Schema({
  patient: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Patient',
    required: true
  },
  appointment: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Appointment'
  },
  dentist: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  teethNumbers: [{
    type: Number // Standard tooth numbering 1-32
  }],
  procedure: {
    type: String,
    required: true
  },
  description: {
    type: String
  },
  diagnosis: {
    type: String
  },
  medications: [{
    name: String,
    dosage: String,
    duration: String
  }],
  cost: {
    type: Number,
    required: true,
    default: 0
  },
  status: {
    type: String,
    enum: ['planned', 'in-progress', 'completed'],
    default: 'planned'
  },
  notes: {
    type: String
  },
  images: [{
    type: String // Array of URLs or file paths
  }],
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

TreatmentSchema.index({ patient: 1 });
TreatmentSchema.index({ dentist: 1 });

module.exports = mongoose.model('Treatment', TreatmentSchema);
