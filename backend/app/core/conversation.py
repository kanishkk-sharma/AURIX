from collections import OrderedDict
from uuid import uuid4
from ..ai.base import LLMProvider
from ..ai.personality import SYSTEM_PROMPT

class ConversationManager:
    """Short-term memory only; cleared when the server stops."""
    def __init__(self, provider: LLMProvider, max_turns: int = 10, max_sessions: int = 50):
        self.provider, self.max_turns, self.max_sessions = provider, max_turns, max_sessions
        self.sessions: OrderedDict[str, list] = OrderedDict()

    async def chat(self, text: str, session_id: str | None = None) -> tuple[str, str]:
        sid = session_id or str(uuid4())
        user = {"role": "user", "content": text}
        reply = await self.provider.generate(SYSTEM_PROMPT, self.sessions.get(sid, []) + [user])
        history = self.sessions.get(sid, []) + [user, {"role": "assistant", "content": reply}]
        self.sessions[sid] = history[-2 * self.max_turns:]
        self.sessions.move_to_end(sid)
        while len(self.sessions) > self.max_sessions:
            self.sessions.popitem(last=False)
        return sid, reply
