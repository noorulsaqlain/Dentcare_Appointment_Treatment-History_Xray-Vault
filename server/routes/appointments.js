const express = require('express');
const router = express.Router();

const {
  getAppointments,
  getDentists,
  getAppointment,
  createAppointment,
  updateAppointment,
  deleteAppointment,
  updateAppointmentStatus
} = require('../controllers/appointmentController');

const { protect, authorize } = require('../middleware/auth');

router.use(protect);

router.get('/dentists', getDentists);

router.route('/')
  .get(getAppointments)
  .post(authorize('admin', 'dentist', 'receptionist'), createAppointment);

router.route('/:id')
  .get(getAppointment)
  .put(authorize('admin', 'dentist', 'receptionist'), updateAppointment)
  .delete(authorize('admin', 'dentist'), deleteAppointment);

router.put('/:id/status', authorize('admin', 'dentist', 'receptionist'), updateAppointmentStatus);

module.exports = router;
