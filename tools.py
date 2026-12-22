import os
import sqlite3
import subprocess
import time
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus
import psutil
from memory import add_memory, search_memories, all_memories, delete_memory

# ================= ALLOWLIST =================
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


# ================= HELPERS =================
def clean_name(name: str) -> str:
    return name.strip().lower().replace(" ", "")


def is_running(process_name: str) -> bool:
    for process in psutil.process_iter(["name"]):
        name = process.info["name"]
        if name and name.lower() == process_name.lower():
            return True
    return False


# ================= CONFIRMATION =================
def typed_confirm(question: str) -> bool:
    answer = input(f"[Safety check] {question} (yes/no): ")
    return answer.strip().lower() in ["yes", "y"]


confirm = typed_confirm   # luffy.py can swap this for a voice version
# ================= SYSTEM CHECKS =================
def check_cpu() -> str:
    return f"CPU usage is {psutil.cpu_percent(interval=1)}%."


def check_ram() -> str:
    ram = psutil.virtual_memory()
    used_gb = ram.used / (1024 ** 3)
    total_gb = ram.total / (1024 ** 3)
    return f"RAM: {used_gb:.1f} GB used out of {total_gb:.1f} GB ({ram.percent}%)."


def check_battery() -> str:
    battery = psutil.sensors_battery()
    if battery is None:

        return "Battery information is not available."
    status = "charging" if battery.power_plugged else "not charging"
    return f"Battery is at {battery.percent:.0f}% and {status}."


def check_storage() -> str:
    disk = psutil.disk_usage("C:\\")
    free_gb = disk.free / (1024 ** 3)
    total_gb = disk.total / (1024 ** 3)
    return f"C drive: {free_gb:.0f} GB free out of {total_gb:.0f} GB."


def check_gpu() -> str:
    try:
        output = subprocess.run(
            ["nvidia-smi",

             "--query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        name, used, total, usage, temp = [x.strip() for x in output.stdout.strip().split(",")]
        return f"GPU {name}: {usage}% busy, {used} MB of {total} MB VRAM used, temperature {temp} C."
    except Exception:
        return "GPU information is not available."


SYSTEM_CHECKS = {
    "cpu": check_cpu,
    "ram": check_ram,
    "gpu": check_gpu,
    "battery": check_battery,
    "storage": check_storage,

}


# ================= TOOL 1: SYSTEM INFO =================
def get_system_info(component: str) -> str:
    """
    Get health information about this laptop.

    Args:
        component: What to check. Must be one of: cpu, ram, gpu, battery, storage, all.

    Returns:
        A short text with the requested system information.
    """
    part = clean_name(component)
    if part == "memory":

        part = "ram"

    if part == "all":
        return " ".join(check() for check in SYSTEM_CHECKS.values())

    if part not in SYSTEM_CHECKS:
        return f"I cannot check '{component}'. I can check: cpu, ram, gpu, battery, storage, all."

    return SYSTEM_CHECKS[part]()


# ================= TOOL 2: OPEN APP =================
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


# ================= TOOL 3: CLOSE APP =================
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


        if not confirm(f"Close {app_name}? Unsaved work may be lost."):
         return f"Akash chose NOT to close {app_name}. It is still open, exactly as he wanted."

    subprocess.run(["taskkill", "/IM", process_name], capture_output=True)
    time.sleep(2)

    if is_running(process_name):
        return f"I asked {app_name} to close, but it is still open. It may be asking Akash to save his work."
    return f"{app_name} is now closed."

# ================= FILE SEARCH SETTINGS =================
HOME = Path.home()

SEARCH_FOLDERS = [
    HOME / "Desktop",
    HOME / "Documents",
    HOME / "Downloads",
    HOME / "OneDrive" / "Desktop",
    HOME / "OneDrive" / "Documents",
    Path("C:/Projects"),
]

SKIP_FOLDERS = {"venv", ".venv", "node_modules", ".git", "__pycache__"}

BLOCKED_EXTENSIONS = {".exe", ".bat", ".cmd", ".ps1", ".vbs", ".msi", ".js", ".lnk", ".scr", ".com"}


MAX_DEPTH = 4


def simplify(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def is_allowed_path(path: Path) -> bool:
    path = path.resolve()
    for folder in SEARCH_FOLDERS:
        if folder.exists() and path.is_relative_to(folder.resolve()):
            return True
    return False


# ================= TOOL 4: FIND FILES =================

def find_files(name: str) -> str:
    """
    Search Akash's Desktop, Documents, Downloads and Projects folders for files or folders by name.

    Args:
        name: Part of the file or folder name to search for, for example "rc garage" or "resume".

    Returns:
        Up to 5 matching full paths, folders first.
    """
    target = simplify(name)
    if not target:
        return "Please tell me what name to search for."

    folders_found = []
    files_found = []


    for base in SEARCH_FOLDERS:
        if not base.exists():
            continue
        base_depth = len(base.parts)

        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_FOLDERS and not d.startswith(".")]

            for d in dirs:
                if target in simplify(d):
                    folders_found.append(str(Path(root) / d))
            for f in files:
                if target in simplify(f):
                    files_found.append(str(Path(root) / f))


            if len(Path(root).parts) - base_depth >= MAX_DEPTH:
                dirs[:] = []

    results = list(dict.fromkeys(folders_found + files_found))[:5]
    if not results:
        return f"No files or folders matching '{name}' were found in Desktop, Documents, Downloads or Projects."
    return "Found: " + " | ".join(results)


# ================= TOOL 5: OPEN PATH =================
def open_path(path: str) -> str:
    """
    Open a file or folder. Use the full path exactly as returned by find_files.

    Args:
        path: The full path of the file or folder to open.


    Returns:
        A message saying whether it was opened.
    """
    p = Path(path)
    if not p.exists():
        return f"The path '{path}' does not exist."
    if not is_allowed_path(p):
        return "That path is outside the allowed folders, so I did not open it."
    if p.is_file() and p.suffix.lower() in BLOCKED_EXTENSIONS:
        return f"'{p.name}' is a program or script file. For safety I do not open those."

    os.startfile(p)
    return f"Opened {p.name}."

# ================= TASK DATABASE =================
DB_PATH = Path(__file__).parent / "luffy.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            due_date TEXT,
            done INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)
    return conn


# ================= TOOL 6: ADD TASK =================
def add_task(title: str, due_date: str = "") -> str:
    """
    Save a new task or reminder for Akash.

    Args:
        title: What the task is, for example "Finish Gen AI assignment".
        due_date: The date in YYYY-MM-DD format. Leave empty if Akash did not give a date.

    Returns:
        A message confirming the task was saved.
    """
    title = title.strip()
    if not title:
        return "The task title is empty, so nothing was saved."

    if due_date:
        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            return f"'{due_date}' is not a valid date. It must be YYYY-MM-DD."

    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO tasks (title, due_date, created_at) VALUES (?, ?, ?)",
        (title, due_date or None, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    task_id = cursor.lastrowid
    conn.close()

    when = f" (due {due_date})" if due_date else " (no date)"
    return f"Saved task {task_id}: {title}{when}."


# ================= TOOL 7: LIST TASKS =================
def list_tasks(when: str = "today") -> str:
    """
    List Akash's pending (not done) tasks.

    Args:
        when: Which tasks to show. Must be one of: today, tomorrow, all. "today" also includes overdue tasks.

    Returns:
        The pending tasks with their numbers and dates.
    """
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    choice = clean_name(when)

    conn = get_db()
    if choice == "today":
        rows = conn.execute(
            "SELECT id, title, due_date FROM tasks WHERE done = 0 AND due_date IS NOT NULL AND due_date <= ? ORDER BY due_date",
            (today,),
        ).fetchall()
    elif choice == "tomorrow":
        rows = conn.execute(
            "SELECT id, title, due_date FROM tasks WHERE done = 0 AND due_date = ?",
            (tomorrow,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, title, due_date FROM tasks WHERE done = 0 ORDER BY due_date IS NULL, due_date"
        ).fetchall()
    conn.close()

    if not rows:
        return f"No pending tasks for {when}."

    lines = []
    for task_id, title, due in rows:
        if due and due < today:
            lines.append(f"[{task_id}] {title} (OVERDUE, was due {due})")
        elif due:
            lines.append(f"[{task_id}] {title} (due {due})")
        else:
            lines.append(f"[{task_id}] {title} (no date)")
    return "Pending tasks: " + " | ".join(lines)


# ================= TOOL 8: COMPLETE TASK =================
def complete_task(task_id: int) -> str:
    """
    Mark a task as done. Use the task number shown by list_tasks.

    Args:
        task_id: The number of the task to mark as done.

    Returns:
        A message saying whether the task was marked as done.
    """
    try:
        task_id = int(task_id)
    except (TypeError, ValueError):
        return f"'{task_id}' is not a valid task number."

    conn = get_db()
    row = conn.execute("SELECT title FROM tasks WHERE id = ? AND done = 0", (task_id,)).fetchone()
    if row is None:
        conn.close()
        return f"There is no pending task with number {task_id}."

    conn.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return f"Marked task {task_id} as done: {row[0]}."

# ================= TOOL 9: DATE AND TIME =================
def get_datetime() -> str:
    """
    Get the current date, day of the week and time. Use this whenever Akash asks about the time, date or day.

    Returns:
        The current date and time.
    """
    now = datetime.now()
    return now.strftime("It is %I:%M %p on %A, %d %B %Y.")


# ================= TOOL 10: OPEN WEBSITE =================
ALLOWED_SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",

    "github": "https://github.com",
    "linkedin": "https://www.linkedin.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
}

SEARCH_URLS = {
    "youtube": "https://www.youtube.com/results?search_query=",
    "google": "https://www.google.com/search?q=",
}


def open_website(site: str, search: str = "") -> str:
    """
    Open a website in the browser. Can also search on YouTube or Google.


    Args:
        site: The website to open. Must be one of: youtube, google, github, linkedin, gmail, chatgpt.
        search: Optional search words. Only works with youtube or google. Leave empty to just open the site.

    Returns:
        A message saying whether the website was opened.
    """
    name = clean_name(site)
    if name not in ALLOWED_SITES:
        return f"'{site}' is not in the allowed websites list, so I did not open it."

    if search.strip():
        if name not in SEARCH_URLS:
            return f"I can only search on youtube or google, not {site}."
        url = SEARCH_URLS[name] + quote_plus(search.strip())
        webbrowser.open(url)

        return f"Searched {site} for '{search}'."

    webbrowser.open(ALLOWED_SITES[name])
    return f"Opened {site}."

# ================= MEMORY TOOLS =================
DUPLICATE_SCORE = 0.92


def remember_fact(fact: str) -> str:
    """
    Save an important fact about Akash to long-term memory, so LUFFY remembers it forever.
    Use this when Akash says "remember that..." or shares personal info he wants kept.

    Args:
        fact: The fact as one full sentence about Akash, for example "Akash's favourite food is biryani."

    Returns:
        A message saying whether the fact was saved.
    """
    fact = fact.strip()
    if len(fact) < 5:
        return "The fact is too short, so nothing was saved."

    similar = search_memories(fact, top_k=1, min_score=DUPLICATE_SCORE)
    if similar:
        return f"I already remember this: {similar[0][2]}"

    memory_id = add_memory(fact)
    return f"Saved memory {memory_id}: {fact}"


def search_memory(question: str) -> str:
    """
    Search LUFFY's long-term memory for facts about Akash.
    Use this for personal questions, like his birthday, likes, preferences or projects.

    Args:
        question: What to look for, for example "Akash's birthday".

    Returns:
        The relevant memories, or a message saying nothing was found.
    """
    results = search_memories(question)
    if not results:
        return "No relevant memories found. Do not guess. Tell Akash you don't know yet."
    return "Relevant memories: " + " | ".join(f"[{mid}] {text}" for _, mid, text in results)


def list_memories() -> str:
    """
    List everything LUFFY remembers about Akash, with memory numbers.
    Use this when Akash asks "what do you know about me?" or before forgetting a memory.

    Returns:
        All saved memories with their numbers.
    """
    rows = all_memories()
    if not rows:
        return "I don't have any memories saved yet."
    return "All memories: " + " | ".join(f"[{mid}] {text}" for mid, text in rows)


def forget_memory(memory_id: int) -> str:
    """
    Permanently delete one memory by its number. Use list_memories first to find the number.

    Args:
        memory_id: The number of the memory to delete.

    Returns:
        A message saying whether the memory was deleted.
    """
    try:
        memory_id = int(memory_id)
    except (TypeError, ValueError):
        return f"'{memory_id}' is not a valid memory number."

    memories = dict(all_memories())
    if memory_id not in memories:
        return f"There is no memory with number {memory_id}."

    if not confirm(f"Forget this memory: {memories[memory_id]}?"):
        return "Akash chose NOT to delete it. The memory is kept."

    delete_memory(memory_id)
    return f"Forgot memory {memory_id}."


# ================= TOOL 15: DAYS UNTIL =================
def days_until(month: int, day: int) -> str:
    """
    Count exactly how many days are left until a date that repeats every year,
    like a birthday or a festival. Always use this instead of calculating days yourself.

    Args:
        month: Month number, 1 to 12. For example June is 6.
        day: Day of the month, 1 to 31.

    Returns:
        The exact number of days left and the date.
    """
    try:
        month, day = int(month), int(day)
        today = date.today()
        target = date(today.year, month, day)
        if target < today:
            target = date(today.year + 1, month, day)
    except (TypeError, ValueError):
        return f"Day {day} of month {month} is not a valid date."

    days = (target - today).days
    if days == 0:
        return "That date is today!"
    return f"{days} days left until {target.strftime('%A, %d %B %Y')}."

# ================= TOOL REGISTRY =================
TOOLS = [get_system_info, open_app, close_app, find_files, open_path,
         add_task, list_tasks, complete_task, get_datetime, open_website,
         remember_fact, search_memory, list_memories, forget_memory, days_until]
AVAILABLE_TOOLS = {tool.__name__: tool for tool in TOOLS}