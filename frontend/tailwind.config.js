/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/app/**/*.{js,ts,jsx,tsx}",
    "./src/components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f3f1ff",
          100: "#e9e5ff",
          200: "#d5cdff",
          300: "#b6a6ff",
          400: "#9374ff",
          500: "#7c4dff",
          600: "#6c2dff",
          700: "#5c1fe0",
          800: "#4c1bb8",
          900: "#3f1a93",
          950: "#250e63",
        },
        surface: {
          DEFAULT: "#0b0b14",
          card: "#13131f",
          border: "#23233a",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(124, 77, 255, 0.45)",
      },
      backgroundImage: {
        "sprocket-row":
          "repeating-linear-gradient(90deg, rgba(255,255,255,0.08) 0px, rgba(255,255,255,0.08) 6px, transparent 6px, transparent 18px)",
      },
    },
  },
  plugins: [],
};
