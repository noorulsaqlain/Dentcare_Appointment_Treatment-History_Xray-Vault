const express = require('express');
const router = express.Router();

const {
  getPatients,
  getPatient,
  createPatient,
  updatePatient,
  deletePatient,
  getPatientHistory
} = require('../controllers/patientController');

const { protect, authorize } = require('../middleware/auth');

// All routes are protected
router.use(protect);

router.route('/')
  .get(getPatients)
  .post(createPatient);

router.route('/:id')
  .get(getPatient)
  .put(updatePatient)
  .delete(authorize('admin', 'dentist'), deletePatient);

router.get('/:id/history', getPatientHistory);

module.exports = router;
