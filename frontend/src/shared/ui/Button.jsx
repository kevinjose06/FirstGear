export function Button({ children, variant = "primary", className = "", ...props }) {
  const base =
    "inline-flex items-center justify-center rounded px-4 py-2 text-sm font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8A6A2E] focus-visible:ring-offset-2 disabled:bg-[#ECE9E2] disabled:text-[#9A968D] disabled:border-[#ECE9E2] disabled:cursor-not-allowed";
  const styles = {
    primary: "bg-[#1F2328] text-white border border-[#1F2328] hover:bg-[#3D4650] hover:border-[#3D4650]",
    accent: "bg-[#8A6A2E] text-white border border-[#8A6A2E] hover:bg-[#6F5424] hover:border-[#6F5424]",
    secondary: "bg-white text-[#1F2328] border border-[#1F2328] hover:bg-[#EFECE5]",
    danger: "bg-white text-[#A32A2A] border border-[#A32A2A] hover:bg-[#A32A2A] hover:text-white",
    ghost: "text-[#4B5058] hover:bg-[#EFECE5] hover:text-[#1A1D21]",
  };
  return (
    <button className={`${base} ${styles[variant] || styles.primary} ${className}`} {...props}>
      {children}
    </button>
  );
}
