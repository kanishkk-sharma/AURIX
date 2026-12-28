# Architecture (0.1)
HTTP (main.py) -> ConversationManager (core) -> LLMProvider (ai) -> OpenAI.
Providers implement `generate(system, messages)`, so Gemini or Claude can be added without touching the core.
The server binds to localhost and has no authentication; do not expose it.
