import { useState } from "react";

export function FileCapture({ label, onFile }) {
  const [preview, setPreview] = useState(null);

  function handleChange(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setPreview(URL.createObjectURL(file));
    onFile?.(file);
  }

  return (
    <div className="border border-slate-200 rounded-lg p-3 bg-slate-50">
      <label className="block text-sm font-medium text-slate-700 mb-2">{label}</label>
      <input
        type="file"
        accept="image/*"
        capture="environment"
        onChange={handleChange}
        className="block w-full text-xs text-slate-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
      />
      {preview && (
        <img src={preview} alt="Preview" className="mt-2 h-24 rounded-md object-cover border" />
      )}
    </div>
  );
}
