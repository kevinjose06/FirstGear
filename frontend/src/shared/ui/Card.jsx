export function Card({ title, actions, children, className = "" }) {
  return (
    <div className={`bg-white rounded border border-[#D9D5CC] p-4 sm:p-6 ${className}`}>
      {(title || actions) && (
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4 pb-3 border-b border-[#E7E3DA]">
          {title && <h3 className="text-base font-semibold text-[#1A1D21]">{title}</h3>}
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </div>
  );
}
