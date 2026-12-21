import ollama
from datetime import date
from tools import TOOLS, AVAILABLE_TOOLS
from voice import listen, speak

MODEL = "qwen3.5:4b"
MAX_TOOL_STEPS = 5
EXIT_WORDS = ["bye", "goodbye", "bye luffy", "exit", "quit"]

today = date.today()

SYSTEM_PROMPT = f"""You are LUFFY, a helpful offline AI assistant on a laptop.
The user talking to you is Akash. You are LUFFY, not Akash. Call the user "Akash" or "captain".
Today's date is {today.isoformat()} ({today.strftime("%A")}).
Use tools when needed. You can use several tools one after another.
To open a project or file: first use find_files, then use open_path with the exact path it returned.
Only use a tool when the request really needs it. Never call extra tools that were not asked for.
If Akash asks for an app or website that is not in your list, do NOT use a different one instead. Just tell him it is not available.
Use get_datetime ONLY when Akash asks about the time, date or day.
You cannot see the screen or browser, so never describe what is showing on it.
For websites like YouTube or Google, use open_website, never open_path.

For tasks, always give dates as YYYY-MM-DD.
Akash may speak Tanglish: "innaiku" means today, "naalaikku" means tomorrow, "enna" means what.
Only say an action happened if the tool result says so.
Your replies are spoken aloud by a voice, so keep them short and natural (1-2 sentences).
Reply in plain text only: no markdown, no asterisks, no emojis, no lists."""

# ================= INTENT CHECK =================
GROUNDED_ARGS = {
    "open_app": "app_name",
    "close_app": "app_name",
    "open_website": "site",
}

ALIASES = {
    "google": ["search"],
    "chrome": ["browser"],
    "calculator": ["calc"],
}


def simplify(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def is_grounded(tool_name: str, args: dict, user_text: str) -> bool:
    """Check the app/site the AI chose was actually mentioned by Akash."""
    key = GROUNDED_ARGS.get(tool_name)
    if key is None:
        return True

    value = simplify(str(args.get(key, "")))
    said = simplify(user_text)
    if not value:
        return False

    names_to_check = [value] + ALIASES.get(value, [])
    return any(name in said for name in names_to_check)

def luffy_says(text: str):
    print(f"LUFFY: {text}\n")
    speak(text)


messages = [{"role": "system", "content": SYSTEM_PROMPT}]

luffy_says("LUFFY is ready, captain!")
print("Press Enter to talk, or type a message. Say or type 'bye' to exit.\n")


while True:
    typed = input("You (press Enter to speak): ").strip()

    if typed:
        user_input = typed
    else:
        user_input = listen()
        if not user_input:
            luffy_says("Sorry captain, I didn't catch that.")
            continue
        print(f"You said: {user_input}")

    words = user_input.lower().replace(",", " ").replace(".", " ").replace("!", " ").replace("?", " ").split()
    if words and words[-1] in EXIT_WORDS:
        luffy_says("See you, captain!")
        break


    messages.append({"role": "user", "content": user_input})

    response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS, think=False,
                           options={"temperature": 0.3})

    # ---------- AGENT LOOP ----------
    steps = 0
    while response.message.tool_calls and steps < MAX_TOOL_STEPS:
        steps += 1
        messages.append(response.message)

        for call in response.message.tool_calls:
            name = call.function.name
            args = call.function.arguments
            print(f"[Step {steps} | Tool: {name}  Arguments: {args}]")

            if name not in AVAILABLE_TOOLS:
                result = f"Tool '{name}' does not exist."
            elif not is_grounded(name, args, user_input):
                result = (f"BLOCKED: Akash did not ask for '{args}'. Do not substitute a "
                          f"different app or website. Tell Akash that what he asked for is not available.")
            else:
                result = AVAILABLE_TOOLS[name](**args)
            print(f"[Result: {result}]")

            messages.append({"role": "tool", "content": result, "tool_name": name})

        response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS, think=False,
                               options={"temperature": 0.3})
    reply = response.message.content
    messages.append({"role": "assistant", "content": reply})
    luffy_says(reply)