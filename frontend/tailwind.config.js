/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        dental: {
          deep: '#123C43',
          mint: '#E5F4F1',
          porcelain: '#F7FAF9',
          accent: '#287D78',
          dark: '#1E293B',
          slate: '#64748B',
          light: '#E5F4F1',
          DEFAULT: '#287D78',
        },
        primary: {
          50: '#F7FAF9',
          100: '#E5F4F1',
          200: '#C2E5DE',
          300: '#8AC1BC',
          400: '#529F9A',
          500: '#287D78',
          600: '#1F6763',
          700: '#18514E',
          800: '#123C43',
          900: '#0B252A',
        },
        secondary: {
          50: '#f0fdfa',
          100: '#ccfbf1',
          200: '#99f6e4',
          300: '#5eead4',
          400: '#2dd4bf',
          500: '#14b8a6',
          600: '#0d9488',
          700: '#0f766e',
          800: '#115e59',
          900: '#134e4a',
        },
      }
    },
  },
  plugins: [],
}
