/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#0a0a0b",
        foreground: "#ededed",
        card: "#121214",
        "card-foreground": "#ffffff",
        popover: "#121214",
        accent: "#3b82f6",
        "accent-foreground": "#ffffff",
        border: "#27272a",
        input: "#27272a",
        ring: "#3b82f6",
      },
      backgroundImage: {
        'grid-pattern': "radial-gradient(circle, #27272a 1px, transparent 1px)",
      },
    },
  },
  plugins: [],
}
