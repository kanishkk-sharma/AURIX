# Agents (0.8)
Several actions in one request become one plan (2 to 6 steps), shown in full and
run only after Y. Stops at the first failure; nothing is retried or undone.
Emergency stop: POST /automation/stop. History: python -m app.agents
