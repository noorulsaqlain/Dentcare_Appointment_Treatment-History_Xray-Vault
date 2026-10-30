const Patient = require('../models/Patient');
const Appointment = require('../models/Appointment');
const Treatment = require('../models/Treatment');
const XRay = require('../models/XRay');
const User = require('../models/User');

exports.getStats = async (req, res, next) => {
  try {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const totalPatients = await Patient.countDocuments();
    const totalAppointmentsToday = await Appointment.countDocuments({
      date: { $gte: today, $lt: new Date(today.getTime() + 24 * 60 * 60 * 1000) }
    });
    const upcomingAppointmentsCount = await Appointment.countDocuments({
      date: { $gte: today },
      status: { $in: ['scheduled', 'confirmed'] }
    });
    const totalDentists = await User.countDocuments({ role: 'dentist', isActive: true });
    const totalTreatments = await Treatment.countDocuments();
    const completedTreatments = await Treatment.countDocuments({ status: 'completed' });
    const totalXRays = await XRay.countDocuments();

    res.status(200).json({
      success: true,
      data: {
        totalPatients,
        totalAppointmentsToday,
        upcomingAppointmentsCount,
        totalDentists,
        totalTreatments,
        completedTreatments,
        totalXRays
      }
    });
  } catch (err) {
    next(err);
  }
};

exports.getRecentAppointments = async (req, res, next) => {
  try {
    const appointments = await Appointment.find()
      .populate('patient', 'firstName lastName')
      .populate('dentist', 'name')
      .sort('-createdAt')
      .limit(10);
    res.status(200).json({ success: true, data: appointments });
  } catch (err) {
    next(err);
  }
};

// Replaced getRevenueData with getTreatmentTrends — monthly treatment counts
exports.getTreatmentTrends = async (req, res, next) => {
  try {
    const sixMonthsAgo = new Date();
    sixMonthsAgo.setMonth(sixMonthsAgo.getMonth() - 5);
    sixMonthsAgo.setDate(1);
    sixMonthsAgo.setHours(0, 0, 0, 0);

    const data = await Treatment.aggregate([
      {
        $match: {
          createdAt: { $gte: sixMonthsAgo }
        }
      },
      {
        $group: {
          _id: { year: { $year: '$createdAt' }, month: { $month: '$createdAt' } },
          count: { $sum: 1 },
          completed: {
            $sum: { $cond: [{ $eq: ['$status', 'completed'] }, 1, 0] }
          }
        }
      },
      { $sort: { '_id.year': 1, '_id.month': 1 } }
    ]);

    res.status(200).json({ success: true, data });
  } catch (err) {
    next(err);
  }
};

exports.getAppointmentsByStatus = async (req, res, next) => {
  try {
    const data = await Appointment.aggregate([
      {
        $group: {
          _id: '$status',
          count: { $sum: 1 }
        }
      }
    ]);
    res.status(200).json({ success: true, data });
  } catch (err) {
    next(err);
  }
};
