export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"IBM Plex Sans"', "system-ui", "sans-serif"],
        mono: ['"IBM Plex Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        stone: {
          canvas: "#F5F3EE",
          hover: "#EFECE5",
          divider: "#E7E3DA",
          badge: "#F0EEE8",
          border: "#D9D5CC",
          input: "#CFCABF",
          mid: "#8B857A",
          chart: "#B8B2A7",
        },
        graphite: {
          DEFAULT: "#1F2328",
          secondary: "#3D4650",
          active: "#2B3037",
          hover: "#272C32",
          ink: "#1A1D21",
          muted: "#6B7078",
          sub: "#4B5058",
        },
        bronze: {
          DEFAULT: "#8A6A2E",
          hover: "#6F5424",
          pressed: "#5A441B",
          icon: "#C9A96A",
        },
        erp: {
          success: "#2F6B52",
          warning: "#B45309",
          danger: "#A32A2A",
          info: "#4A5560",
        },
      },
      borderRadius: {
        DEFAULT: "6px",
        sm: "4px",
        md: "6px",
        lg: "6px",
        xl: "6px",
        "2xl": "8px",
      },
    },
  },
  plugins: [],
};
