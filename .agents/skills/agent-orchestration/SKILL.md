---
name: agent-orchestration
description: Natural-language intent decomposition, DAG execution planning, schema validation, and recovery cascades.
---

# Agent Orchestration Skill

## Overview
Coordinates natural language user requests with deterministic tools. The AI Agent serves solely as an orchestration and planning engine.

## Guidelines
* **Deterministic Delegation:** Convert human intent into a structured execution DAG consisting of typed tool calls.
* **Confirmation Gates:** Trigger an interactive confirmation prompt whenever a destructive action (file deletion, overwriting, moving) is scheduled.
* **Stream Updates:** Provide real-time step-by-step progress reports to the user interface.
