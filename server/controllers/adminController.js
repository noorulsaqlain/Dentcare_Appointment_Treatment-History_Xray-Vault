const User = require('../models/User');
const { paginate } = require('../utils/helpers');

exports.getUsers = async (req, res, next) => {
  try {
    let query = User.find().select('-password');
    const totalDocuments = await User.countDocuments(query.getFilter());
    const paginationInfo = paginate(req.query, totalDocuments);

    query = query.skip(paginationInfo.skip).limit(paginationInfo.limit).sort('-createdAt');
    const users = await query;

    res.status(200).json({ success: true, count: users.length, pagination: paginationInfo, data: users });
  } catch (err) {
    next(err);
  }
};

exports.updateUserRole = async (req, res, next) => {
  try {
    if (req.user.id === req.params.id) {
      return res.status(400).json({ success: false, error: 'Cannot change your own role' });
    }

    const { role } = req.body;
    const user = await User.findByIdAndUpdate(req.params.id, { role }, { new: true, runValidators: true }).select('-password');
    if (!user) return res.status(404).json({ success: false, error: 'User not found' });

    res.status(200).json({ success: true, data: user });
  } catch (err) {
    next(err);
  }
};

exports.deleteUser = async (req, res, next) => {
  try {
    if (req.user.id === req.params.id) {
      return res.status(400).json({ success: false, error: 'Cannot delete yourself' });
    }

    const user = await User.findByIdAndUpdate(req.params.id, { isActive: false }, { new: true }).select('-password');
    if (!user) return res.status(404).json({ success: false, error: 'User not found' });

    res.status(200).json({ success: true, data: user });
  } catch (err) {
    next(err);
  }
};

exports.getUserStats = async (req, res, next) => {
  try {
    const stats = await User.aggregate([
      {
        $group: {
          _id: '$role',
          count: { $sum: 1 }
        }
      }
    ]);
    res.status(200).json({ success: true, data: stats });
  } catch (err) {
    next(err);
  }
};
