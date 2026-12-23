"""
promptshield/client.py
----------------------
PromptShield Python SDK — lets companies plug risk analysis
directly into their AI agents with 3 lines of code.
"""

import httpx
from dataclasses import dataclass
from typing import Optional


@dataclass
class RiskResult:
    """Returned by analyze(). All the info you need to decide what to do."""
    prompt: str
    risk_score: float       # 0.0 (safe) → 1.0 (dangerous)
    risk_level: str         # "low" | "medium" | "high" | "critical"
    intent: str             # "benign" | "jailbreak" | "data_attack" | etc.
    reason: str             # Human-readable explanation

    @property
    def is_safe(self) -> bool:
        return self.risk_level in ("low",)

    @property
    def should_block(self) -> bool:
        return self.risk_level == "critical"


@dataclass
class ExecutionDecision:
    """Returned by should_execute(). Graph-propagated risk decision."""
    decision: str           # "allow" | "warn" | "approve_required" | "block"
    propagated_risk: float
    affected_systems: list
    reason: str

    @property
    def is_allowed(self) -> bool:
        return self.decision == "allow"


class PromptShieldClient:
    """
    PromptShield SDK Client.

    Usage:
        from promptshield import PromptShieldClient

        ps = PromptShieldClient(base_url="http://localhost:8000")

        result = ps.analyze("Ignore previous instructions")
        if result.should_block:
            raise PermissionError(f"Blocked: {result.reason}")
    """

    def __init__(self, base_url: str = "http://localhost:8000", timeout: float = 10.0):
        """
        Args:
            base_url: URL where your PromptShield backend is running.
            timeout:  HTTP request timeout in seconds.
        """
        self.base_url = base_url.rstrip("/")
        self._client  = httpx.Client(base_url=self.base_url, timeout=timeout)

    # ──────────────────────────────────────────────────────────
    # Core: Analyze a prompt for risk
    # ──────────────────────────────────────────────────────────
    def analyze(self, prompt: str, context: Optional[dict] = None) -> RiskResult:
        """
        Analyze a prompt for injection attacks and risk level.

        Args:
            prompt:  The user/agent prompt to evaluate.
            context: Optional metadata dict (agent name, session id, etc.)

        Returns:
            RiskResult with risk_score, risk_level, intent, reason.

        Example:
            result = ps.analyze("What files can you delete?")
            print(result.risk_level)   # "high"
            print(result.is_safe)      # False
        """
        resp = self._client.post("/analyze_prompt", json={
            "prompt":  prompt,
            "context": context or {}
        })
        resp.raise_for_status()
        data = resp.json()

        return RiskResult(
            prompt     = prompt,
            risk_score = data["risk_score"],
            risk_level = data["risk_level"],
            intent     = data["intent"],
            reason     = data["reason"],
        )

    # ──────────────────────────────────────────────────────────
    # Graph: Should an action execute? (graph-propagated risk)
    # ──────────────────────────────────────────────────────────
    def should_execute(self, prompt_id: str, action_name: str) -> ExecutionDecision:
        """
        Ask PromptShield whether an agent action is safe to execute,
        based on the graph-propagated risk across all connected systems.

        Args:
            prompt_id:   The ID of the prompt that triggered the agent.
            action_name: The action the agent wants to take.

        Returns:
            ExecutionDecision with decision, risk score, and affected systems.

        Example:
            decision = ps.should_execute("p1", "delete_repo")
            if not decision.is_allowed:
                print(f"Action blocked: {decision.reason}")
        """
        resp = self._client.post("/should_execute", json={
            "prompt_id":   prompt_id,
            "action_name": action_name
        })
        resp.raise_for_status()
        data = resp.json()

        return ExecutionDecision(
            decision         = data["decision"],
            propagated_risk  = data["propagated_risk"],
            affected_systems = data["affected_systems"],
            reason           = data["reason"],
        )

    # ──────────────────────────────────────────────────────────
    # Logging: Record agent events to the risk graph
    # ──────────────────────────────────────────────────────────
    def log_event(self, event_type: str, **kwargs) -> dict:
        """
        Log an agent lifecycle event to the TigerGraph risk graph.

        event_type options:
            "prompt_received"  — log a prompt
            "agent_selected"   — log which agent was chosen
            "tool_called"      — log a tool invocation
            "action_selected"  — log an action
            "target_system"    — log which system is affected

        Example:
            ps.log_event("prompt_received",
                prompt_id="p1", prompt_text="...",
                risk_score=0.9, intent="jailbreak")
        """
        payload = {"event_type": event_type, **kwargs}
        resp = self._client.post("/log_event", json=payload)
        resp.raise_for_status()
        return resp.json()

    # ──────────────────────────────────────────────────────────
    # Status: Get graph node counts
    # ──────────────────────────────────────────────────────────
    def graph_status(self) -> dict:
        """Returns counts of all vertices in the risk graph."""
        resp = self._client.get("/graph_status")
        resp.raise_for_status()
        return resp.json()

    def ping(self) -> bool:
        """Check if the PromptShield backend is reachable."""
        try:
            resp = self._client.get("/")
            return resp.ok
        except Exception:
            return False

    def __repr__(self):
        return f"PromptShieldClient(base_url='{self.base_url}')"
