import { FormEvent, useEffect, useRef, useState } from "react";
import Core from "./components/Core";
import Settings from "./components/Settings";
import { api, Memory, Message } from "./services/api";

const TABS = ["Chat", "History", "Memory", "Settings"] as const;

export default function App() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Chat");
  const [chat, setChat] = useState<Message[]>([]);
  const [history, setHistory] = useState<Message[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [online, setOnline] = useState(false);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<number | null>(null);
  const [arm, setArm] = useState("");
  const session = useRef<string | null>(null);
  const end = useRef<HTMLDivElement>(null);

  const run = (job: () => Promise<unknown>) => { setError(""); return job().catch((e: Error) => setError(e.message)); };
  const load = () => run(async () => {
    if (tab === "History") setHistory(await api<Message[]>("/history"));
    if (tab === "Memory") setMemories(await api<Memory[]>("/memories"));
  });

  useEffect(() => { setArm(""); setEditing(null); setDraft(""); load(); }, [tab]);
  useEffect(() => { end.current?.scrollIntoView(); }, [chat]);
  useEffect(() => {
    const ping = () => api("/health").then(() => setOnline(true), () => setOnline(false));
    ping();
    const t = setInterval(ping, 5000);
    return () => clearInterval(t);
  }, []);

  function submit(e: FormEvent) {
    e.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;
    if (tab === "Memory") {
      run(async () => {
        await api(editing ? `/memories/${editing}` : "/memories", editing ? "PUT" : "POST", { text });
        setDraft(""); setEditing(null); await load();
      });
      return;
    }
    setDraft(""); setBusy(true);
    setChat(c => [...c, { role: "user", content: text }]);
    run(async () => {
      const r = await api<{ session_id: string; reply: string }>("/chat", "POST", { message: text, session_id: session.current });
      session.current = r.session_id;
      setChat(c => [...c, { role: "assistant", content: r.reply }]);
    }).finally(() => setBusy(false));
  }

  // First click arms the button, second click deletes.
  const danger = (key: string, label: string, action: () => Promise<unknown>) => (
    <button className="quiet" onClick={() => arm === key ? run(async () => { await action(); setArm(""); await load(); }) : setArm(key)}>
      {arm === key ? `Confirm ${label.toLowerCase()}` : label}
    </button>
  );
  const bubble = (m: Message, i: number) => (
    <div key={i} className={`msg ${m.role}`}><b>{m.role === "user" ? "You" : "AURIX"}</b><p>{m.content}</p></div>
  );

  return (
    <div className="shell">
      <aside>
        <h1>AURIX</h1>
        <Core busy={busy} online={online} />
        <nav>{TABS.map(t => <button key={t} aria-current={t === tab} onClick={() => setTab(t)}>{t}</button>)}</nav>
      </aside>
      <main>
        <section>
          {tab === "Chat" && <>{chat.length ? chat.map(bubble) : <p>Ask a question, or say what you want remembered.</p>}<div ref={end} /></>}
          {tab === "History" && <>
            {history.length ? <>{history.map(bubble)}{danger("history", "Clear history", () => api("/history", "DELETE"))}</> : <p>No past conversations yet.</p>}
          </>}
          {tab === "Memory" && (memories.length ? memories.map(m => (
            <div key={m.id} className="row">
              <p>{m.text}</p>
              <button className="quiet" onClick={() => { setEditing(m.id); setDraft(m.text); }}>Edit</button>
              {danger(`m${m.id}`, "Delete", () => api(`/memories/${m.id}`, "DELETE"))}
            </div>
          )) : <p>Nothing saved yet. Add something AURIX should remember.</p>)}
          {tab === "Settings" && <Settings />}
        </section>
        {error && <p className="error" role="alert">{error}</p>}
        {(tab === "Chat" || tab === "Memory") && (
          <form onSubmit={submit}>
            <input value={draft} onChange={e => setDraft(e.target.value)} aria-label="Message"
              maxLength={tab === "Memory" ? 1000 : 4000}
              placeholder={tab === "Chat" ? "Message AURIX" : "Something to remember"} />
            <button disabled={busy}>{tab === "Chat" ? "Send" : editing ? "Save changes" : "Save memory"}</button>
          </form>
        )}
      </main>
    </div>
  );
}
