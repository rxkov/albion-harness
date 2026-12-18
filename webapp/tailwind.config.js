/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#0b0e11',
        panel: '#181a20',
        panel2: '#1e2329',
        line: '#2b3139',
        muted: '#848e9c',
        gold: '#f0b90b',
        up: '#0ecb81',
        down: '#f6465d',
      },
      boxShadow: { panel: '0 10px 30px rgba(0,0,0,.35)' }
    },
  },
  plugins: [],
}
