import { z } from 'zod';

const timeSchema = z.string().regex(/^\d{2}:\d{2}$/, 'Use a valid time in HH:MM format.');

export const staffLoginSchema = z.object({
  email: z.string().email('Enter a valid work email.').max(2048, 'Work email is too long.'),
  password: z.string().min(1, 'Password is required.').max(1024, 'Password is too long.'),
});

const optionalText = (maxLength, label) => z.string().max(maxLength, `${label} must be ${maxLength} characters or fewer.`).optional();

export const patientSchema = z.object({
  name: z.string().min(2, 'Enter a patient name with at least 2 characters.').max(100, 'Patient name must be 100 characters or fewer.'),
  email: z.union([
    z.string().email('Enter a valid email address.').max(254, 'Email address is too long.'),
    z.literal(''),
    z.null(),
  ]).optional(),
  phone: z.string().min(5, 'Phone number must contain at least 5 characters.').max(32, 'Phone number must be 32 characters or fewer.'),
  dateOfBirth: z.string().min(8, 'Enter a valid date of birth.').max(32, 'Date of birth is too long.'),
  gender: z.enum(['male', 'female', 'other'], { error: 'Choose a valid gender.' }),
  address: z.object({
    street: optionalText(200, 'Street'),
    city: optionalText(100, 'City'),
    state: optionalText(100, 'State'),
    zipCode: optionalText(20, 'Postal code'),
  }).optional(),
  emergencyContact: z.object({
    name: optionalText(100, 'Emergency contact name'),
    relationship: optionalText(60, 'Relationship'),
    phone: optionalText(32, 'Emergency contact phone'),
  }).optional(),
  medicalHistory: z.object({
    allergies: z.array(z.string()).max(50, 'Add no more than 50 allergies.'),
    medications: z.array(z.string()).max(100, 'Add no more than 100 medications.'),
    chronicConditions: z.array(z.string()).max(50, 'Add no more than 50 conditions.'),
    bloodGroup: optionalText(4, 'Blood group'),
    notes: optionalText(10000, 'Medical history'),
  }).optional(),
  assignedDentist: z.union([z.string().max(64, 'Dentist ID is too long.'), z.null()]).optional(),
  status: z.enum(['active', 'inactive', 'archived']).optional(),
});

export const profileSchema = z.object({
  name: z.string().min(2, 'Name must contain at least 2 characters.').max(100, 'Name must be 100 characters or fewer.'),
  phone: z.string().max(32, 'Phone number must be 32 characters or fewer.'),
});

export const medicalHistorySchema = z.object({
  allergies: z.array(z.string()).max(50, 'Add no more than 50 allergies.'),
  medications: z.array(z.string()).max(100, 'Add no more than 100 medications.'),
  chronicConditions: z.array(z.string()).max(50, 'Add no more than 50 conditions.'),
  bloodGroup: z.string().max(4, 'Blood group must be 4 characters or fewer.'),
  notes: z.string().max(10000, 'Medical notes must be 10000 characters or fewer.'),
});

export const staffProfileSchema = z.object({
  name: z.string().min(2, 'Name must contain at least 2 characters.').max(120, 'Name must be 120 characters or fewer.'),
  phone: z.string().max(40, 'Phone number must be 40 characters or fewer.'),
  specialization: z.string().max(120, 'Specialization must be 120 characters or fewer.'),
  degree: z.string().max(80, 'Degree must be 80 characters or fewer.'),
  experienceYears: z.number().int().min(0).max(70),
  consultationFeePKR: z.number().min(0).max(10000000),
  bio: z.string().max(2000, 'Bio must be 2000 characters or fewer.'),
});

export const clinicServiceSchema = z.object({
  name: z.string().min(2, 'Service name must contain at least 2 characters.').max(120, 'Service name must be 120 characters or fewer.'),
  description: z.string().max(2000, 'Description must be 2000 characters or fewer.'),
  durationMinutes: z.number().int('Duration must be a whole number of minutes.').min(5).max(480),
  price: z.number().finite().min(0).max(10000000),
  isActive: z.boolean(),
});

const weekdayNames = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
const clinicDaySchema = z.object({
  closed: z.boolean().optional(),
  open: timeSchema.optional(),
  close: timeSchema.optional(),
}).superRefine((hours, context) => {
  if (hours.closed) return;
  if (!hours.open || !hours.close) {
    context.addIssue({ code: 'custom', path: ['open'], message: 'Set both opening and closing times, or mark the day closed.' });
  } else if (hours.close <= hours.open) {
    context.addIssue({ code: 'custom', path: ['close'], message: 'Closing time must be after opening time.' });
  }
});
const isoDateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Use a valid date in YYYY-MM-DD format.').refine((value) => {
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value;
}, 'Enter a valid date.');

export const weeklyAvailabilitySchema = z.object(Object.fromEntries(weekdayNames.map((day) => [day, clinicDaySchema])));

export const clinicSettingsSchema = z.object({
  weeklyHours: weeklyAvailabilitySchema,
  holidays: z.array(z.object({
    date: isoDateSchema,
    name: z.string().trim().min(1, 'Holiday name is required.').max(120, 'Holiday name must be 120 characters or fewer.'),
  })).max(100, 'Add no more than 100 holidays.'),
}).superRefine(({ holidays }, context) => {
  const seen = new Set();
  holidays.forEach((holiday, index) => {
    if (seen.has(holiday.date)) context.addIssue({ code: 'custom', path: ['holidays', index, 'date'], message: 'A holiday already exists for that date.' });
    seen.add(holiday.date);
  });
});

export const treatmentSchema = z.object({
  patientId: z.string().min(24, 'Select a valid patient.').max(64, 'Patient ID is too long.'),
  dentistId: z.string().max(64).optional(),
  appointmentId: z.string().max(64).optional(),
  treatmentType: z.string().min(1, 'Enter the procedure.').max(100, 'Procedure must be 100 characters or fewer.'),
  diagnosis: z.string().min(1, 'Enter the diagnosis.').max(5000, 'Diagnosis must be 5000 characters or fewer.'),
  teeth: z.array(z.object({ toothNumber: z.number().int().min(1).max(32) })).max(32),
  procedure: z.object({ description: z.string().max(240), notes: z.string().max(2000) }),
  prescriptions: z.array(z.object({
    medication: z.string().min(1, 'Enter the medication name.').max(120, 'Medication name must be 120 characters or fewer.'),
    dosage: z.string().min(1, 'Enter the prescribed dose.').max(80, 'Dose must be 80 characters or fewer.'),
    frequency: z.string().min(1, 'Enter how often the medication should be taken.').max(80, 'Frequency must be 80 characters or fewer.'),
    duration: z.string().min(1, 'Enter the prescribed duration.').max(80, 'Duration must be 80 characters or fewer.'),
    instructions: z.string().max(1000).optional(),
  })).max(50),
  cost: z.object({
    treatmentCost: z.number().min(0).max(10000000),
    discount: z.number().min(0).max(10000000),
    insuranceCovered: z.number().min(0).max(10000000),
    finalAmount: z.number().min(0).max(10000000),
    paymentStatus: z.enum(['pending', 'partial', 'paid']),
  }),
  status: z.enum(['planned', 'in-progress', 'completed']),
  notes: z.string().max(5000),
});

export const invoiceSchema = z.object({
  patientId: z.string().min(24).max(64),
  items: z.array(z.object({
    treatmentId: z.string().max(64).optional(),
    description: z.string().min(1).max(240),
    unitPrice: z.number().finite().min(0),
    quantity: z.number().int().min(1),
    total: z.number().finite().min(0),
  })).min(1).max(100),
  subtotal: z.number().finite().min(0),
  tax: z.number().finite().min(0),
  discount: z.number().finite().min(0),
  total: z.number().finite().min(0),
  dueDate: z.string().max(32).optional(),
  notes: z.string().max(2000).optional(),
}).superRefine((invoice, context) => {
  if (invoice.discount > invoice.subtotal + invoice.tax) context.addIssue({ code: 'custom', path: ['discount'], message: 'Discount cannot exceed the subtotal and tax.' });
});

export const paymentSchema = z.object({
  amount: z.number().finite().gt(0, 'Payment amount must be greater than zero.'),
  method: z.enum(['cash', 'card', 'insurance', 'bank_transfer', 'other']),
  notes: z.string().max(1000).optional(),
  date: z.string().max(32).optional(),
});

export const xrayMetadataSchema = z.object({
  patientId: z.string().min(24).max(64),
  type: z.enum(['periapical', 'bitewing', 'panoramic', 'cephalometric', 'cbct', 'other']),
  takenDate: z.union([isoDateSchema, z.literal('')]).optional(),
  notes: z.string().max(2000),
  findings: z.string().max(5000),
  teethNumbers: z.string().max(100).optional(),
});

export const symptomAnalysisSchema = z.object({
  symptoms: z.string().min(1, 'Describe the symptoms before running an analysis.').max(4000, 'Symptoms must be 4000 characters or fewer.'),
  teethNumbers: z.string().max(32).optional(),
  patientAge: z.union([z.literal('Adult'), z.number().int().min(0).max(130)]),
  medicalHistory: z.string().max(10000).optional(),
});

export const appointmentSchema = z.object({
  patientId: z.string().min(24, 'Choose a valid patient record.').max(64, 'Patient ID is too long.'),
  dentistId: z.string().max(64, 'Dentist ID is too long.').optional(),
  date: z.string().min(8, 'Choose an appointment date.').max(32, 'Appointment date is too long.'),
  startTime: timeSchema,
  endTime: timeSchema.optional(),
  duration: z.number().int('Duration must be a whole number of minutes.').min(5, 'Appointment duration must be at least 5 minutes.').max(480, 'Appointment duration cannot exceed 480 minutes.'),
  type: z.enum(['checkup', 'cleaning', 'filling', 'root-canal', 'extraction', 'whitening', 'orthodontics', 'other'], { error: 'Choose a valid visit type.' }),
  serviceId: z.string().max(64, 'Service ID is too long.').optional(),
  notes: z.string().max(2000, 'Notes must be 2000 characters or fewer.').optional(),
}).superRefine((appointment, context) => {
  if (appointment.endTime && appointment.endTime <= appointment.startTime) {
    context.addIssue({ code: 'custom', path: ['endTime'], message: 'End time must be after the start time.' });
  }
});

export const firstValidationMessage = (result) => result.error?.issues?.[0]?.message || 'Check the form details and try again.';
