const pkrFormatter = new Intl.NumberFormat('en-PK', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export const formatPKR = (value) => `PKR ${pkrFormatter.format(Number.isFinite(Number(value)) ? Number(value) : 0)}`;
