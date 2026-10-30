const express = require('express');
const router = express.Router();

const {
  getTreatments,
  getTreatment,
  createTreatment,
  updateTreatment
} = require('../controllers/treatmentController');

const { protect, authorize } = require('../middleware/auth');

router.use(protect);

router.route('/')
  .get(authorize('admin', 'dentist'), getTreatments)
  .post(authorize('admin', 'dentist'), createTreatment);

router.route('/:id')
  .get(authorize('admin', 'dentist'), getTreatment)
  .put(authorize('admin', 'dentist'), updateTreatment);

module.exports = router;
