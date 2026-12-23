const { contextBridge, ipcRenderer } = require("electron");

// Listen for a message from Electron. Returns a function to stop listening.
function listen(channel, callback) {
  const listener = () => callback();
  ipcRenderer.on(channel, listener);
  return () => ipcRenderer.removeListener(channel, listener);
}

// The ONLY things React is allowed to ask Electron for
contextBridge.exposeInMainWorld("luffyApp", {
  setMode: (mode) => ipcRenderer.send("set-mode", mode),
  setClickThrough: (through) => ipcRenderer.send("set-clickthrough", through),
  dragStart: () => ipcRenderer.send("drag-start"),
  dragEnd: () => ipcRenderer.send("drag-end"),
  showMenu: () => ipcRenderer.send("show-menu"),
  onBlur: (callback) => listen("window-blur", callback),
  onMenuOpen: (callback) => listen("menu-open", callback),
});
