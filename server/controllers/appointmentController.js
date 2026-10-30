const Appointment = require('../models/Appointment');
const User = require('../models/User');

exports.getAppointments = async (req, res, next) => {
  try {
    const filter = {};
    if (req.query.startDate && req.query.endDate) {
      filter.date = { $gte: new Date(req.query.startDate), $lte: new Date(req.query.endDate) };
    }
    if (req.query.status) filter.status = req.query.status;
    if (req.query.dentist) filter.dentist = req.query.dentist;
    if (req.query.patient) filter.patient = req.query.patient;

    const appointments = await Appointment.find(filter)
      .populate('patient', 'firstName lastName phone email')
      .populate('dentist', 'name specialization')
      .sort('date startTime');

    res.status(200).json({ success: true, count: appointments.length, data: appointments });
  } catch (err) {
    next(err);
  }
};

exports.getDentists = async (req, res, next) => {
  try {
    const dentists = await User.find({ role: 'dentist', isActive: true })
      .select('name email specialization phone');
    res.status(200).json({ success: true, count: dentists.length, data: dentists });
  } catch (err) {
    next(err);
  }
};

exports.getAppointment = async (req, res, next) => {
  try {
    const appointment = await Appointment.findById(req.params.id)
      .populate('patient')
      .populate('dentist', 'name specialization')
      .populate('createdBy', 'name');

    if (!appointment) return res.status(404).json({ success: false, error: 'Appointment not found' });
    res.status(200).json({ success: true, data: appointment });
  } catch (err) {
    next(err);
  }
};

exports.createAppointment = async (req, res, next) => {
  try {
    req.body.createdBy = req.user.id;

    // Auto-assign dentist if user is a dentist
    if (!req.body.dentist && req.user.role === 'dentist') {
      req.body.dentist = req.user.id;
    }

    // Fallback if no dentist selected: pick the first active dentist
    if (!req.body.dentist) {
      const defaultDentist = await User.findOne({ role: 'dentist', isActive: true });
      if (defaultDentist) {
        req.body.dentist = defaultDentist._id;
      } else {
        return res.status(400).json({ success: false, error: 'No attending dentist available or selected' });
      }
    }

    // Normalize time to startTime if sent as time
    if (!req.body.startTime && req.body.time) {
      req.body.startTime = req.body.time;
    }
    if (!req.body.startTime) {
      req.body.startTime = '09:00';
    }

    // Auto calculate endTime if not provided (default 30 min duration)
    if (!req.body.endTime) {
      const parts = req.body.startTime.split(':');
      const h = parseInt(parts[0], 10) || 9;
      const m = parseInt(parts[1], 10) || 0;
      const totalMinutes = h * 60 + m + 30;
      const endH = String(Math.floor(totalMinutes / 60)).padStart(2, '0');
      const endM = String(totalMinutes % 60).padStart(2, '0');
      req.body.endTime = `${endH}:${endM}`;
    }

    // Conflict Check Logic
    const { dentist, date, startTime } = req.body;
    const targetDate = new Date(date);
    const startOfDay = new Date(targetDate.getFullYear(), targetDate.getMonth(), targetDate.getDate());
    const endOfDay = new Date(targetDate.getFullYear(), targetDate.getMonth(), targetDate.getDate(), 23, 59, 59);

    const conflict = await Appointment.findOne({
      dentist,
      date: { $gte: startOfDay, $lte: endOfDay },
      startTime,
      status: { $in: ['scheduled', 'confirmed'] }
    });

    if (conflict) {
      return res.status(400).json({ success: false, error: 'Time conflict for this dentist at ' + startTime });
    }

    const appointment = await Appointment.create(req.body);
    res.status(201).json({ success: true, data: appointment });
  } catch (err) {
    next(err);
  }
};

exports.updateAppointment = async (req, res, next) => {
  try {
    const appointment = await Appointment.findByIdAndUpdate(req.params.id, req.body, { new: true, runValidators: true });
    if (!appointment) return res.status(404).json({ success: false, error: 'Appointment not found' });
    res.status(200).json({ success: true, data: appointment });
  } catch (err) {
    next(err);
  }
};

exports.deleteAppointment = async (req, res, next) => {
  try {
    const appointment = await Appointment.findByIdAndDelete(req.params.id);
    if (!appointment) return res.status(404).json({ success: false, error: 'Appointment not found' });
    res.status(200).json({ success: true, data: {} });
  } catch (err) {
    next(err);
  }
};

exports.updateAppointmentStatus = async (req, res, next) => {
  try {
    const { status } = req.body;
    const appointment = await Appointment.findById(req.params.id);
    if (!appointment) return res.status(404).json({ success: false, error: 'Appointment not found' });
    
    appointment.status = status;
    await appointment.save();
    res.status(200).json({ success: true, data: appointment });
  } catch (err) {
    next(err);
  }
};
