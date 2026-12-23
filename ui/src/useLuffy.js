import { useCallback, useEffect, useRef, useState } from "react";

const SERVER_URL = "ws://127.0.0.1:8765/ws";

export default function useLuffy() {
  const [status, setStatus] = useState("sleeping");
  const [messages, setMessages] = useState([]);
  const [connected, setConnected] = useState(false);
  const [muted, setMuted] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    let retryTimer;
    let stopped = false;

    function connect() {
      const ws = new WebSocket(SERVER_URL);
      wsRef.current = ws;

      ws.onopen = () => setConnected(true);

      ws.onmessage = (e) => {
        const event = JSON.parse(e.data);
        if (event.type === "status") setStatus(event.state);
        if (event.type === "muted") setMuted(!!event.value);
        if (event.type === "message") {
          setMessages((prev) => [...prev.slice(-49), event]); // keep the last 50
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (!stopped) retryTimer = setTimeout(connect, 2000); // try again in 2 s
      };
    }

    connect();

    return () => {
      stopped = true;
      clearTimeout(retryTimer);
      if (wsRef.current) wsRef.current.close();
    };
  }, []);

  // Send any message to the server. Returns true if it was sent.
  const send = useCallback((obj) => {
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return false;
    ws.send(JSON.stringify(obj));
    return true;
  }, []);

  const sendText = useCallback(
    (text) => send({ type: "user_text", text }),
    [send],
  );
  const toggleMute = useCallback(
    () => send({ type: "set_muted", muted: !muted }),
    [send, muted],
  );

  return { status, messages, connected, sendText, muted, toggleMute };
}
