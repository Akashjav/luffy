# LUFFY 🏴‍☠️

**Local Unified Framework for Futuristic Intelligence**

An offline AI personal assistant that runs fully on my laptop using a local LLM.

## Features (so far)

- Local LLM chat with Ollama (qwen3.5:4b) — no internet needed
- AI tool calling with a multi-step agent loop
- Open and close apps safely (allowlist + confirmation)
- System health: CPU, RAM, GPU, battery, storage
- File and project search
- Task manager with SQLite (understands Tanglish like "Innaiku enna tasks?")

## Tech

Python · Ollama · Qwen · SQLite · psutil

## Run

1. Install Ollama and run `ollama pull qwen3.5:4b`
2. `pip install -r requirements.txt`
3. `python luffy.py`

## Roadmap

- [x] Phase 1: Local LLM chat
- [x] Phase 2: Tool calling
- [ ] Phase 3: Voice (speech-to-text + text-to-speech)
- [ ] Phase 4: Long-term memory (RAG)
- [ ] Phase 5: Wake word + Tamil/Tanglish
- [ ] Phase 6: Desktop UI
