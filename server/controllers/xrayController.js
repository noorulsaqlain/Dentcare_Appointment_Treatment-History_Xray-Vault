const XRay = require('../models/XRay');
const fs = require('fs');
const path = require('path');

exports.getXRays = async (req, res, next) => {
  try {
    const filter = {};
    if (req.query.patient) filter.patient = req.query.patient;
    if (req.query.type) filter.type = req.query.type;

    const xrays = await XRay.find(filter)
      .populate('patient', 'firstName lastName')
      .populate('uploadedBy', 'name')
      .sort('-takenDate');
    res.status(200).json({ success: true, count: xrays.length, data: xrays });
  } catch (err) {
    next(err);
  }
};

exports.getXRay = async (req, res, next) => {
  try {
    const xray = await XRay.findById(req.params.id)
      .populate('patient')
      .populate('uploadedBy', 'name');
    if (!xray) return res.status(404).json({ success: false, error: 'XRay not found' });
    res.status(200).json({ success: true, data: xray });
  } catch (err) {
    next(err);
  }
};

exports.uploadXRay = async (req, res, next) => {
  try {
    if (!req.file) return res.status(400).json({ success: false, error: 'Please upload an image file' });

    const xrayData = {
      ...req.body,
      uploadedBy: req.user.id,
      imageUrl: `/uploads/xrays/${req.file.filename}`,
      originalName: req.file.originalname
    };

    if (xrayData.teethNumbers && typeof xrayData.teethNumbers === 'string') {
        xrayData.teethNumbers = JSON.parse(xrayData.teethNumbers);
    }

    const xray = await XRay.create(xrayData);
    res.status(201).json({ success: true, data: xray });
  } catch (err) {
    next(err);
  }
};

exports.deleteXRay = async (req, res, next) => {
  try {
    const xray = await XRay.findById(req.params.id);
    if (!xray) return res.status(404).json({ success: false, error: 'XRay not found' });

    // Delete file from disk
    const filePath = path.join(__dirname, '..', xray.imageUrl);
    if (fs.existsSync(filePath)) {
      fs.unlinkSync(filePath);
    }

    await XRay.findByIdAndDelete(req.params.id);
    res.status(200).json({ success: true, data: {} });
  } catch (err) {
    next(err);
  }
};

exports.getPatientXRays = async (req, res, next) => {
  try {
    const xrays = await XRay.find({ patient: req.params.patientId })
      .populate('uploadedBy', 'name')
      .sort('-takenDate');
    res.status(200).json({ success: true, count: xrays.length, data: xrays });
  } catch (err) {
    next(err);
  }
};
