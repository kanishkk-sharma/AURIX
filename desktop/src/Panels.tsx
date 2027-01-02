import { useEffect, useState } from "react";

export const TABS = ["History", "Memory", "Activity", "Permissions"];
const PATHS: Record<string, string> = {
  History: "/history", Memory: "/memories", Activity: "/activity", Permissions: "/permissions",
};

export default function Panel({ tab }: { tab: string }) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const [draft, setDraft] = useState("");

  async function call(path: string, body?: object) {
    const r = await fetch(path, body && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    const json = await r.json();
    if (!r.ok) throw new Error(json.detail ?? `HTTP ${r.status}`);
    return json;
  }
  const load = () => call(PATHS[tab]).then(setData).catch((e) => setError(e.message));
  const change = (path: string, body: object) =>
    call(path, body).then(() => { setError(""); return load(); }).catch((e) => setError(String(e.message)));
  useEffect(() => { load(); }, []);

  if (!data) return <div className="chat">{error || "Loading..."}</div>;
  return (
    <div className="chat">
      {error && <div className="bubble error">{error}</div>}
      {tab === "History" && <>
        <button onClick={() => confirm("Delete all history?") && change("/history/clear", {})}>Clear history</button>
        {data.map((m: any, i: number) => <div key={i} className="row"><small>{m.time} {m.role}</small><span>{m.text}</span></div>)}
      </>}
      {tab === "Memory" && <>
        <label className="row"><input type="checkbox" checked={data.enabled}
          onChange={(e) => change("/memories/enabled", { enabled: e.target.checked })} />Memory on</label>
        <div className="input">
          <input value={draft} maxLength={300} placeholder="New memory" onChange={(e) => setDraft(e.target.value)} />
          <button onClick={() => change("/memories", { text: draft }).then(() => setDraft(""))}>Add</button>
        </div>
        {data.items.map((m: any) => <div key={m.id} className="row">
          <span>{m.text}</span>
          <button onClick={() => { const text = prompt("Edit memory", m.text); if (text) change("/memories", { id: m.id, text }); }}>Edit</button>
          <button onClick={() => confirm("Delete this memory?") && change("/memories", { id: m.id, delete: true })}>Delete</button>
        </div>)}
      </>}
      {tab === "Activity" && data.map((line: string, i: number) => <code key={i}>{line}</code>)}
      {tab === "Permissions" && data.map((p: any) => <label key={p.name} className="row">
        <input type="checkbox" checked={p.enabled}
          onChange={(e) => change("/permissions", { name: p.name, enabled: e.target.checked })} />
        {p.name.replaceAll("_", " ")}
      </label>)}
    </div>
  );
}
