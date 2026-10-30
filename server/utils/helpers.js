/**
 * Format a Date object to YYYY-MM-DD string
 * @param {Date} date 
 * @returns {string} Formatted date string
 */
const formatDate = (date) => {
  if (!date) return null;
  const d = new Date(date);
  return d.toISOString().split('T')[0];
};

/**
 * Generate a unique invoice number
 * @param {number} counter The current count of invoices for the day
 * @returns {string} Invoice number
 */
const generateInvoiceNumber = (counter) => {
  const date = new Date();
  const dateString = date.toISOString().split('T')[0].replace(/-/g, '');
  const counterString = String(counter).padStart(4, '0');
  return `INV-${dateString}-${counterString}`;
};

/**
 * Calculate age from Date of Birth
 * @param {Date} dob 
 * @returns {number} Age in years
 */
const calculateAge = (dob) => {
  if (!dob) return null;
  const diff = Date.now() - new Date(dob).getTime();
  const ageDate = new Date(diff);
  return Math.abs(ageDate.getUTCFullYear() - 1970);
};

/**
 * Sanitize user input by removing leading/trailing spaces
 * @param {string} input 
 * @returns {string} Sanitized string
 */
const sanitizeInput = (input) => {
  if (typeof input !== 'string') return input;
  return input.trim();
};

/**
 * Calculate pagination variables
 * @param {Object} query - The req.query object
 * @param {number} totalDocuments - Total number of documents matching query
 * @returns {Object} { limit, skip, page, totalPages }
 */
const paginate = (query, totalDocuments) => {
  const page = parseInt(query.page, 10) || 1;
  const limit = parseInt(query.limit, 10) || 10;
  const skip = (page - 1) * limit;
  const totalPages = Math.ceil(totalDocuments / limit);

  return { page, limit, skip, totalPages };
};

module.exports = {
  formatDate,
  generateInvoiceNumber,
  calculateAge,
  sanitizeInput,
  paginate
};
