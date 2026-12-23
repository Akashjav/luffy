const {
  app,
  BrowserWindow,
  dialog,
  ipcMain,
  Menu,
  screen,
} = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

// ================= SETTINGS =================
// "npm run electron:dev" → Vite (live reload). Otherwise → the built UI from LUFFY's server.
const DEV = process.argv.includes("--dev");
const UI_URL = DEV ? "http://localhost:5173" : "http://127.0.0.1:8765/";

const PROJECT_DIR = path.join(__dirname, "..", ".."); // C:\Projects\luffy
const PYTHON = path.join(PROJECT_DIR, "venv", "Scripts", "python.exe"); // the venv's Python
const STATUS_URL = "http://127.0.0.1:8765/status";
const OLLAMA_MODEL = "qwen3.5:4b"; // must match luffy.py

const SIZES = {
  bubble: { width: 120, height: 120 },
  card: { width: 500, height: 220 },
  panel: { width: 440, height: 680 },
};
const BUBBLE_EDGE = 22; // must match the CSS
const BUBBLE_SIZE = 76;

let win;
let mode = "bubble";
let bubblePos = null;
let dragTimer = null;
let dragOffset = null;
let serverProcess = null; // the Python server, if WE started it
let quitting = false;

// ================= SERVER (child process) =================
async function serverIsUp() {
  try {
    const res = await fetch(STATUS_URL, { signal: AbortSignal.timeout(1000) });
    return res.ok;
  } catch {
    return false;
  }
}

async function startServer() {
  if (await serverIsUp()) return; // already running (e.g. from start_server.bat)

  const log = fs.createWriteStream(path.join(PROJECT_DIR, "luffy_server.log"), {
    flags: "w",
  });
  serverProcess = spawn(
    PYTHON,
    ["-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", "8765"],
    {
      cwd: PROJECT_DIR,
      windowsHide: true, // no black terminal window
      env: { ...process.env, PYTHONUNBUFFERED: "1", PYTHONIOENCODING: "utf-8" },
    },
  );
  serverProcess.stdout.pipe(log);
  serverProcess.stderr.pipe(log);

  let exited = false;
  serverProcess.on("exit", () => {
    exited = true;
    serverProcess = null;
  });

  // Wait up to 3 minutes for the models to load
  const deadline = Date.now() + 180000;
  while (Date.now() < deadline) {
    if (exited) throw new Error("The LUFFY server stopped while starting.");
    if (await serverIsUp()) return;
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  throw new Error("The LUFFY server took too long to start.");
}

async function stopServer() {
  // 1. Ask Ollama to unload the LLM, so the GPU memory is freed
  try {
    await fetch("http://127.0.0.1:11434/api/generate", {
      method: "POST",
      body: JSON.stringify({ model: OLLAMA_MODEL, keep_alive: 0 }),
      signal: AbortSignal.timeout(3000),
    });
  } catch {
    // Ollama not running: nothing to free
  }
  // 2. Stop the Python server
  if (serverProcess) serverProcess.kill();
}

// ================= WINDOW POSITION =================
function clampBubble(x, y) {
  const size = SIZES.bubble;
  const inner = size.width - BUBBLE_EDGE - BUBBLE_SIZE;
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
    win.setBounds({ ...bubblePos, ...SIZES.bubble });
    return;
  }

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

// ================= WINDOW =================
function createWindow() {
  const { workArea } = screen.getPrimaryDisplay();
  const size = SIZES.bubble;
  bubblePos = {
    x: workArea.x + workArea.width - size.width - 16,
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
      contextIsolation: true, // 🔐
      nodeIntegration: false,
      sandbox: true,
    },
  });

  win.setIgnoreMouseEvents(true, { forward: true });

  // 🔐 Never open other websites inside LUFFY's window
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (event) => event.preventDefault());

  win.on("blur", () => {
    stopDrag();
    win.webContents.send("window-blur");
  });

  win.loadFile(path.join(__dirname, "loading.html")); // grey "Loading" bubble first
}

// ================= MESSAGES FROM REACT =================
ipcMain.on("set-mode", (_event, newMode) => applyMode(newMode));

ipcMain.on("set-clickthrough", (_event, through) => {
  if (win) win.setIgnoreMouseEvents(!!through, { forward: true });
});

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

// ================= APP LIFE =================
app.whenReady().then(async () => {
  createWindow();
  try {
    await startServer();
    win.loadURL(UI_URL); // server is ready → show the real bubble
  } catch (error) {
    dialog.showErrorBox(
      "LUFFY could not start",
      `${error.message}\n\nDetails are in luffy_server.log inside ${PROJECT_DIR}`,
    );
    app.quit();
  }
});

// On quit: free the GPU and stop the server first, then close
app.on("before-quit", (event) => {
  if (quitting) return;
  event.preventDefault();
  quitting = true;
  stopServer().finally(() => app.exit(0));
});

app.on("window-all-closed", () => app.quit());
