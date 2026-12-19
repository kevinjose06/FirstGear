import { useRef, useState } from "react";
import { Button } from "./Button";

export function SignaturePad({ onSave }) {
  const canvasRef = useRef(null);
  const [drawing, setDrawing] = useState(false);
  const [hasStroke, setHasStroke] = useState(false);

  function getPos(e) {
    const rect = canvasRef.current.getBoundingClientRect();
    return {
      x: (e.clientX - rect.left) * (canvasRef.current.width / rect.width),
      y: (e.clientY - rect.top) * (canvasRef.current.height / rect.height),
    };
  }

  function start(e) {
    const ctx = canvasRef.current.getContext("2d");
    const pos = getPos(e);
    ctx.beginPath();
    ctx.moveTo(pos.x, pos.y);
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#0f172a";
    setDrawing(true);
    setHasStroke(true);
  }

  function move(e) {
    if (!drawing) return;
    const ctx = canvasRef.current.getContext("2d");
    const pos = getPos(e);
    ctx.lineTo(pos.x, pos.y);
    ctx.stroke();
  }

  function stop() {
    setDrawing(false);
  }

  function clear() {
    const c = canvasRef.current;
    c.getContext("2d").clearRect(0, 0, c.width, c.height);
    setHasStroke(false);
  }

  function submit() {
    canvasRef.current.toBlob((blob) => {
      if (blob && onSave) onSave(blob);
    }, "image/png");
  }

  return (
    <div className="space-y-2">
      <canvas
        ref={canvasRef}
        width={480}
        height={180}
        onPointerDown={start}
        onPointerMove={move}
        onPointerUp={stop}
        onPointerLeave={stop}
        className="w-full h-44 bg-white border-2 border-dashed border-slate-300 rounded-lg touch-none cursor-crosshair"
      />
      <div className="flex gap-2">
        <Button type="button" variant="secondary" onClick={clear}>
          Clear
        </Button>
        <Button type="button" disabled={!hasStroke} onClick={submit}>
          Confirm & Sign
        </Button>
      </div>
    </div>
  );
}
