# LUFFY
**Local Unified Framework for Futuristic Intelligence**

An offline, voice-controlled AI desktop companion that lives as a floating bubble on Windows.
Say **"Oi Luffy"**, give a command in English or Tanglish, and LUFFY understands, acts on the laptop and answers out loud — with **no internet and no cloud APIs**. Everything runs locally on an RTX 3050 (6 GB).

## Features
- **Floating desktop bubble** (Electron): always on top, draggable, click-through, colour shows LUFFY's state
- **Wake word** "Oi Luffy" + smart listening that stops when you stop talking
- **Local LLM agent** (Qwen 3.5 4B via Ollama) with **15 tools** and a multi-step agent loop
  - open/close apps, open websites and search, find and open files, system health (CPU, RAM, GPU, battery, storage)
  - tasks and reminders (SQLite), date maths
- **Long-term memory with RAG**: embeddings + vector search, tuned thresholds, automatic context injection
- **Tanglish understanding** (Tamil–English code-switching) via Whisper prompts and few-shot prompting
- **Natural offline voice** (Piper) with streaming playback
- **Typed chat** in an expandable panel when you can't talk
- **Safety by design**: allowlists, intent checks (no substitutions), blocked file types, voice confirmation for risky actions, real microphone mute, localhost-only server with origin checks

## Architecture
```
Mic → Whisper (STT, GPU) → LLM agent (Qwen + tools + RAG) → Piper (TTS) → Speaker
                                   │ events
                         FastAPI + WebSocket (localhost)
                                   │
                    React UI inside an Electron floating window
```

| Layer | Tech |
|---|---|
| LLM runtime | Ollama · qwen3.5:4b |
| Speech-to-text | faster-whisper (small) on GPU |
| Text-to-speech | Piper (en_US-ryan-medium) |
| Memory | nomic-embed-text + SQLite vector store (NumPy cosine similarity) |
| Backend | Python · FastAPI · WebSocket |
| Frontend | React (Vite) · Electron |

## Performance (RTX 3050 6 GB laptop)
- About **1 second** from end of speech to answer for most commands
- LLM fully on GPU (load order + keep-alive tuning), Whisper on GPU, fast replies skip a second LLM call

## Run it
1. Install [Ollama](https://ollama.com), then `ollama pull qwen3.5:4b` and `ollama pull nomic-embed-text`
2. Python 3.12+: `python -m venv venv`, activate it, `pip install -r requirements.txt`
3. Download the voice: `python -m piper.download_voices en_US-ryan-medium`
4. UI: `cd ui`, `npm install`, `npm run build`
5. Start: `npm run electron` (inside `ui`) — Electron starts the Python server automatically

Development mode: `start_server.bat` + `start_ui.bat` + `npm run electron:dev`

## What I learned
LLMs and quantization · tool calling and agent loops · prompt engineering (system prompts, few-shot) · embeddings, vector search and RAG · retrieval evaluation (precision/recall, threshold tuning) · speech-to-text and text-to-speech · latency profiling and GPU memory planning · FastAPI and WebSockets · React · Electron · AI safety guardrails

## Roadmap
- [x] Local LLM chat
- [x] Tool calling and agent loop
- [x] Voice in/out, wake word
- [x] Long-term memory (RAG)
- [x] Tanglish understanding
- [x] Floating desktop app
- [ ] Optional online mode for harder Tamil
- [ ] Custom-trained wake-word model