// noVNC reads these constants at import time, including for HTTPChannel.
// Provide them inside the viewer bundle without changing the browser globals.
export const WebSocket = globalThis.WebSocket ?? {
  CONNECTING: 0,
  OPEN: 1,
  CLOSING: 2,
  CLOSED: 3,
};
