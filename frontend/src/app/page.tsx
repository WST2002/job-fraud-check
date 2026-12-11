"use client";

import { useState } from "react";
import { Shield, ShieldCheck } from "lucide-react";
import { AdvancedModeView } from "@/components/AdvancedModeView";
import { EzModeView } from "@/components/EzModeView";
import { ModeToggle } from "@/components/ModeToggle";
import { api, postJson } from "@/lib/api";
import type { AnalyzeData, Sample, UiMode } from "@/lib/types";

export default function Home() {
  const [mode, setMode] = useState<UiMode>("ez");
  const [input, setInput] = useState("");
  const [samples, setSamples] = useState<Sample[]>([]);
  const [activeSampleId, setActiveSampleId] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isAdv = mode === "advanced";

  async function loadSample() {
    setError(null);
    try {
      const list = await api<Sample[]>("/samples");
      setSamples(list);
      if (list[0]) {
        setActiveSampleId(list[0].id);
        setInput(list[0].input);
        setResult(null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  async function analyzePosting() {
    setError(null);
    if (input.trim().length < 30) {
      setError(
        "Posting text is too short — paste at least 30 characters of the job or internship posting.",
      );
      return;
    }
    setLoading(true);
    try {
      const data = await api<AnalyzeData>("/analyze", postJson({ text: input }));
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      className={`min-h-screen transition-colors ${
        isAdv ? "inspector-grid-light text-slate-900" : "bg-[#f8f9ff] text-slate-900"
      }`}
    >
      <header
        className={`sticky top-0 z-30 border-b backdrop-blur ${
          isAdv ? "border-b-2 border-slate-300 bg-slate-100/95" : "border-slate-200 bg-white/95"
        }`}
      >
        <div
          className={`mx-auto flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 ${
            isAdv ? "max-w-[1440px]" : "max-w-[960px]"
          }`}
        >
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border ${
                isAdv
                  ? "border-blue-800/30 bg-blue-50 text-blue-900"
                  : "border-slate-900 bg-slate-900 text-white"
              }`}
            >
              <ShieldCheck className="h-4 w-4" />
            </span>
            <div>
              <h1
                id="page-title"
                className={`font-bold tracking-tight ${
                  isAdv
                    ? "font-[family-name:var(--font-uefi)] text-base uppercase tracking-wider text-slate-950"
                    : "font-[family-name:var(--font-display)] text-lg text-slate-900"
                }`}
              >
                Job Fraud Check
              </h1>
              {!isAdv && (
                <p className="text-xs text-slate-600">
                  Check job &amp; internship offers before you apply
                </p>
              )}
            </div>
          </div>

          <ModeToggle mode={mode} onChange={setMode} />
        </div>
      </header>

      <main
        aria-labelledby="page-title"
        className={`mx-auto px-4 py-6 sm:px-6 ${
          isAdv ? "max-w-[1440px] space-y-4" : "max-w-[960px]"
        }`}
      >
        {!isAdv && (
          <div className="mb-6">
            <h2 className="font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Check a job offer before you apply
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Paste any job posting, recruiter email, or WhatsApp message for an instant
              plain-English safety check.
            </p>
          </div>
        )}

        <div className={isAdv ? "space-y-4" : "grid grid-cols-1 items-start gap-6 lg:grid-cols-12"}>
          {/* Input Panel */}
          <section
            aria-label="Posting input"
            className={
              isAdv
                ? "rounded border-2 border-slate-300 bg-white p-4 shadow-sm"
                : "flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-[0_4px_16px_-2px_rgba(15,23,42,0.05)] lg:col-span-5"
            }
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label
                htmlFor="case-input"
                className={`block text-sm font-semibold ${
                  isAdv
                    ? "font-mono text-xs font-bold uppercase tracking-wider text-blue-900"
                    : "text-slate-900"
                }`}
              >
                Case description
              </label>
              <button
                type="button"
                onClick={loadSample}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                  isAdv
                    ? "rounded border-slate-300 bg-slate-100 font-mono text-slate-900 hover:border-blue-700"
                    : "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100"
                }`}
              >
                Load sample case
              </button>
            </div>

            {samples.length > 1 && (
              <div className="flex flex-wrap gap-1.5">
                {samples.map((s) => {
                  const active = activeSampleId === s.id;
                  return (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => {
                        setActiveSampleId(s.id);
                        setInput(s.input);
                        setResult(null);
                        setError(null);
                      }}
                      className={`border px-3 py-1 text-xs font-medium transition-colors ${
                        isAdv ? "rounded font-mono" : "rounded-full"
                      } ${
                        active
                          ? isAdv
                            ? "border-blue-700 bg-blue-50 text-blue-950"
                            : "border-slate-900 bg-slate-900 text-white"
                          : isAdv
                            ? "border-slate-300 bg-white text-slate-800 hover:border-slate-500"
                            : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      {s.title}
                    </button>
                  );
                })}
              </div>
            )}

            <textarea
              id="case-input"
              rows={isAdv ? 4 : 10}
              className={`w-full border p-3 text-sm leading-relaxed focus:outline-none focus:ring-2 ${
                isAdv
                  ? "rounded border-slate-300 bg-slate-50 font-mono text-xs text-slate-950 focus:border-blue-700 focus:ring-blue-700/20"
                  : "rounded-xl border-slate-200 bg-white text-slate-900 focus:border-blue-600 focus:ring-blue-600/30"
              }`}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Paste the job description, email, or WhatsApp message here..."
              maxLength={20000}
            />

            <button
              type="button"
              disabled={loading}
              onClick={analyzePosting}
              className={`inline-flex w-full items-center justify-center gap-2 px-4 py-2.5 text-sm font-semibold transition-all disabled:opacity-60 ${
                isAdv
                  ? "rounded border border-blue-800 bg-blue-800 font-mono uppercase tracking-wider text-white hover:bg-blue-900"
                  : "rounded-xl bg-[#131b2e] text-white hover:bg-slate-900"
              }`}
            >
              <Shield className="h-4 w-4" aria-hidden="true" />
              <span>{loading ? "Analyzing..." : "Analyze Posting"}</span>
            </button>

            {error && (
              <p
                role="alert"
                className="rounded-lg border border-rose-300 bg-rose-50 p-3 text-sm text-rose-900"
              >
                {error}
              </p>
            )}
          </section>

          {/* Results Panel */}
          <div aria-live="polite" className={isAdv ? "" : "lg:col-span-7"}>
            {mode === "ez" ? (
              <EzModeView text={input} result={result} />
            ) : (
              <AdvancedModeView
                text={input}
                result={result}
                onRescan={() => void analyzePosting()}
                onBackToEz={() => setMode("ez")}
              />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
