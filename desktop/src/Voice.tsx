import { useEffect, useRef, useState } from "react";

export default function Voice({ onText, onError }: { onText: (t: string) => void; onError: (e: string) => void }) {
  const [state, setState] = useState<"idle" | "recording" | "working">("idle");
  const recorder = useRef<MediaRecorder | null>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  // Close the microphone if the user switches tabs.
  useEffect(() => () => { if (recorder.current?.state === "recording") recorder.current.stop(); }, []);

  async function start() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const audio = new AudioContext();
      const analyser = audio.createAnalyser();
      audio.createMediaStreamSource(stream).connect(analyser);
      const wave = new Uint8Array(analyser.fftSize);
      let frame = 0;
      const draw = () => {
        frame = requestAnimationFrame(draw);
        const ctx = canvas.current?.getContext("2d");
        if (!ctx) return;
        analyser.getByteTimeDomainData(wave);
        ctx.clearRect(0, 0, 140, 36);
        ctx.strokeStyle = "#39e6ff";
        ctx.beginPath();
        wave.forEach((v, i) => ctx.lineTo((i / wave.length) * 140, (v / 255) * 36));
        ctx.stroke();
      };
      draw();
      const chunks: Blob[] = [];
      const rec = new MediaRecorder(stream);
      rec.ondataavailable = (e) => chunks.push(e.data);
      rec.onstop = async () => {
        cancelAnimationFrame(frame);
        stream.getTracks().forEach((t) => t.stop());
        audio.close();
        setState("working");
        try {
          const r = await fetch("/voice/transcribe", { method: "POST", body: new Blob(chunks, { type: rec.mimeType }) });
          const data = await r.json();
          if (!r.ok) throw new Error(data.detail);
          onText(data.text);
        } catch (e) { onError((e as Error).message); }
        setState("idle");
      };
      recorder.current = rec;
      rec.start();
      setState("recording");
    } catch { onError("Microphone is not available or permission was denied."); }
  }

  return <>
    {state === "recording" && <canvas ref={canvas} width={140} height={36} />}
    <button disabled={state === "working"} onClick={() => state === "idle" ? start() : recorder.current?.stop()}>
      {state === "idle" ? "Mic" : state === "recording" ? "Stop mic" : "Transcribing..."}
    </button>
  </>;
}
