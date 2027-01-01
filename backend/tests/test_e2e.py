import asyncio, sys, tempfile, unittest
from pathlib import Path
from app.agents.executor import run_plan
from app.agents.planner import validate
from app.core.conversation import ConversationManager
from app.memory.store import MemoryStore

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import backup

class Fake:
    async def generate(self, system, messages):
        return "You like tea." if "green tea" in system else "Hello."

class EndToEnd(unittest.TestCase):
    def test_remember_restart_backup_and_agent(self):
        with tempfile.TemporaryDirectory() as d:
            data, restored = Path(d) / "data", Path(d) / "restored"
            first = MemoryStore(data / "aurix.db")
            asyncio.run(ConversationManager(Fake(), store=first).chat("remember that I like green tea"))
            first.db.close()
            backup.restore(backup.save(data, Path(d) / "b"), restored)
            store = MemoryStore(restored / "aurix.db")
            _, reply = asyncio.run(ConversationManager(Fake(), store=store).chat("which tea?"))
            store.db.close()
            self.assertEqual(reply, "You like tea.")
            steps = validate('[{"tool":"ask","arg":"x"},{"tool":"save_note","arg":"n"}]')
            out = run_plan(steps, None, lambda t: reply, lambda: False, lambda m: None, Path(d) / "notes")
            self.assertIn("Done", out)
