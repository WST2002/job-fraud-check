"use client";

import type { ReactNode } from "react";
import {
  AlertTriangle,
  Banknote,
  CheckCircle2,
  Clock,
  Fingerprint,
  Globe,
  Info,
  ListChecks,
  MailWarning,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import type { AnalyzeData, Reason, Span } from "@/lib/types";

type Props = {
  text: string;
  result: AnalyzeData | null;
};

const VERDICT_CONFIG: Record<
  AnalyzeData["verdict"],
  {
    badge: string;
    title: string;
    summary: string;
    containerClass: string;
    badgeClass: string;
    barClass: string;
    scoreClass: string;
    Icon: typeof ShieldAlert;
  }
> = {
  allow: {
    badge: "NO RED FLAGS FOUND",
    title: "No Red Flags Found",
    summary:
      "No obvious fraud indicators were detected. Still apply directly through the official company careers page.",
    containerClass: "border-emerald-300 bg-emerald-50/90 text-emerald-950",
    badgeClass: "bg-emerald-700 text-white",
    barClass: "bg-emerald-600",
    scoreClass: "text-emerald-900",
    Icon: ShieldCheck,
  },
  flag: {
    badge: "REVIEW RECOMMENDED",
    title: "Proceed with Caution",
    summary:
      "Some suspicious patterns were detected. Verify the recruiter identity before sharing documents.",
    containerClass: "border-amber-300 bg-amber-50/90 text-amber-950",
    badgeClass: "bg-amber-700 text-white",
    barClass: "bg-amber-600",
    scoreClass: "text-amber-900",
    Icon: AlertTriangle,
  },
  block: {
    badge: "CRITICAL WARNING",
    title: "High Fraud Risk — Do Not Pay or Share IDs",
    summary:
      "This message shows classic signs of a recruitment scam. Legitimate companies never ask for UPI deposits or personal IDs over WhatsApp.",
    containerClass: "border-rose-300 bg-rose-50/95 text-rose-950",
    badgeClass: "bg-rose-700 text-white",
    barClass: "bg-rose-600",
    scoreClass: "text-rose-900",
    Icon: ShieldAlert,
  },
};

const RULES_ONLY_CONFIG: (typeof VERDICT_CONFIG)["allow"] = {
  badge: "RULE CHECKS ONLY",
  title: "Not Checked by the Model Yet",
  summary:
    "The trained model could not be reached, so only the rule checks ran and they found nothing. Do not treat this as a safe result.",
  containerClass: "border-slate-300 bg-slate-100 text-slate-950",
  badgeClass: "bg-slate-700 text-white",
  barClass: "bg-slate-600",
  scoreClass: "text-slate-900",
  Icon: Info,
};

function getReasonIcon(reason: Reason) {
  switch (reason.code) {
    case "FEE_ASK":
      return Banknote;
    case "FREE_EMAIL_HR":
      return MailWarning;
    case "LOOKALIKE_DOMAIN":
    case "HOMOGLYPH_DOMAIN":
    case "YOUNG_DOMAIN":
      return Globe;
    case "URGENCY_NO_INTERVIEW":
      return Clock;
    case "PII_PRE_OFFER":
      return Fingerprint;
    default:
      return Sparkles;
  }
}

type EzSpan = Span & { severity: "low" | "medium" | "high" };

function renderEzHighlights(text: string, spans: EzSpan[]): ReactNode {
  const sorted = [...spans]
    .filter((s) => s.start >= 0 && s.end > s.start && s.end <= text.length)
    .sort((a, b) => a.start - b.start);

  const nonOverlapping: EzSpan[] = [];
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
        key={`ez-span-${i}`}
        className={`rounded px-1 py-0.5 font-medium ${
          isHigh
            ? "bg-rose-100 text-rose-950 underline decoration-rose-500 decoration-2 underline-offset-2"
            : "bg-amber-100 text-amber-950 underline decoration-amber-500 decoration-2 underline-offset-2"
        }`}
      >
        {text.slice(sp.start, sp.end)}
      </mark>,
    );
    cursor = sp.end;
  });
  if (cursor < text.length) {
    nodes.push(text.slice(cursor));
  }
  return nodes;
}

export function EzModeView({ text, result }: Props) {
  if (!result) {
    return (
      <section
        aria-label="Evaluation guide"
        className="flex h-full flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-[0_4px_16px_-2px_rgba(15,23,42,0.05)]"
      >
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Instant Career Safety Check
          </span>
          <h2 className="mt-3 font-display text-xl font-bold tracking-tight text-slate-900">
            Paste a job offer or load a sample case
          </h2>
          <p className="mt-2 text-[15px] leading-relaxed text-slate-700">
            Combines an Adaption-trained fraud detection model with deterministic verification
            checks built for student and fresher recruitment scams.
          </p>

          <ul className="mt-5 space-y-3.5 text-[15px] leading-relaxed text-slate-700">
            <li className="flex items-start gap-3">
              <span className="mt-0.5 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-xs font-bold text-white">
                1
              </span>
              <span>
                <strong className="text-slate-900">Upfront fee &amp; UPI detection:</strong> Catches
                registration deposits while ignoring legitimate &ldquo;we never charge fees&rdquo;
                disclaimers.
              </span>
            </li>
            <li className="flex items-start gap-3">
              <span className="mt-0.5 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-xs font-bold text-white">
                2
              </span>
              <span>
                <strong className="text-slate-900">Domain &amp; brand spoofing:</strong> Flags
                lookalike portals, Unicode homoglyphs, newly registered domains, and free-mail HR
                contacts.
              </span>
            </li>
            <li className="flex items-start gap-3">
              <span className="mt-0.5 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-xs font-bold text-white">
                3
              </span>
              <span>
                <strong className="text-slate-900">Plain-English or Developer telemetry:</strong>{" "}
                Stay in User Mode for clear guidance, or switch to Developer Mode in the top-right
                to inspect spans and pipeline timings.
              </span>
            </li>
          </ul>
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
          Tip: Click <strong className="text-slate-900">Load sample case</strong> on the left to
          test a UPI scam, homoglyph impersonation, or verified offer.
        </div>
      </section>
    );
  }

  const rulesOnlyPass = Boolean(result.telemetry?.model_fallback) && result.verdict === "allow";
  const cfg = rulesOnlyPass ? RULES_ONLY_CONFIG : VERDICT_CONFIG[result.verdict];
  const VerdictIcon = cfg.Icon;
  const score = Math.max(0, Math.min(100, result.risk.score));
  const highlightedSpans: EzSpan[] = result.reasons.flatMap((r) =>
    r.spans.map((s) => ({ ...s, severity: r.severity })),
  );

  return (
    <section aria-label="Evaluation summary" className="space-y-5">
      <div className={`rounded-2xl border p-6 shadow-sm ${cfg.containerClass}`}>
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <VerdictIcon className="mt-1 h-7 w-7 shrink-0" aria-hidden="true" />
            <div>
              <span
                className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-bold tracking-wider ${cfg.badgeClass}`}
              >
                {cfg.badge}
              </span>
              <h2 className="mt-2 font-display text-xl font-bold tracking-tight">{cfg.title}</h2>
            </div>
          </div>
          <div className="shrink-0 text-right">
            <span
              className={`block font-display text-4xl font-extrabold leading-none ${cfg.scoreClass}`}
            >
              {score}
            </span>
            <span className="mt-1 block text-xs font-semibold opacity-85">/ 100 risk</span>
          </div>
        </div>

        <div
          className="mt-4 h-2.5 w-full overflow-hidden rounded-full bg-white/85"
          role="progressbar"
          aria-valuenow={score}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Fraud risk score"
        >
          <div
            className={`h-full rounded-full transition-all duration-300 ${cfg.barClass}`}
            style={{ width: `${score}%` }}
          />
        </div>
        <p className="mt-3 text-[15px] leading-relaxed">{cfg.summary}</p>
      </div>

      {result.telemetry?.model_fallback && (
        <div
          role="status"
          className="flex items-start gap-2.5 rounded-xl border border-slate-300 bg-slate-100 px-4 py-3 text-sm text-slate-800"
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-700" aria-hidden="true" />
          <span>
            <strong>Rule-based check only:</strong> The trained model API is currently unavailable,
            so this assessment reflects deterministic checks only.
          </span>
        </div>
      )}

      {highlightedSpans.length > 0 && text && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
          <h3 className="font-display text-base font-bold text-slate-900">Highlighted Phrases</h3>
          <p className="mt-2.5 whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-[15px] leading-relaxed text-slate-800">
            {renderEzHighlights(text, highlightedSpans)}
          </p>
        </div>
      )}

      <div className="space-y-2.5">
        <h3 className="font-display text-base font-bold text-slate-900">Key Findings</h3>
        {result.reasons.length > 0 ? (
          <ul className="space-y-2.5">
            {result.reasons.map((reason, idx) => {
              const Icon = getReasonIcon(reason);
              const iconColor =
                reason.severity === "high"
                  ? "text-rose-600"
                  : reason.severity === "medium"
                    ? "text-amber-600"
                    : "text-emerald-600";
              return (
                <li
                  key={`${reason.code}-${idx}`}
                  className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-4 text-[15px] text-slate-800 shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
                >
                  <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${iconColor}`} aria-hidden="true" />
                  <div>
                    <p className="font-semibold text-slate-900">{reason.label}</p>
                    <p className="mt-0.5 text-sm leading-relaxed text-slate-700">{reason.detail}</p>
                  </div>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
            No suspicious patterns were flagged by the deterministic checks.
          </p>
        )}
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-5 text-[15px] text-slate-800 shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
        <div className="flex items-center gap-2">
          <ListChecks className="h-5 w-5 text-blue-700" aria-hidden="true" />
          <h3 className="font-display text-base font-bold text-slate-900">Before You Apply</h3>
        </div>
        <ul className="mt-3 space-y-2 text-slate-700">
          <li className="flex items-start gap-2.5">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
            <span>
              Never pay registration fees, laptop deposits, or verification charges via UPI.
            </span>
          </li>
          <li className="flex items-start gap-2.5">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
            <span>Confirm the role directly on the company&apos;s official careers website.</span>
          </li>
          <li className="flex items-start gap-2.5">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
            <span>
              Do not share Aadhaar, PAN, or bank details before receiving a verified offer.
            </span>
          </li>
        </ul>
      </div>
    </section>
  );
}
