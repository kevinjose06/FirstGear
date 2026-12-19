import { useState } from "react";
import { FileText } from "lucide-react";

export function FileCapture({ label, onFile }) {
  const [preview, setPreview] = useState(null);
  const [pdfName, setPdfName] = useState(null);

  function handleChange(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) {
      setPreview(null);
      setPdfName(file.name);
    } else {
      setPdfName(null);
      setPreview(URL.createObjectURL(file));
    }
    onFile?.(file);
  }

  return (
    <div className="border border-[#D9D5CC] rounded p-3 bg-[#F5F3EE]">
      <label className="block text-xs font-medium text-[#4B5058] mb-2">{label}</label>
      <input
        type="file"
        accept="image/*,application/pdf,.pdf"
        onChange={handleChange}
        className="block w-full text-xs text-[#4B5058] file:mr-3 file:py-1.5 file:px-3 file:rounded-sm file:border file:border-[#1F2328] file:bg-white file:text-[#1F2328] file:text-xs file:font-medium hover:file:bg-[#EFECE5]"
      />
      {preview && (
        <img src={preview} alt="Preview" className="mt-2 h-24 rounded-sm object-cover border border-[#D9D5CC]" />
      )}
      {pdfName && (
        <div className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-sm bg-white border border-[#D9D5CC] text-xs text-[#1A1D21]">
          <FileText className="w-3.5 h-3.5 text-[#8A6A2E]" />
          <span className="truncate max-w-xs">{pdfName}</span>
        </div>
      )}
    </div>
  );
}
