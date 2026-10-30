const express = require('express');
const router = express.Router();

const {
  getStats,
  getRecentAppointments,
  getTreatmentTrends,
  getAppointmentsByStatus
} = require('../controllers/dashboardController');

const { protect } = require('../middleware/auth');

router.use(protect);

router.get('/stats', getStats);
router.get('/recent-appointments', getRecentAppointments);
router.get('/treatment-trends', getTreatmentTrends);
router.get('/appointments-by-status', getAppointmentsByStatus);

module.exports = router;
