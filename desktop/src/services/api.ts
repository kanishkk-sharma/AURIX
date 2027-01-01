export type Memory = { id: number; text: string };
export type Message = { role: string; content: string; at?: string };

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const r = await fetch("/api" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    const e = await r.json().catch(() => null);
    throw new Error(typeof e?.detail === "string" ? e.detail : "Can't reach AURIX. Is the server running?");
  }
  return (r.status === 204 ? undefined : await r.json()) as T;
}
