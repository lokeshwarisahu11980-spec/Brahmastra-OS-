// Plain HTTPS works on networks that do not allow a WebSocket upgrade.
// noVNC accepts a WebSocket-like byte stream. Writes must stay in order.
export async function request(action, id, body, abort = new AbortController()) {
  const headers = { "X-Aether": "console" };
  if (id) headers["X-Session"] = id;
  const deadline = setTimeout(() => abort.abort(), ["boot", "restart"].includes(action) ? 80000 : 16000);
  try {
    const r = await fetch("console/" + action, {
      method: "POST",
      headers,
      body,
      signal: abort.signal,
      cache: "no-store",
      redirect: "error",
    });
    if (r.status === 401) location.replace("/login");
    if (!r.ok)
      throw new Error("Console " + action + " failed (" + r.status + ")");
    if (action === "read") return r.arrayBuffer();
    if (r.status !== 204) return await r.json();
  } finally {
    clearTimeout(deadline);
  }
}

export class HTTPChannel {
  constructor() {
    this.binaryType = "arraybuffer";
    this.protocol = "";
    this.readyState = 0;
    this.onopen = this.onerror = this.onmessage = this.onclose = null;
    this.pending = [];
    this.connect();
  }
  async connect() {
    try {
      this.id = (await request("open")).id;
      if (this.readyState !== 0) {
        request("close", this.id).catch(() => {});
        return;
      }
      this.readyState = 1;
      this.onopen?.();
      while (this.readyState === 1) {
        const data = await request("read", this.id);
        if (this.readyState === 1 && data.byteLength)
          this.onmessage?.({ data });
      }
    } catch {
      this.close();
    }
  }
  send(bytes) {
    if (this.readyState !== 1) return;
    // noVNC reuses its outgoing buffer immediately.
    this.pending.push(bytes.slice());
    if (!this.sending) {
      this.sending = true;
      queueMicrotask(() => this.flush());
    }
  }
  async flush() {
    try {
      while (this.pending.length && this.readyState === 1) {
        const bytes = new Blob(this.pending);
        this.pending = [];
        await request("write", this.id, bytes);
      }
    } catch {
      this.close();
    } finally {
      this.sending = false;
    }
  }
  close() {
    if (this.readyState === 3) return;
    this.readyState = 3;
    if (this.id) request("close", this.id).catch(() => {});
    queueMicrotask(() =>
      this.onclose?.({ code: 1000, reason: "Session closed" }),
    );
  }
}
