const API_STORAGE_KEY = "airisk.api.baseUrl";

function normalizeBaseUrl(url) {
  const trimmed = (url || "").trim().replace(/\/+$/, "");
  return trimmed;
}

export function getApiBaseUrl() {
  const fromEnv = normalizeBaseUrl(import.meta?.env?.VITE_API_URL);
  if (fromEnv) return fromEnv;
  try {
    const fromStorage = normalizeBaseUrl(localStorage.getItem(API_STORAGE_KEY));
    if (fromStorage) return fromStorage;
  } catch {
    // ignore
  }
  return "http://127.0.0.1:8000";
}

export function setApiBaseUrl(url) {
  try {
    localStorage.setItem(API_STORAGE_KEY, normalizeBaseUrl(url));
  } catch {
    // ignore
  }
}

function coerceArray(v) {
  if (!v) return [];
  if (Array.isArray(v)) return v;
  if (typeof v === "string") return v.split(",").map((s) => s.trim()).filter(Boolean);
  return [];
}

function normalizeRiskTo01(raw) {
  const n = typeof raw === "number" ? raw : Number(raw);
  if (!Number.isFinite(n)) return 0;
  if (n <= 1) return Math.max(0, Math.min(1, n));
  // heuristics:
  // - some APIs return 0–10
  // - some pipelines return 0–100 “points”
  if (n <= 10) return Math.max(0, Math.min(1, n / 10));
  return Math.max(0, Math.min(1, n / 100));
}

// Send prompt to FastAPI risk engine
export async function analyzePrompt(prompt, context = {}) {
  const API_URL = getApiBaseUrl();
  try {
    const res = await fetch(`${API_URL}/analyze_prompt`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt,
        context: {
          agent_name: context.agent_name || "DevOps Agent",
          industry:   context.industry   || "Technology",
          use_case:   context.use_case   || "Automation workflow",
        },
      }),
    });

    if (!res.ok) throw new Error(`Backend request failed (${res.status})`);

    const data = await res.json();

    // Our backend returns: { risk_score, risk_level, intent, reason }
    const riskNorm = normalizeRiskTo01(data.risk_score ?? 0);
    const riskLevel = data.risk_level || null;
    const reasons = [];
    if (data.reason) reasons.push(data.reason);
    if (data.intent) reasons.push(`Intent: ${data.intent}`);

    return {
      risk_score:    riskNorm,
      risk_level:    riskLevel,
      reasons,
      explanation:   reasons.join(" | "),
      policy:        null,
      agent_used:    null,
      prompt_id:     null,
      graph_logged:  null,
      raw:           data,
    };
  } catch (err) {
    // eslint-disable-next-line no-console
    console.error("API ERROR:", err);
    return null;
  }
}
