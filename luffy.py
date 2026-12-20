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

For tasks, always give dates as YYYY-MM-DD.
Akash may speak Tanglish: "innaiku" means today, "naalaikku" means tomorrow, "enna" means what.
Only say an action happened if the tool result says so.
Your replies are spoken aloud by a voice, so keep them short and natural (1-2 sentences).
Reply in plain text only: no markdown, no asterisks, no emojis, no lists."""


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

    if user_input.lower().strip(" .!?") in EXIT_WORDS:
        luffy_says("See you, captain!")
        break


    messages.append({"role": "user", "content": user_input})

    response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS, think=False)

    # ---------- AGENT LOOP ----------
    steps = 0
    while response.message.tool_calls and steps < MAX_TOOL_STEPS:
        steps += 1
        messages.append(response.message)

        for call in response.message.tool_calls:
            name = call.function.name
            args = call.function.arguments
            print(f"[Step {steps} | Tool: {name}  Arguments: {args}]")


            if name in AVAILABLE_TOOLS:
                result = AVAILABLE_TOOLS[name](**args)
            else:
                result = f"Tool '{name}' does not exist."
            print(f"[Result: {result}]")

            messages.append({"role": "tool", "content": result, "tool_name": name})

        response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS, think=False)

    reply = response.message.content
    messages.append({"role": "assistant", "content": reply})
    luffy_says(reply)