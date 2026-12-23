import "./Bubble.css";
import denDenMushi from "../assets/den-den-mushi.png";

const LABELS = {
  sleeping: "LUFFY is sleeping. Click to open",
  listening: "LUFFY is listening",
  thinking: "LUFFY is thinking",
  speaking: "LUFFY is speaking",
  asking: "LUFFY is waiting for yes or no",
};

export default function Bubble({ state = "sleeping", muted = false, onClick }) {
  const label = muted
    ? "LUFFY microphone is muted. Click to open"
    : LABELS[state];

  return (
    <button
      type="button"
      className={`bubble bubble-${state}${muted ? " bubble-muted" : ""}`}
      aria-label={label}
      onClick={onClick}
    >
      <img
        className="bubble-compass"
        aria-hidden="true"
        draggable={false}
        src={denDenMushi}
        alt=""
        width="58"
        height="58"
      />

      {muted && (
        <span className="bubble-muted-badge" aria-hidden="true">
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="#1A0F0E"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M9 9v3a3 3 0 0 0 5.1 2.1" />
            <path d="M15 9.3V5a3 3 0 0 0-5.7-1.3" />
            <path d="M19 11a7 7 0 0 1-1.1 3.8M5 11a7 7 0 0 0 11.2 5.6" />
            <path d="M12 18v3" />
            <path d="M3 3l18 18" />
          </svg>
        </span>
      )}
    </button>
  );
}
