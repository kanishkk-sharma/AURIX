import asyncio, unittest
from app.ai.base import ProviderError
from app.core.conversation import ConversationManager

class Fake:
    fail = False
    async def generate(self, system, messages):
        if self.fail: raise ProviderError("down")
        return f"seen {len(messages)}"

class CoreTests(unittest.TestCase):
    def test_history_and_trimming(self):
        m = ConversationManager(Fake(), max_turns=2)
        sid, first = asyncio.run(m.chat("a"))
        self.assertEqual(first, "seen 1")
        self.assertEqual(asyncio.run(m.chat("b", sid))[1], "seen 3")
        asyncio.run(m.chat("c", sid))
        self.assertEqual(len(m.sessions[sid]), 4)

    def test_failure_stores_nothing(self):
        f = Fake(); f.fail = True
        m = ConversationManager(f)
        with self.assertRaises(ProviderError): asyncio.run(m.chat("a"))
        self.assertEqual(len(m.sessions), 0)

    def test_session_limit(self):
        m = ConversationManager(Fake(), max_sessions=1)
        for t in "ab": asyncio.run(m.chat(t))
        self.assertEqual(len(m.sessions), 1)
