const assert = require('assert');

/**
 * Domain Logic Tests
 * Testing core business calculation engine, invoice billing totals,
 * appointment time overlap detection, and RBAC authorization invariants.
 */

// 1. Core Financial Calculation Engine
function calculateInvoiceTotals(items, taxPercent = 0.05, discountAmount = 0) {
  const subtotal = items.reduce((sum, item) => sum + (item.quantity * item.unitPrice), 0);
  const tax = Math.round(subtotal * taxPercent * 100) / 100;
  const totalAmount = Math.max(0, subtotal + tax - discountAmount);
  return { subtotal, tax, totalAmount };
}

// 2. Appointment Time Slot Overlap Detection Logic
function hasTimeConflict(existingAppts, newAppt) {
  const newStart = parseInt(newAppt.startTime.replace(':', ''), 10);
  const newEnd = parseInt(newAppt.endTime.replace(':', ''), 10);

  return existingAppts.some((appt) => {
    if (appt.dentist !== newAppt.dentist) return false;
    if (appt.date !== newAppt.date) return false;
    if (appt.status === 'cancelled' || appt.status === 'no-show') return false;

    const existStart = parseInt(appt.startTime.replace(':', ''), 10);
    const existEnd = parseInt(appt.endTime.replace(':', ''), 10);

    // Overlap condition: start < otherEnd AND end > otherStart
    return (newStart < existEnd && newEnd > existStart);
  });
}

// 3. Role-Based Access Control Rule Engine
function isAuthorized(userRole, requiredRoles) {
  if (!userRole) return false;
  return requiredRoles.includes(userRole);
}

function runDomainLogicTests() {
  console.log('--- Running Domain Business Logic Tests ---');

  // Test 1: Financial calculation engine
  const billItems = [
    { description: 'Composite Filling Tooth #14', quantity: 2, unitPrice: 120 },
    { description: 'Periapical Digital X-Ray', quantity: 1, unitPrice: 45 },
    { description: 'Chlorhexidine Oral Rinse', quantity: 1, unitPrice: 15 }
  ];
  const { subtotal, tax, totalAmount } = calculateInvoiceTotals(billItems, 0.05, 20);
  
  assert.strictEqual(subtotal, 300, 'Subtotal calculation failed (2*120 + 45 + 15)');
  assert.strictEqual(tax, 15, 'Tax calculation failed (5% of 300)');
  assert.strictEqual(totalAmount, 295, 'Total after discount failed (300 + 15 - 20)');
  console.log('✓ Financial billing engine calculations passed');

  // Test 2: Conflict detection engine
  const existingCalendar = [
    { dentist: 'doc1', date: '2026-10-10', startTime: '09:00', endTime: '09:30', status: 'confirmed' },
    { dentist: 'doc1', date: '2026-10-10', startTime: '10:00', endTime: '11:00', status: 'scheduled' },
    { dentist: 'doc1', date: '2026-10-10', startTime: '11:30', endTime: '12:00', status: 'cancelled' }
  ];

  // Exact overlap
  const conflict1 = hasTimeConflict(existingCalendar, { dentist: 'doc1', date: '2026-10-10', startTime: '09:15', endTime: '09:45' });
  assert.strictEqual(conflict1, true, 'Should detect overlap during existing session');

  // Cancelled session slot should be bookable
  const nonConflictCancelled = hasTimeConflict(existingCalendar, { dentist: 'doc1', date: '2026-10-10', startTime: '11:30', endTime: '12:00' });
  assert.strictEqual(nonConflictCancelled, false, 'Cancelled appointment slots should be free');

  // Different dentist slot should be free
  const differentDentist = hasTimeConflict(existingCalendar, { dentist: 'doc2', date: '2026-10-10', startTime: '09:00', endTime: '09:30' });
  assert.strictEqual(differentDentist, false, 'Different dentist should not conflict');
  console.log('✓ Appointment scheduling conflict detector passed');

  // Test 3: RBAC rules
  assert.strictEqual(isAuthorized('admin', ['admin']), true);
  assert.strictEqual(isAuthorized('receptionist', ['admin', 'dentist']), false);
  assert.strictEqual(isAuthorized('dentist', ['dentist', 'admin']), true);
  assert.strictEqual(isAuthorized('patient', ['admin']), false);
  console.log('✓ RBAC access control invariant tests passed');
}

module.exports = runDomainLogicTests;

if (require.main === module) {
  runDomainLogicTests();
}
