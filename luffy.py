import ollama
from datetime import date
from tools import TOOLS, AVAILABLE_TOOLS

MODEL = "qwen3.5:4b"
MAX_TOOL_STEPS = 5

today = date.today()

SYSTEM_PROMPT = f"""You are LUFFY, a helpful offline AI assistant on a laptop.
The user talking to you is Akash. You are LUFFY, not Akash. Call the user "Akash" or "captain".
Today's date is {today.isoformat()} ({today.strftime("%A")}).
Use tools when needed. You can use several tools one after another.
To open a project or file: first use find_files, then use open_path with the exact path it returned.
For tasks, always give dates as YYYY-MM-DD.
Akash may speak Tanglish: "innaiku" means today, "naalaikku" means tomorrow, "enna" means what.

Only say an action happened if the tool result says so.
Keep answers short (1-2 sentences).
Reply in plain text only: no markdown, no asterisks, no emojis."""

messages = [{"role": "system", "content": SYSTEM_PROMPT}]
print("LUFFY is ready! Type 'bye' to exit.\n")


while True:
    user_input = input("You: ")
    if user_input.strip().lower() in ["bye", "exit", "quit"]:
        print("LUFFY: See you, captain!")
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
    print(f"LUFFY: {reply}\n")