export type UiMode = "user" | "developer";

export type Sample = {
  id: string;
  title: string;
  category?: string;
  input: string;
};

export type Span = {
  start: number;
  end: number;
};

export type Reason = {
  code: string;
  label: string;
  detail: string;
  severity: "low" | "medium" | "high";
  source: "model" | "rule" | "policy";
  spans: Span[];
};

export type RiskScore = {
  score: number;
  level: "low" | "medium" | "high";
};

export type CheckTelemetry = {
  name: string;
  status: "pass" | "suspicious" | "fail" | "unknown";
  ms: number;
  summary: string;
};

export type AnalyzeTelemetry = {
  total_ms: number;
  model_latency_ms: number;
  model_fallback: boolean;
  model_raw_score?: number | null;
  model_raw_verdict?: string | null;
  policy_override?: string | null;
  checks: CheckTelemetry[];
  entities: {
    domains?: string[];
    emails?: string[];
    upi_ids?: string[];
  };
};

export type AnalyzeData = {
  verdict: "allow" | "flag" | "block";
  risk: RiskScore;
  reasons: Reason[];
  telemetry?: AnalyzeTelemetry | null;
};
