const { app, BrowserWindow, ipcMain, Menu, screen } = require("electron");
const path = require("path");

const UI_URL = "http://localhost:5173";

// Window size for each mode
const SIZES = {
  bubble: { width: 120, height: 120 },
  card: { width: 500, height: 220 },
  panel: { width: 440, height: 680 },
};

// Where the bubble sits inside the window (must match the CSS: 22px from the edge, 76px wide)
const BUBBLE_EDGE = 22;
const BUBBLE_SIZE = 76;

let win;
let mode = "bubble";
let bubblePos = null; // top-left corner of the window in bubble mode
let dragTimer = null;
let dragOffset = null;

// Bubble mode: keep the BUBBLE itself on screen, so it can touch every edge
function clampBubble(x, y) {
  const size = SIZES.bubble;
  const inner = size.width - BUBBLE_EDGE - BUBBLE_SIZE; // empty space left/above the bubble
  const area = screen.getDisplayNearestPoint({
    x: x + size.width / 2,
    y: y + size.height / 2,
  }).workArea;
  return {
    x: Math.round(
      Math.min(
        Math.max(x, area.x - inner),
        area.x + area.width - size.width + BUBBLE_EDGE,
      ),
    ),
    y: Math.round(
      Math.min(
        Math.max(y, area.y - inner),
        area.y + area.height - size.height + BUBBLE_EDGE,
      ),
    ),
  };
}

// Card / panel mode: keep the whole window on screen
function keepOnScreen(bounds) {
  const area = screen.getDisplayMatching(bounds).workArea;
  const x = Math.min(
    Math.max(bounds.x, area.x),
    area.x + area.width - bounds.width,
  );
  const y = Math.min(
    Math.max(bounds.y, area.y),
    area.y + area.height - bounds.height,
  );
  return { ...bounds, x: Math.round(x), y: Math.round(y) };
}

function applyMode(newMode) {
  const size = SIZES[newMode];
  if (!win || !size) return;
  mode = newMode;

  if (newMode === "bubble") {
    win.setBounds({ ...bubblePos, ...SIZES.bubble }); // always the exact size
    return;
  }

  // Grow from the bubble's bottom-right corner
  const right = bubblePos.x + SIZES.bubble.width;
  const bottom = bubblePos.y + SIZES.bubble.height;
  win.setBounds(
    keepOnScreen({
      x: right - size.width,
      y: bottom - size.height,
      width: size.width,
      height: size.height,
    }),
  );

  if (newMode === "panel") win.focus();
}

function stopDrag() {
  clearInterval(dragTimer);
  dragTimer = null;
}

function createWindow() {
  const { workArea } = screen.getPrimaryDisplay();
  const size = SIZES.bubble;
  bubblePos = {
    x: workArea.x + workArea.width - size.width - 16, // bottom-right corner
    y: workArea.y + workArea.height - size.height - 16,
  };

  win = new BrowserWindow({
    ...bubblePos,
    ...size,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    hasShadow: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true, // 🔐 React can't touch Node/Electron directly
      nodeIntegration: false,
      sandbox: true,
    },
  });

  // Start click-through: invisible areas let the mouse pass to the apps behind
  win.setIgnoreMouseEvents(true, { forward: true });

  // 🔐 Never open other websites inside LUFFY's window
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (event) => event.preventDefault());

  win.on("blur", () => {
    stopDrag();
    win.webContents.send("window-blur");
  });

  win.loadURL(UI_URL);
}

// React: change mode (bubble / card / panel)
ipcMain.on("set-mode", (_event, newMode) => applyMode(newMode));

// React: is the mouse over the bubble/card/panel (false) or over empty space (true)?
ipcMain.on("set-clickthrough", (_event, through) => {
  if (win) win.setIgnoreMouseEvents(!!through, { forward: true });
});

// React: start dragging → Electron moves the bubble under the mouse, 60 times a second
ipcMain.on("drag-start", () => {
  if (!win) return;
  if (mode !== "bubble") applyMode("bubble");
  const cursor = screen.getCursorScreenPoint();
  dragOffset = { x: cursor.x - bubblePos.x, y: cursor.y - bubblePos.y };
  stopDrag();
  dragTimer = setInterval(() => {
    const c = screen.getCursorScreenPoint();
    bubblePos = clampBubble(c.x - dragOffset.x, c.y - dragOffset.y);
    win.setBounds({ ...bubblePos, ...SIZES.bubble });
  }, 16);
});

ipcMain.on("drag-end", stopDrag);

// Right-click menu
ipcMain.on("show-menu", (_event, isMuted) => {
  if (!win) return;
  Menu.buildFromTemplate([
    { label: "Open LUFFY", click: () => win.webContents.send("menu-open") },
    {
      label: "Mute microphone",
      type: "checkbox",
      checked: !!isMuted,
      click: () => win.webContents.send("menu-toggle-mute"),
    },
    { type: "separator" },
    { label: "Quit LUFFY", click: () => app.quit() },
  ]).popup({ window: win });
});

app.whenReady().then(createWindow);
app.on("window-all-closed", () => app.quit());
