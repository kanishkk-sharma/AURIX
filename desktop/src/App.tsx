import { useEffect, useRef, useState } from "react";
import Panel, { TABS } from "./Panels";
import Voice from "./Voice";

type Message = { who: "you" | "draevik" | "error"; text: string; sources?: string[] };
type Status = { cpu_percent: number; total_bytes: number; used_bytes: number; automation: boolean };

async function api(path: string, body?: object) {
  const r = await fetch(path, body === undefined ? undefined : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : `HTTP ${r.status}`);
  return data;
}

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<string | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [tab, setTab] = useState("Chat");
  const session = useRef<string | null>(null);
  const end = useRef<HTMLDivElement>(null);

  const refresh = () => api("/system").then(setStatus).catch(() => setStatus(null));
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 5000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, pending]);

  const add = (m: Message) => setMessages((all) => [...all, m]);

  async function run(task: () => Promise<void>) {
    setBusy(true);
    try { await task(); }
    catch (e) { add({ who: "error", text: (e as Error).message }); }
    finally { setBusy(false); }
  }

  function send() {
    const message = text.trim();
    if (!message || busy) return;
    setText("");
    setPending(null);
    add({ who: "you", text: message });
    run(async () => {
      const data = await api("/chat", { message, session_id: session.current });
      session.current = data.session_id;
      add({ who: "draevik", text: data.reply, sources: data.sources });
      setPending(data.pending);
    });
  }

  function answer(approve: boolean) {
    setPending(null);
    run(async () => {
      const data = await api("/confirm", { session_id: session.current, approve });
      add({ who: "draevik", text: data.result });
    });
  }

  const stop = () => run(async () => {
    await api("/automation/stop", {});
    setPending(null);
    await refresh();
  });

  const state = !status ? "offline" : !status.automation ? "stopped"
    : busy ? "thinking" : pending ? "confirm" : "ready";
  const ram = status ? (status.used_bytes / status.total_bytes) * 100 : 0;

  return (
    <main>
      <aside>
        <h1>DRAEVIK</h1>
        <div className={`core ${state}`} aria-hidden="true"><i /><i /><i /></div>
        <p className="state">{state}</p>
        {[["CPU", status?.cpu_percent ?? 0], ["RAM", ram]].map(([name, value]) => (
          <label key={name}>{name} {Math.round(value as number)}%
            <progress max={100} value={value as number} />
          </label>
        ))}
        <button className="stop" onClick={stop} disabled={!status?.automation}>Emergency stop</button>
        {status && !status.automation && <small>Restart the server to re-enable actions.</small>}
      </aside>
      <section>
        <nav>
          {["Chat", ...TABS].map((t) => (
            <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>{t}</button>
          ))}
        </nav>
        {tab !== "Chat" ? <Panel key={tab} tab={tab} /> : <>
        <div className="chat" aria-live="polite">
          {messages.length === 0 && <p className="hint">Ask me something.</p>}
          {messages.map((m, i) => (
            <div key={i} className={`bubble ${m.who}`}>
              {m.text}
              {m.sources?.filter((u) => u.startsWith("https://")).map((u) => (
                <a key={u} href={u} target="_blank" rel="noreferrer">{u}</a>
              ))}
            </div>
          ))}
          {pending && (
            <div className="approve">
              <button onClick={() => answer(true)}>Confirm</button>
              <button onClick={() => answer(false)}>Cancel</button>
            </div>
          )}
          <div ref={end} />
        </div>
        <div className="input">
          <input value={text} maxLength={8000} placeholder="Message DRAEVIK" aria-label="Message"
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.nativeEvent.isComposing && send()} />
          <Voice onText={setText} onError={(e) => add({ who: "error", text: e })} />
          <button onClick={send} disabled={busy}>Send</button>
        </div>
        </>}
      </section>
    </main>
  );
}
