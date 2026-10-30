const assert = require('assert');
const {
  formatDate,
  generateInvoiceNumber,
  calculateAge,
  sanitizeInput,
  paginate
} = require('../utils/helpers');

function runHelperTests() {
  console.log('--- Running Utils & Helper Tests ---');

  // Test 1: formatDate
  const testDate = new Date('2026-10-04T12:00:00Z');
  const formatted = formatDate(testDate);
  assert.strictEqual(formatted, '2026-10-04', 'formatDate should return YYYY-MM-DD');
  assert.strictEqual(formatDate(null), null, 'formatDate should handle null gracefully');
  console.log('✓ formatDate passed');

  // Test 2: generateInvoiceNumber
  const invNumber = generateInvoiceNumber(42);
  assert.match(invNumber, /^INV-\d{8}-0042$/, 'generateInvoiceNumber should follow INV-YYYYMMDD-XXXX');
  console.log('✓ generateInvoiceNumber passed');

  // Test 3: calculateAge
  const dob = new Date();
  dob.setFullYear(dob.getFullYear() - 25);
  const age = calculateAge(dob);
  assert.strictEqual(age, 25, 'calculateAge should calculate accurate age');
  assert.strictEqual(calculateAge(null), null, 'calculateAge should handle null DOB');
  console.log('✓ calculateAge passed');

  // Test 4: sanitizeInput
  assert.strictEqual(sanitizeInput('  root canal therapy  '), 'root canal therapy', 'sanitizeInput should trim whitespace');
  assert.strictEqual(sanitizeInput(12345), 12345, 'sanitizeInput should pass through non-strings');
  console.log('✓ sanitizeInput passed');

  // Test 5: paginate
  const paginationResult = paginate({ page: '2', limit: '10' }, 45);
  assert.strictEqual(paginationResult.page, 2);
  assert.strictEqual(paginationResult.limit, 10);
  assert.strictEqual(paginationResult.skip, 10);
  assert.strictEqual(paginationResult.totalPages, 5);
  console.log('✓ paginate calculations passed');
}

module.exports = runHelperTests;

if (require.main === module) {
  runHelperTests();
}
