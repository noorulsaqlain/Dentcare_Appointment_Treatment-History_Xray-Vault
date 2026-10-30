const mongoose = require('mongoose');

let mongodInstance = null;

/**
 * Connect to MongoDB with automated fallback to in-memory instance
 */
const connectDB = async () => {
  const defaultURI = process.env.MONGO_URI || 'mongodb://localhost:27017/dentcare';

  mongoose.connection.on('connected', () => {
    console.log('MongoDB connected successfully');
  });

  mongoose.connection.on('error', (err) => {
    console.error(`MongoDB connection error: ${err.message || err}`);
  });

  mongoose.connection.on('disconnected', () => {
    console.log('MongoDB disconnected');
  });

  // 1. Try connecting to external / local MongoDB instance first (quick 2s timeout)
  try {
    console.log(`Checking connection to MongoDB at: ${defaultURI}...`);
    await mongoose.connect(defaultURI, { serverSelectionTimeoutMS: 2000 });
    console.log('Successfully connected to external MongoDB!');
    return;
  } catch (err) {
    console.log(`External MongoDB not accessible (${err.message}). Activating embedded database engine...`);
  }

  // 2. Fallback to self-contained embedded MongoDB instance
  try {
    const { MongoMemoryServer } = require('mongodb-memory-server');
    mongodInstance = await MongoMemoryServer.create({
      binary: { version: '4.0.28' }
    });
    const memoryUri = mongodInstance.getUri();
    console.log(`Connecting to embedded MongoDB instance at: ${memoryUri}`);
    await mongoose.connect(memoryUri);
    console.log('Embedded MongoDB engine active and connected!');

    // Automatically seed initial clinic records
    try {
      const seedData = require('../seeds/seed');
      await seedData();
      console.log('DentCare initial demo data seeded successfully!');
    } catch (seedErr) {
      console.error('Auto-seed note:', seedErr.message);
    }
  } catch (memErr) {
    console.error('Failed to start embedded MongoDB:', memErr.message);
    console.log('Retrying connection to configured URI every 5 seconds...');
    const retry = async () => {
      try {
        await mongoose.connect(defaultURI, { serverSelectionTimeoutMS: 5000 });
      } catch (e) {
        setTimeout(retry, 5000);
      }
    };
    setTimeout(retry, 5000);
  }
};

module.exports = { connectDB };
