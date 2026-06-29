/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'crypto': {
          'btc': '#F7931A',
          'eth': '#627EEA',
          'spy': '#1E3A8A',
        }
      }
    },
  },
  plugins: [],
}
