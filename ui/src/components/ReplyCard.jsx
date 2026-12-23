import "./ReplyCard.css";

export default function ReplyCard({ text, visible }) {
  if (!visible || !text) return null;

  return (
    <div className="reply-card" role="status" aria-live="polite">
      <div className="reply-card-label">LUFFY</div>
      <div className="reply-card-text">{text}</div>
    </div>
  );
}
