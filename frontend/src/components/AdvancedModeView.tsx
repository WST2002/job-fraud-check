"use client";

import { useState, type ReactNode } from "react";
import { AlertTriangle, Check, Copy, Cpu, Network, ScanText } from "lucide-react";
import type { AnalyzeData, Reason, Span } from "@/lib/types";

type Props = {
  text: string;
  result: AnalyzeData | null;
  onRescan?: () => void;
  onBackToUser?: () => void;
};

const STATUS_STYLE: Record<string, string> = {
  pass: "border-emerald-300 bg-emerald-50 text-emerald-900",
  suspicious: "border-amber-300 bg-amber-50 text-amber-900",
  fail: "border-rose-300 bg-rose-50 text-rose-900",
  unknown: "border-slate-300 bg-slate-100 text-slate-800",
};

type TaggedSpan = Span & { code: string; severity: "low" | "medium" | "high" };

function renderHighlightedText(text: string, spans: TaggedSpan[]): ReactNode {
  if (!spans.length) return text;
  const sorted = [...spans]
    .filter((s) => s.start >= 0 && s.end > s.start && s.end <= text.length)
    .sort((a, b) => a.start - b.start);

  const nonOverlapping: TaggedSpan[] = [];
  for (const sp of sorted) {
    const prev = nonOverlapping[nonOverlapping.length - 1];
    if (!prev || sp.start >= prev.end) {
      nonOverlapping.push(sp);
    }
  }

  const nodes: ReactNode[] = [];
  let cursor = 0;
  nonOverlapping.forEach((sp, i) => {
    if (sp.start > cursor) {
      nodes.push(text.slice(cursor, sp.start));
    }
    const isHigh = sp.severity === "high";
    nodes.push(
      <mark
        key={`span-${i}`}
        className={`inline-flex flex-wrap items-center gap-1 rounded-sm border-b-2 px-1 py-0.5 font-mono text-[13px] font-semibold ${
          isHigh
            ? "border-rose-600 bg-rose-100 text-rose-950"
            : "border-amber-600 bg-amber-100 text-amber-950"
        }`}
      >
        <span>{text.slice(sp.start, sp.end)}</span>
        <span
          className={`rounded-sm border px-1 text-[11px] font-bold ${
            isHigh
              ? "border-rose-400 bg-rose-200/80 text-rose-950"
              : "border-amber-400 bg-amber-200/80 text-amber-950"
          }`}
        >
          [{sp.code}]
        </span>
      </mark>,
    );
    cursor = sp.end;
  });
  if (cursor < text.length) {
    nodes.push(text.slice(cursor));
  }
  return nodes;
}

export function AdvancedModeView({ text, result, onRescan, onBackToUser }: Props) {
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
  const [copied, setCopied] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);

  if (!result) {
    return (
      <section
        aria-label="Developer inspection telemetry"
        className="rounded border-2 border-slate-300 bg-white p-6 text-sm text-slate-800 shadow-sm"
      >
        <p className="font-mono text-xs font-bold uppercase tracking-widest text-blue-800">
          DEVELOPER INSPECTOR // STANDBY
        </p>
        <p className="mt-2 leading-relaxed text-slate-700">
          Load a sample case or paste posting text above and click{" "}
          <span className="font-semibold text-blue-800">Analyze Posting</span> to inspect character
          span offsets, RDAP/heuristic pipeline timings, extracted entities, and policy
          reconciliation.
        </p>
      </section>
    );
  }

  const telemetry = result.telemetry;
  const activeReasons =
    selectedIdx !== null && result.reasons[selectedIdx]
      ? [result.reasons[selectedIdx]]
      : result.reasons;
  const activeSpans: TaggedSpan[] = activeReasons.flatMap((r) =>
    r.spans.map((s) => ({ ...s, code: r.code, severity: r.severity })),
  );

  const domains = telemetry?.entities?.domains ?? [];
  const emails = telemetry?.entities?.emails ?? [];
  const upiIds = telemetry?.entities?.upi_ids ?? [];

  function copyJson() {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      void navigator.clipboard.writeText(JSON.stringify(result, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  }

  return (
    <section aria-label="Developer inspection telemetry" className="space-y-3 pb-12 text-slate-900">
      {/* Live Telemetry Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded border-2 border-slate-300 bg-white px-4 py-3 shadow-sm">
        <div className="flex items-center gap-3">
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-600" />
          <div>
            <p className="font-mono text-[11px] font-bold uppercase tracking-widest text-blue-800">
              Developer Inspector // Engine Telemetry
            </p>
            <h2 className="font-uefi text-lg font-bold text-slate-950">
              VERDICT: {result.verdict.toUpperCase()} | RISK: {result.risk.score}/100 (
              {result.risk.level.toUpperCase()})
            </h2>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
          {telemetry?.policy_override && (
            <span className="rounded border border-amber-400 bg-amber-50 px-2.5 py-1 font-semibold text-amber-900">
              Policy: {telemetry.policy_override}
            </span>
          )}
          <span className="rounded border border-slate-300 bg-slate-100 px-2.5 py-1 font-semibold text-slate-800">
            Total {telemetry?.total_ms ?? 0}ms
          </span>
          <span className="rounded border border-blue-300 bg-blue-50 px-2.5 py-1 font-semibold text-blue-900">
            Model {telemetry?.model_latency_ms ?? 0}ms
            {telemetry?.model_fallback ? " (unavailable)" : " (hosted)"}
          </span>
        </div>
      </div>

      {/* Main Two-Column Developer Split */}
      <div className="grid gap-3 lg:grid-cols-12">
        {/* Left: Posting Span Highlighter + Extracted Entities */}
        <div className="space-y-3 lg:col-span-6">
          <div className="rounded border border-slate-300 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-300 bg-slate-100 px-3.5 py-2.5">
              <div className="flex items-center gap-2">
                <ScanText className="h-4 w-4 text-blue-800" aria-hidden="true" />
                <h3 className="font-mono text-xs font-bold uppercase tracking-wider text-slate-900">
                  Posting Span Highlighter
                </h3>
              </div>
              <div className="flex items-center gap-2 font-mono text-xs">
                <span className="rounded-sm border border-rose-300 bg-rose-50 px-2 py-0.5 font-semibold text-rose-900">
                  {activeSpans.length} SPAN(S)
                </span>
                {selectedIdx !== null && (
                  <button
                    type="button"
                    onClick={() => setSelectedIdx(null)}
                    className="min-h-[24px] px-1.5 font-semibold text-blue-800 underline hover:text-blue-950"
                  >
                    Show all
                  </button>
                )}
              </div>
            </div>
            <pre className="whitespace-pre-wrap break-words bg-slate-50/70 p-4 font-mono text-[13px] leading-relaxed text-slate-900">
              {renderHighlightedText(text, activeSpans)}
            </pre>
          </div>

          <div className="rounded border border-slate-300 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-300 bg-slate-100 px-3.5 py-2.5">
              <div className="flex items-center gap-2">
                <Network className="h-4 w-4 text-blue-800" aria-hidden="true" />
                <h3 className="font-mono text-xs font-bold uppercase tracking-wider text-slate-900">
                  Extracted Entities
                </h3>
              </div>
              <span className="font-mono text-xs font-semibold text-slate-700">
                {domains.length + emails.length + upiIds.length} ARTIFACT(S)
              </span>
            </div>
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-300 bg-slate-50 font-mono text-[11px] tracking-wider text-slate-700">
                  <th className="px-3.5 py-2">ENTITY TYPE</th>
                  <th className="px-3.5 py-2">VALUE(S)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 font-mono text-[13px]">
                <tr className="hover:bg-slate-50">
                  <td className="px-3.5 py-2.5 font-semibold text-slate-700">Domains</td>
                  <td className="px-3.5 py-2.5 text-slate-900">
                    {domains.length ? domains.join(", ") : "none"}
                  </td>
                </tr>
                <tr className="hover:bg-slate-50">
                  <td className="px-3.5 py-2.5 font-semibold text-slate-700">Emails</td>
                  <td className="px-3.5 py-2.5 text-slate-900">
                    {emails.length ? emails.join(", ") : "none"}
                  </td>
                </tr>
                <tr className="hover:bg-slate-50">
                  <td className="px-3.5 py-2.5 font-semibold text-slate-700">UPI IDs</td>
                  <td className="px-3.5 py-2.5 font-semibold text-rose-800">
                    {upiIds.length ? upiIds.join(", ") : "none"}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        {/* Right: Pipeline Checks + Reason Signals */}
        <div className="space-y-3 lg:col-span-6">
          <div className="rounded border border-slate-300 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-300 bg-slate-100 px-3.5 py-2.5">
              <div className="flex items-center gap-2">
                <Cpu className="h-4 w-4 text-blue-800" aria-hidden="true" />
                <h3 className="font-mono text-xs font-bold uppercase tracking-wider text-slate-900">
                  Pipeline Checks ({telemetry?.checks.length ?? 0})
                </h3>
              </div>
              <span className="font-mono text-[11px] font-bold tracking-wider text-emerald-800">
                MODULES EXECUTED
              </span>
            </div>
            <ul className="divide-y divide-slate-200">
              {(telemetry?.checks ?? []).map((chk) => (
                <li
                  key={chk.name}
                  className="flex items-start justify-between gap-3 border-l-2 border-transparent px-3.5 py-3 transition-colors hover:border-blue-700 hover:bg-slate-50"
                >
                  <div>
                    <span className="font-mono text-[13px] font-bold text-slate-900">
                      {chk.name}
                    </span>
                    <p className="mt-1 text-sm leading-relaxed text-slate-700">{chk.summary}</p>
                  </div>
                  <div className="shrink-0 text-right font-mono">
                    <span
                      className={`inline-block rounded-sm border px-2 py-0.5 text-[11px] font-bold uppercase ${
                        STATUS_STYLE[chk.status] ?? STATUS_STYLE.unknown
                      }`}
                    >
                      {chk.status}
                    </span>
                    <span className="mt-1 block text-xs text-slate-700">{chk.ms}ms</span>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded border border-slate-300 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-300 bg-slate-100 px-3.5 py-2.5">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-700" aria-hidden="true" />
                <h3 className="font-mono text-xs font-bold uppercase tracking-wider text-slate-900">
                  Reason Signals
                </h3>
              </div>
              <span className="font-mono text-[11px] font-semibold text-slate-700">
                CLICK TO INSPECT SPAN
              </span>
            </div>
            <div className="grid gap-2.5 p-3 sm:grid-cols-2">
              {result.reasons.map((r: Reason, idx: number) => {
                const isSelected = selectedIdx === idx;
                return (
                  <button
                    key={`${r.code}-${idx}`}
                    type="button"
                    onClick={() => setSelectedIdx(isSelected ? null : idx)}
                    className={`rounded border p-3 text-left transition-all ${
                      isSelected
                        ? "border-blue-700 bg-blue-50/70 shadow-sm"
                        : "border-slate-300 bg-slate-50/50 hover:border-blue-600/50 hover:bg-slate-100/70"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 font-mono">
                      <span className="text-xs font-bold text-blue-900">{r.code}</span>
                      <span className="text-[11px] text-slate-700">
                        {r.source} · {r.spans.length} span(s)
                      </span>
                    </div>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-800">{r.detail}</p>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Collapsible Raw Register Dump */}
      <div className="rounded border border-slate-300 bg-white font-mono text-xs shadow-sm">
        <div className="flex items-center justify-between bg-slate-100 px-3.5 py-2">
          <button
            type="button"
            aria-expanded={jsonOpen}
            onClick={() => setJsonOpen((prev) => !prev)}
            className="min-h-[28px] font-bold text-blue-900 hover:text-blue-950"
          >
            {jsonOpen ? "[▼]" : "[▶]"} RAW_JSON_PAYLOAD (/analyze)
          </button>
          <button
            type="button"
            onClick={copyJson}
            className="inline-flex min-h-[28px] items-center gap-1 rounded-sm border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-800 hover:border-blue-700 hover:text-blue-900"
          >
            {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
            {copied ? "COPIED" : "COPY JSON"}
          </button>
        </div>
        {jsonOpen && (
          <pre className="whitespace-pre-wrap break-words border-t border-slate-300 bg-slate-50 p-3.5 text-[13px] leading-relaxed text-slate-900">
            {JSON.stringify(result, null, 2)}
          </pre>
        )}
      </div>

      {/* Bottom Developer Status Footer */}
      <footer className="fixed bottom-0 left-0 z-40 flex h-9 w-full items-center justify-between border-t border-slate-300 bg-slate-100/95 px-4 font-mono text-xs font-semibold text-slate-700 backdrop-blur">
        <span>DEVELOPER ENGINE INSPECTOR</span>
        <div className="flex items-center gap-3">
          {onRescan && (
            <button
              type="button"
              onClick={onRescan}
              className="min-h-[28px] px-2 hover:text-blue-900"
            >
              [F5] Re-Scan
            </button>
          )}
          {onBackToUser && (
            <button
              type="button"
              onClick={onBackToUser}
              className="min-h-[28px] px-2 hover:text-blue-900"
            >
              [ESC] User Mode
            </button>
          )}
        </div>
      </footer>
    </section>
  );
}
