export function Badge({ children, color = "slate" }) {
  const colors = {
    slate: "bg-[#F0EEE8] text-[#4B5058] border-[#D9D5CC]",
    green: "bg-white text-[#2F6B52] border-[#2F6B52]",
    amber: "bg-white text-[#B45309] border-[#B45309]",
    red: "bg-[#A32A2A] text-white border-[#A32A2A]",
    indigo: "bg-white text-[#4A5560] border-[#4A5560]",
    bronze: "bg-[#F1E8D5] text-[#5A441B] border-[#C9A96A]",
  };
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-sm border text-xs font-medium tabular-nums ${
        colors[color] || colors.slate
      }`}
    >
      {children}
    </span>
  );
}
