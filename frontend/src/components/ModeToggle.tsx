"use client";

import type { UiMode } from "@/lib/types";

type Props = {
  mode: UiMode;
  onChange: (mode: UiMode) => void;
};

export function ModeToggle({ mode, onChange }: Props) {
  return (
    <div
      role="group"
      aria-label="Interface mode"
      className="inline-flex items-center rounded-lg border border-slate-300 bg-slate-100 p-1"
    >
      <button
        type="button"
        aria-pressed={mode === "ez"}
        onClick={() => onChange("ez")}
        className={`rounded-md px-3.5 py-1.5 text-xs font-semibold transition-all focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${
          mode === "ez"
            ? "bg-white text-slate-900 shadow-sm"
            : "text-slate-700 hover:bg-white/60 hover:text-slate-900"
        }`}
      >
        EZ Mode
      </button>
      <button
        type="button"
        aria-pressed={mode === "advanced"}
        onClick={() => onChange("advanced")}
        className={`rounded-md px-3.5 py-1.5 font-mono text-xs font-semibold transition-all focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 ${
          mode === "advanced"
            ? "border border-blue-700/40 bg-blue-50 text-blue-900 shadow-sm"
            : "text-slate-700 hover:bg-white/60 hover:text-slate-900"
        }`}
      >
        Advanced Mode
      </button>
    </div>
  );
}
