const express = require('express');
const router = express.Router();
const upload = require('../middleware/upload');

const {
  getXRays,
  getXRay,
  uploadXRay,
  deleteXRay,
  getPatientXRays
} = require('../controllers/xrayController');

const { protect, authorize } = require('../middleware/auth');

router.use(protect);

router.route('/')
  .get(authorize('admin', 'dentist'), getXRays);

router.post('/upload', authorize('admin', 'dentist'), upload, uploadXRay);

router.route('/:id')
  .get(authorize('admin', 'dentist'), getXRay)
  .delete(authorize('admin', 'dentist'), deleteXRay);

router.get('/patient/:patientId', authorize('admin', 'dentist'), getPatientXRays);

module.exports = router;
