import { useEffect, useRef, useState } from "react";
import { api } from "../services/api";

type Prefs = { voice: string; speed: number; volume: number; language: string; allowed: string[]; remote: boolean };
type Status = { disk_free_gb: number; ram_used_percent: number | null; provider: string; version: string };

const LABELS: Record<string, string> = {
  app: "Open applications", site: "Open websites", search: "Search the web in the browser",
  find: "Find files", folder: "Create folders", volume: "Change volume", screenshot: "Take screenshots",
  command: "Run approved system commands", save_note: "Save agent notes",
};

function MicCheck() {
  const [on, setOn] = useState(false);
  const [error, setError] = useState("");
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    if (!on) return;
    let stopped = false, frame = 0, stream: MediaStream | undefined;
    const audio = new AudioContext();
    navigator.mediaDevices.getUserMedia({ audio: true }).then(s => {
      if (stopped) return s.getTracks().forEach(t => t.stop());
      stream = s;
      const analyser = audio.createAnalyser();
      audio.createMediaStreamSource(s).connect(analyser);
      const data = new Uint8Array(analyser.fftSize);
      const draw = () => {
        const el = canvas.current!, g = el.getContext("2d")!;
        analyser.getByteTimeDomainData(data);
        g.clearRect(0, 0, el.width, el.height);
        g.strokeStyle = "#6ee7d8";
        g.beginPath();
        data.forEach((v, i) => g.lineTo((i / data.length) * el.width, (v / 255) * el.height));
        g.stroke();
        frame = requestAnimationFrame(draw);
      };
      draw();
    }).catch(() => { setError("Microphone blocked. Allow it in your browser, then try again."); setOn(false); });
    return () => { stopped = true; cancelAnimationFrame(frame); stream?.getTracks().forEach(t => t.stop()); audio.close(); };
  }, [on]);
  return (
    <>
      <button onClick={() => { setError(""); setOn(!on); }}>{on ? "Stop mic check" : "Check microphone"}</button>
      <canvas ref={canvas} width={600} height={80} style={{ display: "block", maxWidth: "100%" }} />
      {error && <p className="error">{error}</p>}
    </>
  );
}

export default function Settings() {
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [note, setNote] = useState("");

  useEffect(() => {
    api<Prefs>("/settings").then(setPrefs, e => setNote(e.message));
    const poll = () => api<Status>("/status").then(setStatus, () => setStatus(null));
    poll();
    const t = setInterval(poll, 5000);
    return () => clearInterval(t);
  }, []);

  if (!prefs) return <p>{note || "Loading settings"}</p>;
  const save = (next: Prefs, message: string) =>
    api("/settings", "PUT", next).then(() => { setPrefs(next); setNote(message); }, e => setNote(e.message));
  const set = (patch: Partial<Prefs>) => setPrefs({ ...prefs, ...patch });

  return (
    <>
      <h2>System</h2>
      <p>{status ? `AI: ${status.provider}. RAM in use: ${status.ram_used_percent ?? "unknown"}%. Free disk: ${status.disk_free_gb} GB. Version ${status.version}.` : "Status unavailable."}</p>
      <h2>Voice</h2>
      <p><label>Voice <select value={prefs.voice} onChange={e => set({ voice: e.target.value })}>
        {["en-IN-NeerjaNeural", "en-US-AriaNeural", "en-GB-SoniaNeural", "hi-IN-SwaraNeural"].map(v => <option key={v}>{v}</option>)}
      </select></label></p>
      <p><label>Speed {prefs.speed}% <input type="range" min={-50} max={100} value={prefs.speed} onChange={e => set({ speed: +e.target.value })} /></label></p>
      <p><label>Volume {prefs.volume}% <input type="range" min={-100} max={0} value={prefs.volume} onChange={e => set({ volume: +e.target.value })} /></label></p>
      <p><label>I speak <select value={prefs.language} onChange={e => set({ language: e.target.value })}>
        <option value="">Detect automatically</option><option value="en">English</option><option value="hi">Hindi</option>
      </select></label></p>
      <button onClick={() => save(prefs, "Saved. Restart the voice client to use new voice settings.")}>Save settings</button>
      <MicCheck />
      <h2>Permissions</h2>
      {Object.entries(LABELS).map(([key, label]) => (
        <p key={key}><label><input type="checkbox" checked={prefs.allowed.includes(key)} onChange={e =>
          save({ ...prefs, allowed: e.target.checked ? [...prefs.allowed, key] : prefs.allowed.filter(a => a !== key) }, "Permissions saved.")
        } /> {label}</label></p>
      ))}
      <p><label><input type="checkbox" checked={prefs.remote} onChange={e => save({ ...prefs, remote: e.target.checked }, "Remote setting saved.")} /> Allow commands from my phone</label></p>
      <button onClick={() => save({ ...prefs, allowed: [], remote: false }, "All actions blocked.")}>Block all actions</button>
      {note && <p role="status">{note}</p>}
    </>
  );
}
