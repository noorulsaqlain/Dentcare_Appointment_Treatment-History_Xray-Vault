const mongoose = require('mongoose');
const dotenv = require('dotenv');
const bcrypt = require('bcryptjs');

// Load env vars
dotenv.config({ path: __dirname + '/../.env' });

// Load models
const User = require('../models/User');
const Patient = require('../models/Patient');
const Appointment = require('../models/Appointment');
const Treatment = require('../models/Treatment');
const XRay = require('../models/XRay');
const AuditLog = require('../models/AuditLog');

// Connect to DB if not already connected
if (mongoose.connection.readyState === 0) {
  mongoose.connect(process.env.MONGO_URI || 'mongodb://localhost:27017/dentcare');
}

const seedData = async () => {
  try {
    await User.deleteMany();
    await Patient.deleteMany();
    await Appointment.deleteMany();
    await Treatment.deleteMany();
    await XRay.deleteMany();
    await AuditLog.deleteMany();

    const salt = await bcrypt.genSalt(12);
    const adminPassword = await bcrypt.hash('Admin@123', salt);
    const doctorPassword = await bcrypt.hash('Doctor@123', salt);
    const receptPassword = await bcrypt.hash('Reception@123', salt);
    const patientPassword = await bcrypt.hash('Patient@123', salt);

    // Users
    const users = await User.insertMany([
      { name: 'System Admin', email: 'admin@dentcare.com', password: adminPassword, role: 'admin' },
      { name: 'Dr. Sarah Smith', email: 'dr.sarah@dentcare.com', password: doctorPassword, role: 'dentist', specialization: 'Orthodontics & Implants' },
      { name: 'Dr. Robert Smith', email: 'dr.smith@dentcare.com', password: doctorPassword, role: 'dentist', specialization: 'Endodontics & Restorative' },
      { name: 'Dr. Robert Johnson', email: 'dr.johnson@dentcare.com', password: doctorPassword, role: 'dentist', specialization: 'Periodontics' },
      { name: 'Front Desk Reception', email: 'reception@dentcare.com', password: receptPassword, role: 'receptionist' },
      { name: 'John Doe', email: 'john.doe@example.com', password: patientPassword, role: 'patient' }
    ]);

    const admin = users[0];
    const dentist1 = users[1];
    const dentist2 = users[2];

    // Patients
    const patients = await Patient.insertMany([
      { firstName: 'Michael', lastName: 'Scott', email: 'michael@dundermifflin.com', phone: '+1 555-0101', gender: 'male', bloodGroup: 'O+', allergies: ['Penicillin'], registeredBy: admin._id },
      { firstName: 'Pam', lastName: 'Beesly', email: 'pam@dundermifflin.com', phone: '+1 555-0102', gender: 'female', bloodGroup: 'A+', allergies: [], registeredBy: admin._id },
      { firstName: 'Jim', lastName: 'Halpert', email: 'jim@dundermifflin.com', phone: '+1 555-0103', gender: 'male', bloodGroup: 'B+', allergies: ['Sulfa'], registeredBy: admin._id },
      { firstName: 'Dwight', lastName: 'Schrute', email: 'dwight@dundermifflin.com', phone: '+1 555-0104', gender: 'male', bloodGroup: 'O-', allergies: [], registeredBy: admin._id },
      { firstName: 'Angela', lastName: 'Martin', email: 'angela@dundermifflin.com', phone: '+1 555-0105', gender: 'female', bloodGroup: 'AB+', allergies: ['Latex'], registeredBy: admin._id }
    ]);

    const today = new Date();

    // Appointments
    const appts = await Appointment.insertMany([
      { patient: patients[0]._id, dentist: dentist1._id, date: today, startTime: '09:00', endTime: '09:30', type: 'checkup', status: 'confirmed', notes: 'Routine checkup and scaling', createdBy: admin._id },
      { patient: patients[1]._id, dentist: dentist2._id, date: today, startTime: '10:00', endTime: '10:30', type: 'cleaning', status: 'scheduled', notes: 'Prophylaxis and fluoride varnish', createdBy: admin._id },
      { patient: patients[2]._id, dentist: dentist1._id, date: today, startTime: '11:00', endTime: '11:30', type: 'filling', status: 'confirmed', notes: 'Composite filling on tooth #14', createdBy: admin._id }
    ]);

    // Treatments
    await Treatment.insertMany([
      { patient: patients[0]._id, dentist: dentist1._id, appointment: appts[0]._id, procedure: 'Oral Examination & Prophylaxis', cost: 120, status: 'completed', diagnosis: 'Mild plaque accumulation', teethNumbers: [11, 12, 21, 22] },
      { patient: patients[1]._id, dentist: dentist2._id, appointment: appts[1]._id, procedure: 'Deep Scaling & Root Planing', cost: 250, status: 'planned', diagnosis: 'Generalized chronic gingivitis', teethNumbers: [31, 32, 41, 42] },
      { patient: patients[2]._id, dentist: dentist1._id, appointment: appts[2]._id, procedure: 'Posterior Composite Restoration', cost: 180, status: 'in-progress', diagnosis: 'Occlusal dental caries', teethNumbers: [14] }
    ]);

    // Digital Radiographs
    await XRay.insertMany([
      {
        patient: patients[0]._id,
        uploadedBy: dentist1._id,
        imageUrl: 'https://images.unsplash.com/photo-1588776814546-1ffcf47267a5?auto=format&fit=crop&w=800&q=80',
        type: 'panoramic',
        findings: 'Full dentition present. Normal alveolar bone levels, no periapical pathology.',
        notes: 'Routine baseline orthopantomogram (OPG).'
      },
      {
        patient: patients[2]._id,
        uploadedBy: dentist1._id,
        imageUrl: 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&w=800&q=80',
        type: 'periapical',
        findings: 'Radiolucency in coronal third of tooth #14 approaching dentin-enamel junction.',
        notes: 'Pre-operative diagnostic PA radiograph.'
      }
    ]);

    // Audit Log Initial Entry
    await AuditLog.create({
      action: 'SYSTEM_SEED',
      resourceType: 'System',
      user: admin._id,
      details: { message: 'Initial clinical demonstrator datasets initialized' },
      ipAddress: '127.0.0.1'
    });

    console.log('DentCare database seeded successfully!');
    if (require.main === module) {
      process.exit(0);
    }
  } catch (err) {
    console.error('Seeding error:', err);
    if (require.main === module) {
      process.exit(1);
    }
    throw err;
  }
};

if (require.main === module) {
  seedData();
}

module.exports = seedData;
