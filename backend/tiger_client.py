import os
import pyTigerGraph as tg
from dotenv import load_dotenv

load_dotenv()

# TigerGraph Credentials
TG_HOST = os.getenv("TG_HOST")
TG_GRAPH = os.getenv("TG_GRAPH")
TG_SECRET = os.getenv("TG_SECRET")

# Module-level connection singleton
_conn = None


def get_conn():
    """
    Initializes and returns a TigerGraphConnection using the pyTigerGraph SDK.
    Implements a module-level singleton so the connection is created only once.
    Returns None if credentials are missing or the connection fails.
    """
    global _conn
    if _conn is not None:
        return _conn

    if not (TG_HOST and TG_GRAPH and TG_SECRET):
        print("[WARNING] TigerGraph credentials not set - running without graph persistence.")
        return None

    try:
        host = TG_HOST.strip().rstrip("/")

        conn = tg.TigerGraphConnection(
            host=host,
            graphname=TG_GRAPH,
            gsqlSecret=TG_SECRET,
        )

        # Obtain a bearer token via the secret
        # getToken returns (jwt_string, expiry_string) — extract just the JWT
        tok = conn.getToken(TG_SECRET)
        if isinstance(tok, tuple):
            conn.apiToken   = tok[0]
            conn.authHeader = {"Authorization": f"Bearer {tok[0]}"}
        elif isinstance(tok, str) and tok:
            conn.apiToken   = tok
            conn.authHeader = {"Authorization": f"Bearer {tok}"}

        _conn = conn
        print(f"[OK] Connected to TigerGraph (pyTigerGraph SDK): {host} / graph={TG_GRAPH}")
        return _conn
    except Exception as exc:
        print(f"[ERROR] TigerGraph SDK connection failed: {exc}")
        return None


def _safe_upsert(func, *args, **kwargs):
    """
    Wraps a pyTigerGraph SDK call with error handling.
    Returns a dict with 'status'/'result' on success or 'error' on failure.
    """
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured or connection failed"}

    try:
        result = func(*args, **kwargs)
        return {"status": "success", "result": result}
    except Exception as exc:
        print(f"[ERROR] TigerGraph SDK operation error: {exc}")
        return {"error": str(exc)}


# =========================
# VERTICES
# =========================

def insert_prompt(data):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertVertex,
        vertexType="Prompt",
        vertexId=data["prompt_id"],
        attributes={
            "text":       data["text"],
            "risk_score": float(data["risk_score"]),
            "intent":     data["intent"],
            "timestamp":  data["timestamp"],
            "status":     data["status"],
        },
    )


def insert_agent(data):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertVertex,
        vertexType="Agent",
        vertexId=data["agent_id"],
        attributes={
            "agent_name": data["agent_name"],
            "agent_type": data["agent_type"],
        },
    )


def insert_tool(data):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertVertex,
        vertexType="Tool",
        vertexId=data["tool_id"],
        attributes={
            "tool_name":  data["tool_name"],
            "risk_level": float(data["risk_level"]),
        },
    )


def insert_action(data):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertVertex,
        vertexType="Action",
        vertexId=data["action_id"],
        attributes={
            "action_name": data["action_name"],
            "severity":    float(data["severity"]),
        },
    )


def insert_system(data):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertVertex,
        vertexType="System",
        vertexId=data["system_id"],
        attributes={
            "system_name": data["system_name"],
            "criticality": float(data["criticality"]),
        },
    )


# =========================
# EDGES
# =========================

def insert_edge_prompt_agent(prompt_id, agent_id, success):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertEdge,
        sourceVertexType="Prompt",
        sourceVertexId=prompt_id,
        edgeType="PROMPT_TRIGGERS_AGENT",
        targetVertexType="Agent",
        targetVertexId=agent_id,
        attributes={"risk_passed": 1.0 if success else 0.0},
    )


def insert_edge_agent_tool(agent_id, tool_id, timestamp):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertEdge,
        sourceVertexType="Agent",
        sourceVertexId=agent_id,
        edgeType="AGENT_USES_TOOL",
        targetVertexType="Tool",
        targetVertexId=tool_id,
        attributes={"timestamp": timestamp},
    )


def insert_edge_tool_action(tool_id, action_id, timestamp):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertEdge,
        sourceVertexType="Tool",
        sourceVertexId=tool_id,
        edgeType="TOOL_EXECUTES_ACTION",
        targetVertexType="Action",
        targetVertexId=action_id,
        attributes={"timestamp": timestamp},
    )


def insert_edge_action_system(action_id, system_id, risk_score):
    conn = get_conn()
    if not conn:
        return {"error": "TigerGraph not configured"}
    return _safe_upsert(
        conn.upsertEdge,
        sourceVertexType="Action",
        sourceVertexId=action_id,
        edgeType="ACTION_AFFECTS_SYSTEM",
        targetVertexType="System",
        targetVertexId=system_id,
        attributes={"impact_score": float(risk_score)},
    )


def get_vertices(vertex_type: str):
    """
    Fetch all vertices of *vertex_type* from TigerGraph.
    Returns an empty list when TigerGraph is not configured.
    """
    conn = get_conn()
    if not conn:
        return []
    try:
        return conn.getVertices(vertex_type)
    except Exception as exc:
        print(f"[ERROR] get_vertices({vertex_type}) failed: {exc}")
        return []