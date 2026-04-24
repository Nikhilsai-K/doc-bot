/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{ts,tsx,html}', './index.html'],
  darkMode: ['class'],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          'Inter',
          'Hiragino Kaku Gothic ProN',
          'Noto Sans JP',
          'Noto Sans KR',
          'Noto Sans',
          'system-ui',
          'sans-serif',
        ],
      },
      colors: {
        brand: {
          50: '#f0f7ff',
          100: '#dbeafe',
          500: '#2563eb',
          600: '#1d4ed8',
          700: '#1e40af',
          900: '#1e3a8a',
        },
      },
      animation: {
        'fade-in': 'fadeIn 150ms ease-out',
        'slide-in-right': 'slideInRight 220ms ease-out',
        blink: 'blink 1s steps(2, start) infinite',
      },
      keyframes: {
        fadeIn: { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
        slideInRight: {
          '0%': { transform: 'translateX(20px)', opacity: '0' },
          '100%': { transform: 'translateX(0)', opacity: '1' },
        },
        blink: { '0%, 100%': { opacity: '1' }, '50%': { opacity: '0' } },
      },
    },
  },
  plugins: [],
};
