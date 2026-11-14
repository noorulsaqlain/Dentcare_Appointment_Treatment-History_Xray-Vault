/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['DM Serif Display', 'Georgia', 'serif'],
      },
      colors: {
        dental: {
          deep: 'rgb(var(--dc-primary-900-rgb) / <alpha-value>)', accent: 'rgb(var(--dc-primary-600-rgb) / <alpha-value>)', mint: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)',
          porcelain: 'rgb(var(--dc-bg-rgb) / <alpha-value>)', ink: 'rgb(var(--dc-text-rgb) / <alpha-value>)', dark: 'rgb(var(--dc-text-rgb) / <alpha-value>)',
          slate: 'rgb(var(--dc-muted-rgb) / <alpha-value>)', border: 'rgb(var(--dc-border-rgb) / <alpha-value>)', white: 'rgb(var(--dc-surface-rgb) / <alpha-value>)',
          sand: 'rgb(var(--dc-sand-100-rgb) / <alpha-value>)', 'primary-soft': 'rgb(var(--dc-primary-50-rgb) / <alpha-value>)',
          success: 'rgb(var(--dc-success-rgb) / <alpha-value>)', 'success-soft': 'rgb(var(--dc-success-soft-rgb) / <alpha-value>)',
          warning: 'rgb(var(--dc-warning-rgb) / <alpha-value>)', 'warning-soft': 'rgb(var(--dc-warning-soft-rgb) / <alpha-value>)',
          danger: 'rgb(var(--dc-danger-rgb) / <alpha-value>)', 'danger-soft': 'rgb(var(--dc-danger-soft-rgb) / <alpha-value>)',
          info: 'rgb(var(--dc-info-rgb) / <alpha-value>)', 'info-soft': 'rgb(var(--dc-info-soft-rgb) / <alpha-value>)',
          light: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)', DEFAULT: 'rgb(var(--dc-primary-600-rgb) / <alpha-value>)',
        },
        primary: {
          50: 'rgb(var(--dc-primary-50-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)',
          300: 'rgb(var(--dc-primary-500-rgb) / <alpha-value>)', 400: 'rgb(var(--dc-primary-500-rgb) / <alpha-value>)', 500: 'rgb(var(--dc-primary-500-rgb) / <alpha-value>)',
          600: 'rgb(var(--dc-primary-600-rgb) / <alpha-value>)', 700: 'rgb(var(--dc-primary-700-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-primary-900-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-primary-900-rgb) / <alpha-value>)',
        },
        slate: {
          50: 'rgb(var(--dc-primary-50-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-border-rgb) / <alpha-value>)',
          300: 'rgb(var(--dc-border-rgb) / <alpha-value>)', 400: 'rgb(var(--dc-muted-rgb) / <alpha-value>)', 500: 'rgb(var(--dc-muted-rgb) / <alpha-value>)', 600: 'rgb(var(--dc-muted-rgb) / <alpha-value>)',
          700: 'rgb(var(--dc-text-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-text-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-text-rgb) / <alpha-value>)',
        },
        teal: {
          50: 'rgb(var(--dc-primary-50-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-primary-100-rgb) / <alpha-value>)',
          300: 'rgb(var(--dc-primary-500-rgb) / <alpha-value>)', 400: 'rgb(var(--dc-primary-500-rgb) / <alpha-value>)', 500: 'rgb(var(--dc-primary-600-rgb) / <alpha-value>)',
          600: 'rgb(var(--dc-primary-700-rgb) / <alpha-value>)', 700: 'rgb(var(--dc-primary-900-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-primary-900-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-primary-900-rgb) / <alpha-value>)',
        },
        emerald: {
          50: 'rgb(var(--dc-success-soft-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-success-soft-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-success-rgb) / 0.22)',
          300: 'rgb(var(--dc-success-rgb) / 0.55)', 400: 'rgb(var(--dc-success-rgb) / 0.8)', 500: 'rgb(var(--dc-success-rgb) / <alpha-value>)', 600: 'rgb(var(--dc-success-rgb) / <alpha-value>)', 700: 'rgb(var(--dc-success-text-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-success-text-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-success-text-rgb) / <alpha-value>)',
        },
        amber: {
          50: 'rgb(var(--dc-warning-soft-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-warning-soft-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-warning-rgb) / 0.22)',
          300: 'rgb(var(--dc-warning-rgb) / 0.55)', 400: 'rgb(var(--dc-warning-rgb) / 0.8)', 500: 'rgb(var(--dc-warning-rgb) / <alpha-value>)', 600: 'rgb(var(--dc-warning-rgb) / <alpha-value>)', 700: 'rgb(var(--dc-warning-text-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-warning-text-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-warning-text-rgb) / <alpha-value>)',
        },
        rose: {
          50: 'rgb(var(--dc-danger-soft-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-danger-soft-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-danger-rgb) / 0.22)',
          300: 'rgb(var(--dc-danger-rgb) / 0.55)', 400: 'rgb(var(--dc-danger-rgb) / 0.8)', 500: 'rgb(var(--dc-danger-rgb) / <alpha-value>)', 600: 'rgb(var(--dc-danger-rgb) / <alpha-value>)', 700: 'rgb(var(--dc-danger-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-danger-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-danger-rgb) / <alpha-value>)',
        },
        blue: {
          50: 'rgb(var(--dc-info-soft-rgb) / <alpha-value>)', 100: 'rgb(var(--dc-info-soft-rgb) / <alpha-value>)', 200: 'rgb(var(--dc-info-rgb) / 0.22)',
          300: 'rgb(var(--dc-info-rgb) / 0.55)', 400: 'rgb(var(--dc-info-rgb) / 0.8)', 500: 'rgb(var(--dc-info-rgb) / <alpha-value>)', 600: 'rgb(var(--dc-info-rgb) / <alpha-value>)', 700: 'rgb(var(--dc-info-rgb) / <alpha-value>)', 800: 'rgb(var(--dc-info-rgb) / <alpha-value>)', 900: 'rgb(var(--dc-info-rgb) / <alpha-value>)',
        },
      },
      boxShadow: { card: 'var(--dc-shadow)' },
    },
  },
  plugins: [],
};
