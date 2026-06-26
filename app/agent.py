# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import json
import re
from typing import Any

from google.adk import Agent, Context, Workflow
from google.adk.events import RequestInput, Event
from google.adk.workflow import Edge, START
from google.adk.tools import AgentTool, McpToolset
from google.adk.models import Gemini
from mcp import StdioServerParameters
from app.config import config

# Initialize local MCP Toolset pointing to our mcp_server.py
mcp_toolset = McpToolset(
    connection_params=StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "app.mcp_server"],
    )
)

# -----------------------------------------------------------------------------
# Specialized Sub-Agents
# -----------------------------------------------------------------------------

data_analyst_agent = Agent(
    name="data_analyst_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are an environmental data analyst. Your job is to parse raw environmental "
        "pollution data or logs (e.g., AQI, particulate matter PM2.5/PM10, CO2, chemical presence) "
        "and determine the severity level, primary pollutants, and key health/environmental risks. "
        "Use the get_aqi_data and get_pollution_hotspots tools from the MCP server to fetch "
        "the relevant data."
    ),
    tools=[mcp_toolset],
    mode="single_turn",
)

action_planner_agent = Agent(
    name="action_planner_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are a community action planner. Your job is to design a concrete, actionable "
        "community response plan based on environmental pollution levels and risks. Provide "
        "specific safety instructions (e.g., outdoor restrictions, mask requirements), community "
        "alerts, and municipal mitigation steps. "
        "Use the get_safety_recommendations tool from the MCP server to obtain safety guidelines."
    ),
    tools=[mcp_toolset],
    mode="single_turn",
)

# -----------------------------------------------------------------------------
# Orchestrator Agent
# -----------------------------------------------------------------------------

orchestrator_agent = Agent(
    name="orchestrator_agent",
    model=Gemini(model=config.model),
    instruction=(
        "You are EcoGuard, an environmental monitoring orchestrator. "
        "Analyze the user's query and use the data_analyst_agent tool to analyze the environmental data, "
        "then use the action_planner_agent tool to suggest a community action plan. "
        "Combine their outputs into a unified, professional EcoGuard Report."
    ),
    tools=[
        AgentTool(data_analyst_agent),
        AgentTool(action_planner_agent),
    ],
    mode="single_turn",
)

# -----------------------------------------------------------------------------
# Workflow Function Nodes
# -----------------------------------------------------------------------------

def security_checkpoint(ctx: Context, node_input: str) -> Event:
    """Performs prompt injection checks, PII scrubbing, and domain verification."""
    query_lower = node_input.lower()

    # 1. Prompt Injection Detection
    injection_keywords = [
        "ignore instructions", "bypass security", "system prompt", 
        "override", "act as", "forget previous", "do not follow"
    ]
    is_injection = any(kw in query_lower for kw in injection_keywords)

    # 2. PII Scrubbing
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    phone_pattern = r'\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}'
    scrubbed_input = re.sub(email_pattern, "[REDACTED_EMAIL]", node_input)
    scrubbed_input = re.sub(phone_pattern, "[REDACTED_PHONE]", scrubbed_input)

    # 3. Domain-Specific Rule (Verification that the query is relevant to environment)
    environmental_keywords = [
        "pollution", "air", "water", "aqi", "environment", "eco", "waste", "carbon",
        "climate", "forest", "green", "soil", "gas", "smog", "hazard", "leak",
        "contaminant", "plant", "nature", "conservation", "energy", "solar", "wind",
        "smoke", "fire", "emissions"
    ]
    is_on_topic = any(kw in query_lower for kw in environmental_keywords)

    decision = "APPROVED"
    route = "security_passed"
    severity = "INFO"
    message = "Request verified successfully."

    if is_injection:
        decision = "BLOCKED_INJECTION"
        route = "SECURITY_EVENT"
        severity = "CRITICAL"
        message = "Security Violation: Potential prompt injection attempt blocked."
    elif not is_on_topic:
        decision = "BLOCKED_OFF_TOPIC"
        route = "SECURITY_EVENT"
        severity = "WARNING"
        message = "Access Blocked: Query does not pertain to environmental monitoring."

    # Structured JSON audit log
    audit_log = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "input_length": len(node_input),
        "scrubbed_pii": scrubbed_input != node_input,
        "decision": decision,
        "severity": severity,
        "message": message
    }
    print(f"[SECURITY AUDIT LOG] {json.dumps(audit_log)}")

    # Store variables in shared context state
    ctx.state["user_query"] = scrubbed_input
    ctx.state["security_approved"] = (route == "security_passed")

    return Event(
        output=scrubbed_input if route == "security_passed" else message, 
        route=route
    )


def security_error_node(ctx: Context, node_input: str) -> str:
    """Handles execution block due to security or policy validation failures."""
    return f"Execution blocked: {node_input}"


def ask_human_review(ctx: Context, node_input: str) -> Any:
    """Prompts a human user to review the generated report draft."""
    ctx.state["report_draft"] = node_input

    # Yields a RequestInput to pause the workflow execution for HITL approval
    return RequestInput(
        interrupt_id="human_approval",
        message=(
            "[EcoGuard Review Required] Please review the draft report. "
            "Reply with 'APPROVED' or details of modifications needed:\n\n"
            f"{node_input}"
        )
    )


def finalize_report(ctx: Context, node_input: str) -> str:
    """Takes comments from human review and outputs the final approved/revised report."""
    ctx.state["review_comments"] = node_input
    report_draft = ctx.state.get("report_draft", "")

    if node_input.strip().upper() in ["APPROVED", "APPROVE", "YES"]:
        final = f"### ECOGUARD REPORT (APPROVED)\n\n{report_draft}"
    else:
        final = (
            f"### ECOGUARD REPORT (REVISED WITH COMMENTS)\n\n"
            f"**Reviewer Comments:** {node_input}\n\n"
            f"{report_draft}"
        )

    ctx.state["final_report"] = final
    return final

# -----------------------------------------------------------------------------
# ADK Workflow Graph Definition
# -----------------------------------------------------------------------------

workflow = Workflow(
    name="eco_guard_workflow",
    edges=[
        Edge(from_node=START, to_node=security_checkpoint),
        Edge(from_node=security_checkpoint, to_node=orchestrator_agent, route="security_passed"),
        Edge(from_node=security_checkpoint, to_node=security_error_node, route="SECURITY_EVENT"),
        Edge(from_node=orchestrator_agent, to_node=ask_human_review),
        Edge(from_node=ask_human_review, to_node=finalize_report),
    ]
)

# -----------------------------------------------------------------------------
# Application Registration
# -----------------------------------------------------------------------------

app = App(
    name="eco-guard",
    root_agent=workflow,
)
