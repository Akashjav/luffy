import subprocess
import ollama
import psutil

MODEL = "qwen3.5:4b"

SYSTEM_PROMPT = """You are LUFFY, a helpful offline AI assistant on a laptop.
The user talking to you is Akash. You are LUFFY, not Akash. Call the user "Akash" or "captain".
Use tools when needed. Keep answers short (1-2 sentences).
Reply in plain text only: no markdown, no asterisks, no emojis."""


# ---------- TOOL 1: RAM ----------
def get_ram_usage() -> str:
    """
    Get the current RAM (memory) usage of this laptop.

    Returns:
        A short text with used RAM, total RAM and percentage.
    """
    ram = psutil.virtual_memory()
    used_gb = ram.used / (1024 ** 3)
    total_gb = ram.total / (1024 ** 3)
    return f"{used_gb:.1f} GB used out of {total_gb:.1f} GB ({ram.percent}%)"


# ---------- APP LISTS (allowlist) ----------
ALLOWED_APPS = {
    "chrome": "chrome",
    "notepad": "notepad",
    "calculator": "calc",
    "vscode": "code",
}

APP_PROCESSES = {
    "chrome": "chrome.exe",
    "notepad": "notepad.exe",
    "calculator": "Calculator.exe",
    "vscode": "Code.exe",
}


def clean_name(app_name: str) -> str:
    return app_name.strip().lower().replace(" ", "")


def is_running(process_name: str) -> bool:
    for process in psutil.process_iter(["name"]):
        name = process.info["name"]
        if name and name.lower() == process_name.lower():
            return True
    return False


# ---------- TOOL 2: OPEN APP ----------
def open_app(app_name: str) -> str:
    """
    Open an application on this laptop.

    Args:
        app_name: Name of the app to open. Must be one of: chrome, notepad, calculator, vscode.

    Returns:
        A message saying whether the app was opened.
    """
    app = clean_name(app_name)
    if app not in ALLOWED_APPS:
        return f"'{app_name}' is not in the allowed apps list, so I did not open it."

    subprocess.Popen(f'start "" {ALLOWED_APPS[app]}', shell=True)
    return f"Opened {app_name}."


# ---------- TOOL 3: CLOSE APP ----------
def close_app(app_name: str) -> str:
    """
    Close an application that is running on this laptop.

    Args:
        app_name: Name of the app to close. Must be one of: chrome, notepad, calculator, vscode.

    Returns:
        A message saying whether the app was closed.
    """
    app = clean_name(app_name)
    if app not in APP_PROCESSES:
        return f"'{app_name}' is not in the allowed apps list, so I did not close it."

    process_name = APP_PROCESSES[app]
    if not is_running(process_name):
        return f"{app_name} is not running right now."

    confirm = input(f"[Safety check] Close {app_name}? Unsaved work may be lost. (yes/no): ")
    if confirm.strip().lower() not in ["yes", "y"]:
        return f"Akash cancelled. {app_name} was not closed."

    subprocess.run(["taskkill", "/IM", process_name], capture_output=True)
    return f"Sent a close request to {app_name}."


available_tools = {
    "get_ram_usage": get_ram_usage,
    "open_app": open_app,
    "close_app": close_app,
}


# ---------- CHAT LOOP ----------
messages = [{"role": "system", "content": SYSTEM_PROMPT}]
print("LUFFY (tools mode) is ready! Type 'bye' to exit.\n")

while True:
    user_input = input("You: ")
    if user_input.strip().lower() in ["bye", "exit", "quit"]:
        print("LUFFY: See you, captain!")
        break

    messages.append({"role": "user", "content": user_input})

    response = ollama.chat(
        model=MODEL,
        messages=messages,
        tools=[get_ram_usage, open_app, close_app],
        think=False,
    )

    if response.message.tool_calls:
        messages.append(response.message)

        for call in response.message.tool_calls:
            name = call.function.name
            args = call.function.arguments
            print(f"[Tool: {name}  Arguments: {args}]")

            result = available_tools[name](**args)
            print(f"[Result: {result}]")

            messages.append({"role": "tool", "content": result, "tool_name": name})

        response = ollama.chat(model=MODEL, messages=messages, think=False)

    reply = response.message.content
    messages.append({"role": "assistant", "content": reply})
    print(f"LUFFY: {reply}\n")