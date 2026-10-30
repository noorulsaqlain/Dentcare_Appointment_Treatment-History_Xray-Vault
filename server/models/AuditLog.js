const mongoose = require('mongoose');

const AuditLogSchema = new mongoose.Schema({
  user: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User'
  },
  action: {
    type: String,
    required: [true, 'Action is required'] // e.g. CREATE_PATIENT, UPDATE_APPOINTMENT, UPLOAD_XRAY, LOGIN
  },
  resourceType: {
    type: String,
    required: [true, 'Resource type is required'] // Patient, Appointment, Treatment, XRay, User
  },
  resourceId: {
    type: mongoose.Schema.Types.ObjectId
  },
  details: {
    type: mongoose.Schema.Types.Mixed
  },
  ipAddress: {
    type: String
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

AuditLogSchema.index({ user: 1 });
AuditLogSchema.index({ resourceType: 1, action: 1 });
AuditLogSchema.index({ createdAt: -1 });

module.exports = mongoose.model('AuditLog', AuditLogSchema);
