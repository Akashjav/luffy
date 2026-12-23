import { useCallback, useEffect, useRef, useState } from "react";
import Bubble from "./components/Bubble";
import Panel from "./components/Panel";
import ReplyCard from "./components/ReplyCard";
import useLuffy from "./useLuffy";

const DRAG_THRESHOLD = 5; // pixels. Less than this = a click, more = a drag

export default function App() {
  const { status, messages, connected, sendText, muted, toggleMute } =
    useLuffy();
  const [showCard, setShowCard] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);
  const drag = useRef(null);

  const lastReply = [...messages].reverse().find((m) => m.role === "luffy");

  // Show the reply card while speaking; hide it 3 seconds after LUFFY stops
  useEffect(() => {
    if (status === "speaking") {
      setShowCard(true);
      return;
    }
    const timer = setTimeout(() => setShowCard(false), 3000);
    return () => clearTimeout(timer);
  }, [status]);

  const closePanel = useCallback(() => setPanelOpen(false), []);

  // Which mode are we in? Tell Electron so it can resize the window.
  const mode = panelOpen ? "panel" : showCard ? "card" : "bubble";
  useEffect(() => {
    window.luffyApp?.setMode(mode);
  }, [mode]);

  // CLICK-THROUGH: only the bubble, card and panel catch the mouse
  useEffect(() => {
    if (!window.luffyApp?.setClickThrough) return;
    let through = true;
    window.luffyApp.setClickThrough(true);

    function onMove(e) {
      const overLuffy = !!e.target.closest?.(
        ".bubble-spot, .panel, .reply-card",
      );
      if (overLuffy === !through) return; // nothing changed
      through = !overLuffy;
      window.luffyApp.setClickThrough(through);
    }

    window.addEventListener("mousemove", onMove);
    return () => window.removeEventListener("mousemove", onMove);
  }, []);

  // Clicked another app? Close the panel (like a normal popup)
  useEffect(() => {
    if (!window.luffyApp?.onBlur) return;
    return window.luffyApp.onBlur(() => setPanelOpen(false));
  }, []);

  // "Open LUFFY" chosen in the right-click menu
  useEffect(() => {
    if (!window.luffyApp?.onMenuOpen) return;
    return window.luffyApp.onMenuOpen(() => setPanelOpen(true));
  }, []);

  // "Mute microphone" chosen in the right-click menu
  useEffect(() => {
    if (!window.luffyApp?.onToggleMute) return;
    return window.luffyApp.onToggleMute(() => toggleMute());
  }, [toggleMute]);
  // In a normal browser (not Electron), show a fake desktop colour for testing
  useEffect(() => {
    if (!window.luffyApp) document.body.classList.add("browser-preview");
  }, []);

  // ---------- Click or drag the bubble ----------
  function onPointerDown(e) {
    if (e.button !== 0) return; // left mouse button only
    drag.current = { x: e.screenX, y: e.screenY, dragging: false };
    e.currentTarget.setPointerCapture(e.pointerId);
  }

  function onPointerMove(e) {
    const d = drag.current;
    if (!d || d.dragging) return;
    const distance = Math.abs(e.screenX - d.x) + Math.abs(e.screenY - d.y);
    if (distance < DRAG_THRESHOLD) return;
    d.dragging = true;
    setPanelOpen(false);
    setShowCard(false);
    window.luffyApp?.dragStart(); // Electron follows the mouse from now on
  }

  function finishPointer(isRelease) {
    const d = drag.current;
    drag.current = null;
    if (!d) return;
    if (d.dragging)
      window.luffyApp?.dragEnd(); // it was a drag → stop moving
    else if (isRelease) setPanelOpen((open) => !open); // it was a click → toggle the panel
  }

  // Keyboard users (Tab + Enter) still open the panel. e.detail === 0 means "not a mouse click"
  function onBubbleKeyClick(e) {
    if (e.detail === 0) setPanelOpen((open) => !open);
  }

  function onRightClick(e) {
    e.preventDefault();
    window.luffyApp?.showMenu(muted);
  }

  return (
    <div className="desktop">
      <Panel
        open={panelOpen}
        messages={messages}
        status={status}
        connected={connected}
        onClose={closePanel}
        onSend={sendText}
      />

      <ReplyCard text={lastReply?.text} visible={showCard && !panelOpen} />

      <div
        className="bubble-spot"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={() => finishPointer(true)}
        onPointerCancel={() => finishPointer(false)}
        onLostPointerCapture={() => finishPointer(false)}
        onContextMenu={onRightClick}
      >
        <Bubble state={status} muted={muted} onClick={onBubbleKeyClick} />
      </div>
    </div>
  );
}
