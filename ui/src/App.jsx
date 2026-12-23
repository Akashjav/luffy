import { useCallback, useEffect, useState } from "react";
import Bubble from "./components/Bubble";
import Panel from "./components/Panel";
import ReplyCard from "./components/ReplyCard";
import useLuffy from "./useLuffy";

export default function App() {
  const { status, messages, connected, sendText } = useLuffy();
  const [showCard, setShowCard] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);

  const lastReply = [...messages].reverse().find((m) => m.role === "luffy");

  useEffect(() => {
    if (status === "speaking") {
      setShowCard(true);
      return;
    }
    const timer = setTimeout(() => setShowCard(false), 3000);
    return () => clearTimeout(timer);
  }, [status]);

  const closePanel = useCallback(() => setPanelOpen(false), []);

  return (
    <div className="desktop">
      <Panel
        open={panelOpen}
        messages={messages}
        status={status}
        connected={connected}
        onSend={sendText}
      />

      <ReplyCard text={lastReply?.text} visible={showCard && !panelOpen} />

      <div className="bubble-spot">
        <Bubble state={status} onClick={() => setPanelOpen((open) => !open)} />
      </div>
    </div>
  );
}
