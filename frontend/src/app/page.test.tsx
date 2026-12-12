import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "./page";

afterEach(() => vi.unstubAllGlobals());

const MOCK_ANALYSIS = {
  verdict: "block",
  risk: { score: 95, level: "high" },
  reasons: [
    {
      code: "FEE_ASK",
      label: "Upfront fee or UPI payment requested",
      detail: "Legitimate employers do not charge registration fees.",
      severity: "high",
      source: "rule",
      spans: [{ start: 0, end: 16 }],
    },
  ],
  telemetry: {
    total_ms: 4.2,
    model_latency_ms: 1.1,
    model_fallback: true,
    policy_override: "policy_fee_and_untrusted_domain",
    checks: [
      {
        name: "fee_and_upi",
        status: "fail",
        ms: 0.4,
        summary: "Fee detected",
      },
    ],
    entities: { domains: ["infosys-careers-portal.in"], emails: [], upi_ids: ["hr@okicici"] },
  },
};

describe("Home page", () => {
  it("has a labelled main landmark and a labelled case input", () => {
    render(<Home />);
    expect(screen.getByRole("main", { name: "Job Fraud Check" })).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Case description" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "User Mode" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("loads the sample case into the input", async () => {
    const sample = { id: "c1", title: "Case", input: "Pay registration fee via UPI" };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        status: 200,
        json: async () => ({ success: true, data: [sample], error: null }),
      }),
    );
    render(<Home />);
    await userEvent.click(screen.getByRole("button", { name: "Load sample case" }));
    expect(await screen.findByDisplayValue(sample.input)).toBeInTheDocument();
  });

  it("analyzes a posting in User Mode and switches to Developer Mode telemetry", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        status: 200,
        json: async () => ({ success: true, data: MOCK_ANALYSIS, error: null }),
      }),
    );
    render(<Home />);
    await userEvent.type(
      screen.getByRole("textbox", { name: "Case description" }),
      "Registration fee Rs 2000 via UPI",
    );
    await userEvent.click(screen.getByRole("button", { name: "Analyze Posting" }));

    expect(await screen.findByText(/High Fraud Risk/)).toBeInTheDocument();
    expect(screen.getByText("95")).toBeInTheDocument();
    expect(screen.getByText("Highlighted Phrases")).toBeInTheDocument();
    expect(screen.getByText(/Rule-based check only:/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Developer Mode" }));
    expect(screen.getByText(/Developer Inspector/)).toBeInTheDocument();
    expect(screen.getByText("FEE_ASK")).toBeInTheDocument();
    expect(screen.getByText("Policy: policy_fee_and_untrusted_domain")).toBeInTheDocument();
  });

  it("never shows a safe verdict when only the rule checks ran", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        status: 200,
        json: async () => ({
          success: true,
          data: {
            ...MOCK_ANALYSIS,
            verdict: "allow",
            risk: { score: 18, level: "low" },
            reasons: [],
          },
          error: null,
        }),
      }),
    );
    render(<Home />);
    await userEvent.type(
      screen.getByRole("textbox", { name: "Case description" }),
      "Probationary Officer recruitment, apply on the official portal",
    );
    await userEvent.click(screen.getByRole("button", { name: "Analyze Posting" }));

    expect(await screen.findByText("Not Checked by the Model Yet")).toBeInTheDocument();
    expect(screen.queryByText("No Red Flags Found")).not.toBeInTheDocument();
  });

  it("rejects short gibberish input without showing a safe verdict", async () => {
    render(<Home />);
    await userEvent.type(screen.getByRole("textbox", { name: "Case description" }), "hello");
    await userEvent.click(screen.getByRole("button", { name: "Analyze Posting" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("at least 30 characters");
  });

  it("shows API errors in an alert instead of failing silently", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        status: 429,
        json: async () => ({ success: false, data: null, error: "rate limit exceeded" }),
      }),
    );
    render(<Home />);
    await userEvent.click(screen.getByRole("button", { name: "Load sample case" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("rate limit exceeded");
  });
});
