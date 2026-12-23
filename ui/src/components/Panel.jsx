import { useEffect, useRef, useState } from "react";
import "./Panel.css";

const WHO = { user: "You", luffy: "LUFFY", tool: "Tool" };

export default function Panel({
  open,
  messages,
  status,
  connected,
  onClose,
  onSend,
}) {
  const listRef = useRef(null);
  const [draft, setDraft] = useState("");

  // Always scroll to the newest message
  useEffect(() => {
    if (listRef.current)
      listRef.current.scrollTop = listRef.current.scrollHeight;
  }, [messages, open]);

  // Esc closes the panel
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  function handleSubmit(e) {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;
    if (onSend(text)) setDraft("");
  }

  if (!open) return null;

  return (
    <section className="panel" aria-label="LUFFY chat">
      <header className="panel-header">
        <span className="panel-title">LUFFY</span>
        <span className="panel-chip">
          <span className={`dot ${connected ? "dot-on" : "dot-off"}`} />
          {connected ? status : "offline"}
        </span>
        <button
          type="button"
          className="panel-min"
          aria-label="Minimise to bubble"
          onClick={onClose}
        >
          <svg
            aria-hidden="true"
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="#CFE0F5"
            strokeWidth="2"
            strokeLinecap="round"
          >
            <path d="M5 12h14" />
          </svg>
        </button>
      </header>

      <div className="panel-list" ref={listRef}>
        {messages.length === 0 && (
          <p className="panel-empty">
            No conversation yet. Say "Oi Luffy" or type below.
          </p>
        )}
        {messages.map((m, i) => (
          <div key={`${m.time}-${i}`} className={`msg msg-${m.role}`}>
            <div className="msg-who">{WHO[m.role] || m.role}</div>
            {m.text}
          </div>
        ))}
      </div>

      <form className="panel-form" onSubmit={handleSubmit}>
        <label htmlFor="luffy-input" className="visually-hidden">
          Type a message to LUFFY
        </label>
        <input
          id="luffy-input"
          className="panel-input"
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={
            connected ? "Type to LUFFY..." : "Waiting for LUFFY server..."
          }
          disabled={!connected}
          maxLength={500}
          autoFocus
        />
        <button
          type="submit"
          className="panel-send"
          aria-label="Send"
          disabled={!connected || !draft.trim()}
        >
          <svg
            aria-hidden="true"
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="#1A0F0E"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M5 12h14" />
            <path d="M13 6l6 6-6 6" />
          </svg>
        </button>
      </form>
    </section>
  );
}
