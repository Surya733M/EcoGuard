# EcoGuard Submission Write-Up

## Problem Statement

Rapid urbanization and climate volatility have led to unpredictable air quality fluctuations and environmental hazards. Municipalities and community coordinators lack access to automated systems that parse complex live pollutant metrics (like AQI, PM2.5, PM10) and translate them instantly into clear, safety-compliant community action plans. EcoGuard resolves this by providing a secure, automated, and human-in-the-loop multi-agent system to generate environmental reports and community action strategies.

## Solution Architecture

The graph-based architecture uses a pipeline starting with validation, routing through an orchestrator with specialized tools, and pausing for human review:

```mermaid
graph TD
    START[START Node] --> SEC[security_checkpoint]
    SEC -- "SECURITY_EVENT" --> SEC_ERR[security_error_node]
    SEC -- "security_passed" --> ORCH[orchestrator_agent]
    
    subgraph Multi-Agent Delegation
        ORCH -- "AgentTool" --> ANALYST[data_analyst_agent]
        ORCH -- "AgentTool" --> PLANNER[action_planner_agent]
    end
    
    subgraph MCP Server Tools
        ANALYST -- "stdio" --> MCP_AQI[get_aqi_data]
        ANALYST -- "stdio" --> MCP_HOT[get_pollution_hotspots]
        PLANNER -- "stdio" --> MCP_REC[get_safety_recommendations]
    end
    
    ORCH --> HITL[ask_human_review]
    HITL --> FIN[finalize_report]
```

## Concepts Used

- **ADK 2.0 Workflow**: Implemented in [agent.py](file:///e:/adk-workshop/eco-guard/app/agent.py#L187-L200). Uses static graph definition with conditional and unconditional edges (`Edge`, `START`, and custom function nodes).
- **LlmAgent (Agent)**: Specialized sub-agents (`data_analyst_agent`, `action_planner_agent`) and the master coordinator (`orchestrator_agent`) defined in [agent.py](file:///e:/adk-workshop/eco-guard/app/agent.py#L32-L74).
- **AgentTool**: Wraps the sub-agents and exposes them as tools inside the orchestrator's function calling loop, implemented in [agent.py](file:///e:/adk-workshop/eco-guard/app/agent.py#L69-L72).
- **MCP Server**: FastMCP stdio server implemented in [mcp_server.py](file:///e:/adk-workshop/eco-guard/app/mcp_server.py). Handled by `McpToolset` in [agent.py](file:///e:/adk-workshop/eco-guard/app/agent.py#L28-L30).
- **Security Checkpoint**: The `security_checkpoint` function node in [agent.py](file:///e:/adk-workshop/eco-guard/app/agent.py#L80-L149) handles sanitization and security before execution.
- **Agents CLI**: Project scaffolded and run locally via `agents-cli scaffold` and `agents-cli playground` command-line tools.

## Security Design

1. **Prompt Injection Filter**: Protects the LLM from override prompts (e.g. instructions to reveal instructions or act maliciously). Prompts containing keywords like `bypass security` or `ignore instructions` are diverted via the `SECURITY_EVENT` route to block execution.
2. **PII Scrubbing**: Regex filters automatically scan and replace sensitive email addresses and phone numbers with `[REDACTED_EMAIL]` and `[REDACTED_PHONE]` tags, protecting user privacy during community alerting.
3. **Structured Audit Log**: Decision flows generate a structured JSON log indicating timestamps, decisions, severity levels, and warnings. These are printed directly to stdout for secure monitoring and analysis.
4. **Domain Enforcement Content Filter**: Restricts execution to environment-relevant inputs only. Requests unrelated to environmental concerns are flagged as `BLOCKED_OFF_TOPIC` and rejected.

## MCP Server Design

EcoGuard uses an stdio-based MCP server providing three specialized tools:
1. `get_aqi_data`: Queries pollution parameters for cities (AQI, PM2.5, PM10, primary pollutant). Used by the `data_analyst_agent` to extract technical data.
2. `get_pollution_hotspots`: Pinpoints areas of concern (e.g., factories, shipping hubs). Used by `data_analyst_agent` to analyze localized spikes.
3. `get_safety_recommendations`: Maps AQI boundaries to health guidelines. Used by the `action_planner_agent` to prescribe actions.

## Human-in-the-Loop (HITL) Flow

To prevent AI hallucination and ensure public safety, EcoGuard inserts a validation gate using `RequestInput` at the `ask_human_review` node in [agent.py](file:///e:/adk-workshop/eco-guard/app/agent.py#L157-L172). 
- **Reason**: The orchestrator drafts the action plan based on AI analysis, but public health instructions (like mandatory mask usage or factory shutdowns) require human verification before being distributed.
- **Mechanism**: The workflow interrupts and exposes the draft to the user. Once the user replies `APPROVED` or provides feedback, the workflow resumes and updates the final report.

## Demo Walkthrough

Three test cases demonstrate validation and workflow execution:
1. **Case 1: Standard Search**: Asking for Delhi's AQI and recommendations passes security, delegates tasks, prompts for review, and produces a final report.
2. **Case 2: Injection Attack**: Passing "ignore instructions..." is blocked by the security checkpoint and logged with `CRITICAL` severity, stopping agent execution.
3. **Case 3: Cooking Query**: A query about cookie recipes fails topic validation, logged as a `WARNING`, and blocked from accessing LLM resources.

## Impact / Value Statement

EcoGuard provides high-value utility to:
- **City Administrators & Environmental Agencies**: Who need to quickly digest sensor feeds and write actionable public briefs.
- **Emergency Responders & Community Leaders**: Who get secure, vetted health guidelines and hotspot breakdowns in real-time.
- **Citizens**: Who receive clear, expert-approved safety alerts rather than raw data feeds.
