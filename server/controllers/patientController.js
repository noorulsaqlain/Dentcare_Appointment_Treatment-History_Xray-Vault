const Patient = require('../models/Patient');
const Treatment = require('../models/Treatment');
const Appointment = require('../models/Appointment');
const XRay = require('../models/XRay');
const { paginate } = require('../utils/helpers');

exports.getPatients = async (req, res, next) => {
  try {
    let query = Patient.find();

    // Search
    if (req.query.search) {
      query = query.find({ $text: { $search: req.query.search } });
    }

    // Populate
    query = query.populate('registeredBy', 'name email');

    // Pagination
    const totalDocuments = await Patient.countDocuments(query.getFilter());
    const paginationInfo = paginate(req.query, totalDocuments);
    query = query.skip(paginationInfo.skip).limit(paginationInfo.limit).sort({ createdAt: -1 });

    const patients = await query;
    res.status(200).json({
      success: true,
      count: patients.length,
      pagination: paginationInfo,
      data: patients
    });
  } catch (err) {
    next(err);
  }
};

exports.getPatient = async (req, res, next) => {
  try {
    const patient = await Patient.findById(req.params.id).populate('registeredBy', 'name');
    if (!patient) return res.status(404).json({ success: false, error: 'Patient not found' });

    const treatmentsCount = await Treatment.countDocuments({ patient: patient._id });
    const appointmentsCount = await Appointment.countDocuments({ patient: patient._id });
    const xraysCount = await XRay.countDocuments({ patient: patient._id });

    res.status(200).json({
      success: true,
      data: {
        ...patient.toObject(),
        stats: { treatments: treatmentsCount, appointments: appointmentsCount, xrays: xraysCount }
      }
    });
  } catch (err) {
    next(err);
  }
};

exports.createPatient = async (req, res, next) => {
  try {
    req.body.registeredBy = req.user.id;
    const patient = await Patient.create(req.body);
    res.status(201).json({ success: true, data: patient });
  } catch (err) {
    next(err);
  }
};

exports.updatePatient = async (req, res, next) => {
  try {
    const patient = await Patient.findByIdAndUpdate(req.params.id, req.body, {
      new: true,
      runValidators: true
    });
    if (!patient) return res.status(404).json({ success: false, error: 'Patient not found' });
    res.status(200).json({ success: true, data: patient });
  } catch (err) {
    next(err);
  }
};

exports.deletePatient = async (req, res, next) => {
  try {
    const patient = await Patient.findByIdAndDelete(req.params.id);
    if (!patient) return res.status(404).json({ success: false, error: 'Patient not found' });
    res.status(200).json({ success: true, data: {} });
  } catch (err) {
    next(err);
  }
};

exports.getPatientHistory = async (req, res, next) => {
  try {
    const patientId = req.params.id;
    const patient = await Patient.findById(patientId);
    if (!patient) return res.status(404).json({ success: false, error: 'Patient not found' });

    const treatments = await Treatment.find({ patient: patientId }).populate('dentist', 'name').sort('-createdAt');
    const appointments = await Appointment.find({ patient: patientId }).populate('dentist', 'name').sort('-date');
    const xrays = await XRay.find({ patient: patientId }).sort('-createdAt');

    res.status(200).json({
      success: true,
      data: { treatments, appointments, xrays }
    });
  } catch (err) {
    next(err);
  }
};
