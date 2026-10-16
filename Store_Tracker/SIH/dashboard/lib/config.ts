// Configuration for API and WebSocket endpoints
// Reads from NEXT_PUBLIC_API_URL and NEXT_PUBLIC_WS_URL if deployed,
// otherwise defaults gracefully to localhost:8000.

export const getApiBaseUrl = (): string => {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "");
  }
  if (typeof window !== "undefined" && window.location?.hostname) {
    const host = window.location.hostname === "localhost" ? "127.0.0.1" : window.location.hostname;
    return `http://${host}:8000`;
  }
  return "http://127.0.0.1:8000";
};

export const getWsUrl = (): string => {
  if (process.env.NEXT_PUBLIC_WS_URL) {
    return process.env.NEXT_PUBLIC_WS_URL;
  }
  if (process.env.NEXT_PUBLIC_API_URL) {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "");
    if (apiUrl.startsWith("https://")) {
      return apiUrl.replace("https://", "wss://") + "/ws/telemetry";
    }
    if (apiUrl.startsWith("http://")) {
      return apiUrl.replace("http://", "ws://") + "/ws/telemetry";
    }
  }
  if (typeof window !== "undefined" && window.location?.hostname) {
    const host = window.location.hostname === "localhost" ? "127.0.0.1" : window.location.hostname;
    return `ws://${host}:8000/ws/telemetry`;
  }
  return "ws://127.0.0.1:8000/ws/telemetry";
};
