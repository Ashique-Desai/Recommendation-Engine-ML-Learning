"use client";
// Half-star rating input (0.5 – 5). Hover to preview, click to set,
// arrow keys to adjust, Backspace/Delete to clear.
import { useState, type KeyboardEvent, type MouseEvent } from "react";

interface Props {
  value: number | null;
  onChange?: (value: number) => void;
  onClear?: () => void;
  size?: "sm" | "md";
  label?: string;
}

export function StarRating({ value, onChange, onClear, size = "md", label = "Your rating" }: Props) {
  const [hover, setHover] = useState<number | null>(null);
  const shown = hover ?? value ?? 0;
  const readOnly = !onChange;

  const fromEvent = (e: MouseEvent<HTMLDivElement>) => {
    const { left, width } = e.currentTarget.getBoundingClientRect();
    return Math.min(5, Math.max(0.5, Math.ceil(((e.clientX - left) / width) * 10) / 2));
  };

  const onKey = (e: KeyboardEvent) => {
    if (!onChange) return;
    const v = value ?? 0;
    if (e.key === "ArrowRight" || e.key === "ArrowUp") onChange(Math.min(5, v + 0.5));
    else if (e.key === "ArrowLeft" || e.key === "ArrowDown") onChange(Math.max(0.5, v - 0.5));
    else if ((e.key === "Backspace" || e.key === "Delete") && onClear) onClear();
    else return;
    e.preventDefault();
  };

  return (
    <div className={`stars stars-${size}`}>
      <div
        className={`stars-track${readOnly ? " read-only" : ""}`}
        role={readOnly ? "img" : "slider"}
        aria-label={label}
        aria-valuemin={readOnly ? undefined : 0.5}
        aria-valuemax={readOnly ? undefined : 5}
        aria-valuenow={readOnly ? undefined : value ?? undefined}
        aria-valuetext={value ? `${value} stars` : "not rated"}
        tabIndex={readOnly ? -1 : 0}
        onMouseMove={readOnly ? undefined : (e) => setHover(fromEvent(e))}
        onMouseLeave={() => setHover(null)}
        onClick={readOnly ? undefined : (e) => onChange(fromEvent(e))}
        onKeyDown={onKey}
      >
        <span className="stars-empty" aria-hidden>★★★★★</span>
        <span className="stars-full" aria-hidden style={{ width: `${(shown / 5) * 100}%` }}>★★★★★</span>
      </div>
      {!readOnly && <span className="stars-value">{shown ? shown.toFixed(1) : "–"}</span>}
    </div>
  );
}
