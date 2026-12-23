import time
from datetime import date

import ollama

import tools
from tools import TOOLS, AVAILABLE_TOOLS
from memory import search_memories
from events import emit, typed_queue, muted

MODEL = "qwen3.5:4b"
MAX_TOOL_STEPS = 5
EXIT_WORDS = ["bye", "goodbye", "bye luffy", "exit", "quit"]
MODE = "wake"     # "wake" = say "Oi Luffy"  |  "keyboard" = press Enter or type
KEEP_ALIVE = -1   # keep the LLM loaded the whole time LUFFY runs
FAST_REPLIES = True   # speak simple tool results directly (skips the 2nd LLM call)
FAST_REPLY_TOOLS = {"open_app", "open_website", "get_datetime", "get_system_info", "days_until"}
REPLY_STYLE = "english"   # "match" = Tanglish reply when Akash uses Tanglish | "english" = always English

REPLY_RULES = {
    "english": "Always reply in English.",
    "match": """Reply in the same style Akash uses. If he speaks English, reply in English.
If he speaks Tanglish, reply in simple, casual Tanglish (Tamil words in English letters, mixed with English).
Tanglish reply style examples (copy the STYLE only, never copy these facts):
"Seri captain, Chrome open panniten!"
"Innaiku unakku rendu tasks irukku."
"Battery 80 percent irukku, captain. Charging la illa."
"Kavalai padadha captain, YouTube la One Piece song podren!"
""",
}

# ===== LOAD ORDER MATTERS: put the LLM on the GPU FIRST =====
print("Warming up LUFFY's brain (LLM gets the GPU first)...")
ollama.chat(model=MODEL, messages=[{"role": "user", "content": "hi"}], think=False,
            keep_alive=KEEP_ALIVE)
search_memories("warm up")

# Now load Whisper. It uses the GPU memory that is left over.
from voice import listen, speak, wait_for_wake_word, confirm_by_voice  # noqa: E402

def confirm_with_events(question: str) -> bool:
    emit("status", state="asking")
    emit("message", role="luffy", text=question)
    return confirm_by_voice(question)


if MODE == "wake":
    tools.confirm = confirm_with_events   # voice yes/no, and tell the UI
today = date.today()

SYSTEM_PROMPT = f"""You are LUFFY, a helpful offline AI assistant on a laptop.
The user talking to you is Akash. You are LUFFY, not Akash. Call the user "Akash" or "captain".
Today's date is {today.isoformat()} ({today.strftime("%A")}).
Use tools when needed. You can use several tools one after another.
To open a project or file: first use find_files, then use open_path with the exact path it returned.
Only use a tool when the request really needs it. Never call extra tools that were not asked for.
If Akash asks for an app or website that is not in your list, do NOT use a different one instead. Just tell him it is not available.
Use get_datetime ONLY when Akash asks about the time, date or day.
Never calculate dates or numbers yourself. For "how many days until...", use days_until.
You cannot see the screen or browser, so never describe what is showing on it.
For websites like YouTube or Google, use open_website, never open_path.
When Akash says "remember that...", use remember_fact. Write the fact as a full sentence about Akash.
Relevant facts about Akash from long-term memory may be given to you automatically. Use them when they help.
If they don't answer a personal question, you may use search_memory. If still nothing, say you don't know.

For tasks, always give dates as YYYY-MM-DD.
Akash often speaks Tanglish (Tamil words written in English letters). Tanglish glossary:
innaiku = today, naalaikku = tomorrow, nethu = yesterday, enna = what, en = my,
irukku = is there / have, pannu = do, panriya / panreya = can you do, open pannu = open,
close pannu = close, sollu = tell, paaru = check, venum = want, vendam = don't want,
evlo = how much, eppo = when, seri = okay, bored ah iruku = I am bored.
Examples of what Akash means:
"Chrome open pannu" means "Open Chrome".
"Innaiku enna tasks irukku?" means "What are my tasks for today?"
"En laptop RAM usage enna?" means "What is my RAM usage?"
"Naalaikku assignment mudikkanum nu remind pannu" means "Add a task for tomorrow: finish the assignment".
"Bored ah iruku, YouTube open panriya?" means "I'm bored, can you open YouTube?"
{REPLY_RULES[REPLY_STYLE]}
Only say an action happened if the tool result says so.
For general questions, fun facts, jokes or explanations, just answer from your own knowledge. They are not about Akash unless he says "about me".
When you say a date, say it in words, like "21 December", never like "2026-12-21".
For live information (RAM, CPU, GPU, battery, storage, time, tasks), ALWAYS call the tool again. Never reuse numbers from earlier in the chat.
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

# ================= RAG: AUTOMATIC MEMORY =================
def get_memory_context(user_text: str) -> str:
    """RETRIEVE: find memories related to what Akash just said."""
    start = time.perf_counter()
    results = search_memories(user_text)
    print(f"  [Memory {time.perf_counter() - start:.1f}s]")
    if not results:
        return ""

    for score, memory_id, text in results:
        print(f"[Memory used: {text} ({score:.2f})]")

    lines = "\n".join(f"- {text}" for _, _, text in results)
    return ("Relevant facts about Akash from long-term memory "
            "(use them only if they help answer):\n" + lines)


def with_memories(msgs: list, user_index: int, memory_context: str) -> list:
    """AUGMENT: add the memories just before Akash's latest message (for this question only)."""
    if not memory_context:
        return msgs
    memory_message = {"role": "system", "content": memory_context}
    return msgs[:user_index] + [memory_message] + msgs[user_index:]

# ================= LLM CALL (with timer) =================
def chat(msgs: list):
    start = time.perf_counter()
    response = ollama.chat(model=MODEL, messages=msgs, tools=TOOLS, think=False,
                           options={"temperature": 0.3}, keep_alive=KEEP_ALIVE)
    print(f"  [LLM {time.perf_counter() - start:.1f}s]")
    return response

def luffy_says(text: str):
    print(f"LUFFY: {text}\n")
    emit("message", role="luffy", text=text)
    emit("status", state="speaking")
    speak(text)



def get_user_input() -> str:
    emit("status", state="sleeping")

    if MODE == "keyboard":
        typed = input("You (press Enter to speak): ").strip()
        if typed:
            return typed
        emit("status", state="listening")
        return listen()

    while True:
        if not typed_queue.empty():            # a typed message is waiting
            return typed_queue.get()

        if muted.is_set():                     # mic is OFF: only typed messages
            time.sleep(0.2)
            continue

        command = wait_for_wake_word(
            interrupt=lambda: not typed_queue.empty() or muted.is_set()
        )
        if command is None:                    # typed message or mute → check again
            continue
        if command:
            return command
        luffy_says("Yes captain?")
        emit("status", state="listening")
        return listen()


def run():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]


    luffy_says("LUFFY is ready, captain!")
    print("Say 'oi Luffy' to wake me. Say 'bye' to exit.\n")

    while True:
        user_input = get_user_input()
        if not user_input:
            luffy_says("Sorry captain, I didn't catch that.")
            continue
        print(f"You said: {user_input}")
        emit("message", role="user", text=user_input)
        emit("status", state="thinking")
        turn_start = time.perf_counter()

        words = user_input.lower().replace(",", " ").replace(".", " ").replace("!", " ").replace("?", " ").split()
        if words and words[-1] in EXIT_WORDS:
            luffy_says("See you, captain!")
            ollama.chat(model=MODEL, messages=[], keep_alive=0)   # unload the LLM, free the GPU
            break


        messages.append({"role": "user", "content": user_input})
        user_index = len(messages) - 1
        memory_context = get_memory_context(user_input)

        response = chat(with_memories(messages, user_index, memory_context))

            # ---------- AGENT LOOP ----------
        steps = 0
        fast_reply = None
        while response.message.tool_calls and steps < MAX_TOOL_STEPS:
            steps += 1
            messages.append(response.message)
            calls = response.message.tool_calls

            for call in calls:
                name = call.function.name
                args = call.function.arguments
                print(f"[Step {steps} | Tool: {name}  Arguments: {args}]")
                emit("message", role="tool", text=f"{name}({args})")

                if name not in AVAILABLE_TOOLS:
                    result = f"Tool '{name}' does not exist."
                elif not is_grounded(name, args, user_input):
                    result = (f"BLOCKED: Akash did not ask for '{args}'. Do not substitute a "
                            f"different app or website. Tell Akash that what he asked for is not available.")
                else:
                    result = AVAILABLE_TOOLS[name](**args)
                print(f"[Result: {result}]")

                messages.append({"role": "tool", "content": result, "tool_name": name})

            # FAST REPLY: one simple tool, first step, not blocked → speak the result directly
            if (FAST_REPLIES and steps == 1 and len(calls) == 1
                    and calls[0].function.name in FAST_REPLY_TOOLS
                    and not result.startswith("BLOCKED")):
                fast_reply = result
                print("  [Fast reply: skipped the 2nd LLM call]")
                break

            response = chat(with_memories(messages, user_index, memory_context))

        reply = fast_reply if fast_reply else response.message.content
        messages.append({"role": "assistant", "content": reply})
        print(f"  [Total thinking {time.perf_counter() - turn_start:.1f}s]")
        luffy_says(reply)


if __name__ == "__main__":
    run()