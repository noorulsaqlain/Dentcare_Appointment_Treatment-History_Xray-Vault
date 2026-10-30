const mongoose = require('mongoose');

const PatientSchema = new mongoose.Schema({
  firstName: {
    type: String,
    required: [true, 'First name is required']
  },
  lastName: {
    type: String,
    required: [true, 'Last name is required']
  },
  email: {
    type: String,
    lowercase: true,
    match: [
      /^\w+([\.-]?\w+)*@\w+([\.-]?\w+)*(\.\w{2,3})+$/,
      'Please add a valid email'
    ]
  },
  phone: {
    type: String,
    required: [true, 'Phone number is required']
  },
  dateOfBirth: {
    type: Date
  },
  gender: {
    type: String,
    enum: ['male', 'female', 'other']
  },
  address: {
    street: String,
    city: String,
    state: String,
    zipCode: String
  },
  bloodGroup: {
    type: String,
    enum: ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
  },
  allergies: [{
    type: String
  }],
  medicalHistory: {
    type: String
  },
  emergencyContact: {
    name: String,
    phone: String,
    relation: String
  },
  registeredBy: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User'
  },
  patientNumber: {
    type: String,
    unique: true,
    sparse: true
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
}, {
  toJSON: { virtuals: true },
  toObject: { virtuals: true }
});

// Virtual field for full name
PatientSchema.virtual('fullName').get(function() {
  return `${this.firstName} ${this.lastName}`;
});

// Auto-generate patientNumber if not provided
PatientSchema.pre('save', async function(next) {
  if (this.isNew && !this.patientNumber) {
    try {
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      const count = await mongoose.model('Patient').countDocuments({ createdAt: { $gte: today } });
      const dateString = today.toISOString().split('T')[0].replace(/-/g, '');
      const counterString = String(count + 1).padStart(4, '0');
      this.patientNumber = `PT-${dateString}-${counterString}`;
    } catch (err) {
      // Continue if numbering fails
    }
  }
  next();
});

// Indexes for search and sorting
PatientSchema.index({ firstName: 1, lastName: 1 });
PatientSchema.index({ 
  firstName: 'text', 
  lastName: 'text', 
  email: 'text', 
  phone: 'text' 
});

module.exports = mongoose.model('Patient', PatientSchema);
