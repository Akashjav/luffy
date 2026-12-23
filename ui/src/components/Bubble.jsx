import "./Bubble.css";

const LABELS = {
  sleeping: "LUFFY is sleeping. Click to open",
  listening: "LUFFY is listening",
  thinking: "LUFFY is thinking",
  speaking: "LUFFY is speaking",
  asking: "LUFFY is waiting for yes or no",
};

export default function Bubble({ state = "sleeping", onClick }) {
  return (
    <button
      type="button"
      className={`bubble bubble-${state}`}
      aria-label={LABELS[state]}
      onClick={onClick}
    >
      <svg
        aria-hidden="true"
        width="44"
        height="44"
        viewBox="0 0 48 48"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <circle cx="24" cy="24" r="16" stroke="#F2B544" strokeWidth="2.5" />
        <path
          d="M24 10l4 14-4 14-4-14z"
          fill="#FF6B5B"
          stroke="#FF6B5B"
          strokeWidth="1.5"
        />
        <path
          d="M10 24l14-3 14 3-14 3z"
          fill="#F2B544"
          stroke="#F2B544"
          strokeWidth="1.5"
          opacity=".85"
        />
        <circle cx="24" cy="24" r="2.5" fill="#101D31" />
      </svg>
    </button>
  );
}
