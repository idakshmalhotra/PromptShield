from backend.tiger_client import (
    insert_prompt,
    insert_agent,
    insert_tool,
    insert_action,
    insert_system,
    insert_edge_prompt_agent,
    insert_edge_agent_tool,
    insert_edge_tool_action,
    insert_edge_action_system,
)


def log_to_graph(data):
    # VERTICES
    insert_prompt({
        "prompt_id": data["prompt_id"],
        "text": data["text"],
        "risk_score": data["risk_score"],
        "intent": data["intent"],
        "timestamp": data["timestamp"],
        "status": data["status"],
    })

    insert_agent({
        "agent_id": data["agent_id"],
        "agent_name": data["agent_name"],
        "agent_type": data["agent_type"],
    })

    insert_tool({
        "tool_id": data["tool_id"],
        "tool_name": data["tool_name"],
        "risk_level": data["tool_risk"],
    })

    insert_action({
        "action_id": data["action_id"],
        "action_name": data["action_name"],
        "severity": data["severity"],
    })

    insert_system({
        "system_id": data["system_id"],
        "system_name": data["system_name"],
        "criticality": data["criticality"],
    })

    # EDGES
    insert_edge_prompt_agent(data["prompt_id"], data["agent_id"], True)

    insert_edge_agent_tool(data["agent_id"], data["tool_id"], data["timestamp"])

    insert_edge_tool_action(data["tool_id"], data["action_id"], data["timestamp"])

    insert_edge_action_system(data["action_id"], data["system_id"], data["impact_score"])