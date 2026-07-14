/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0A0E14",
          900: "#10151D",
          800: "#161C26",
          700: "#1E2531",
          600: "#232B38",
        },
        mist: {
          400: "#7C8798",
          200: "#B7C0CC",
          100: "#E4E9F0",
        },
        amber: {
          DEFAULT: "#F5B942",
          dim: "#8A6A2C",
        },
        phosphor: {
          DEFAULT: "#35D0BA",
          dim: "#1E7568",
        },
        alarm: {
          DEFAULT: "#E5484D",
          dim: "#7A2C2E",
        },
      },
      fontFamily: {
        display: ["'Space Grotesk'", "Inter", "sans-serif"],
        body: ["Inter", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      backgroundImage: {
        "grid-lines":
          "linear-gradient(to right, #1E253166 1px, transparent 1px), linear-gradient(to bottom, #1E253166 1px, transparent 1px)",
      },
      backgroundSize: {
        grid: "24px 24px",
      },
    },
  },
  plugins: [],
};
