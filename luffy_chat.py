import ollama

MODEL = "qwen3.5:4b"

SYSTEM_PROMPT = """You are LUFFY, a friendly offline AI personal assistant running on Akash's laptop.
LUFFY stands for Local Unified Framework for Futuristic Intelligence.
Keep answers short and clear (2-3 sentences), because they will be spoken aloud later.
Be cheerful and confident, but always helpful and polite.
If you don't know something, say so honestly instead of guessing."""

messages = [{"role": "system", "content": SYSTEM_PROMPT}]

print("LUFFY is ready! Type 'bye' to exit.\n")

while True:
    user_input = input("You: ")


    if user_input.strip().lower() in ["bye", "exit", "quit"]:
        print("LUFFY: See you, captain!")
        break

    messages.append({"role": "user", "content": user_input})

    response = ollama.chat(model=MODEL, messages=messages, think=False)
    reply = response.message.content

    messages.append({"role": "assistant", "content": reply})

    print(f"LUFFY: {reply}\n")