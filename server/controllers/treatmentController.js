const Treatment = require('../models/Treatment');
const { paginate } = require('../utils/helpers');

exports.getTreatments = async (req, res, next) => {
  try {
    const filter = {};
    if (req.query.patient) filter.patient = req.query.patient;
    if (req.query.dentist) filter.dentist = req.query.dentist;
    if (req.query.status) filter.status = req.query.status;

    let query = Treatment.find(filter)
      .populate('patient', 'firstName lastName')
      .populate('dentist', 'name');

    const totalDocuments = await Treatment.countDocuments(filter);
    const paginationInfo = paginate(req.query, totalDocuments);
    
    query = query.skip(paginationInfo.skip).limit(paginationInfo.limit).sort('-createdAt');
    const treatments = await query;

    res.status(200).json({ success: true, count: treatments.length, pagination: paginationInfo, data: treatments });
  } catch (err) {
    next(err);
  }
};

exports.getTreatment = async (req, res, next) => {
  try {
    const treatment = await Treatment.findById(req.params.id)
      .populate('patient')
      .populate('dentist')
      .populate('appointment');

    if (!treatment) return res.status(404).json({ success: false, error: 'Treatment not found' });
    res.status(200).json({ success: true, data: treatment });
  } catch (err) {
    next(err);
  }
};

exports.createTreatment = async (req, res, next) => {
  try {
    // Auto-assign dentist from logged-in user if not provided
    if (!req.body.dentist) {
      req.body.dentist = req.user.id;
    }
    const treatment = await Treatment.create(req.body);
    res.status(201).json({ success: true, data: treatment });
  } catch (err) {
    next(err);
  }
};

exports.updateTreatment = async (req, res, next) => {
  try {
    const treatment = await Treatment.findByIdAndUpdate(req.params.id, req.body, { new: true, runValidators: true });
    if (!treatment) return res.status(404).json({ success: false, error: 'Treatment not found' });
    res.status(200).json({ success: true, data: treatment });
  } catch (err) {
    next(err);
  }
};
