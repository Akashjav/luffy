from collections import deque

import numpy as np
import pyttsx3
import sounddevice as sd
from faster_whisper import WhisperModel

# ================= SETTINGS =================
SAMPLE_RATE = 16000
CHUNK_SECONDS = 0.1        # read the mic in 0.1-second pieces
SILENCE_TO_STOP = 1.0      # stop after 1 second of silence
MAX_SECONDS = 10           # never record longer than 10 seconds
WAIT_FOR_SPEECH = 5        # give up if you don't start talking within 5 seconds
NOISE_MULTIPLIER = 3       # speech must be 3x louder than room noise

VOICE_INDEX = 0            # 0 = Microsoft David
SPEECH_RATE = 175

INITIAL_PROMPT = (
    "Luffy assistant commands: open Chrome, close VS Code, open Notepad, "
    "find my resume, find my project, RAM usage, CPU, GPU, battery, "
    "storage, add a task, show my tasks, open YouTube, search Google. "
    "AI terms: RAG, LLM, Gen AI, embeddings, Python, Ollama, Whisper."
)

CHUNK_SIZE = int(CHUNK_SECONDS * SAMPLE_RATE)


# ================= HELPERS =================
def loudness(chunk: np.ndarray) -> float:
    return float(np.sqrt(np.mean(chunk ** 2)))


def calibrate() -> float:
    print("Calibrating mic... stay quiet for 1 second.")
    audio = sd.rec(SAMPLE_RATE, samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    noise = loudness(audio.flatten())
    threshold = max(noise * NOISE_MULTIPLIER, 0.01)
    print(f"Room noise: {noise:.4f}  |  Speech threshold: {threshold:.4f}")
    return threshold


# ================= STARTUP =================
print("Loading LUFFY's ears (Whisper)...")
_whisper = WhisperModel("small", device="cpu", compute_type="int8")
_threshold = calibrate()


# ================= EARS (speech-to-text) =================
def record_until_silence() -> np.ndarray:
    pre_roll = deque(maxlen=3)   # keeps the last 0.3 sec before speech starts
    chunks = []
    started = False
    waited = 0.0
    silent_time = 0.0

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=CHUNK_SIZE) as stream:
        while True:
            chunk, _ = stream.read(CHUNK_SIZE)
            chunk = chunk.flatten()
            level = loudness(chunk)

            if not started:
                pre_roll.append(chunk)
                waited += CHUNK_SECONDS
                if level > _threshold:
                    started = True
                    chunks.extend(pre_roll)
                elif waited >= WAIT_FOR_SPEECH:
                    return np.array([], dtype=np.float32)
            else:
                chunks.append(chunk)
                if level < _threshold:
                    silent_time += CHUNK_SECONDS
                else:
                    silent_time = 0.0

                recorded = len(chunks) * CHUNK_SECONDS
                if silent_time >= SILENCE_TO_STOP or recorded >= MAX_SECONDS:
                    break

    return np.concatenate(chunks)


def listen() -> str:
    print("Listening... speak now!")
    audio = record_until_silence()
    if audio.size == 0:
        return ""

    print("Understanding...")
    segments, _ = _whisper.transcribe(
        audio,
        language="en",
        beam_size=5,
        vad_filter=True,
        initial_prompt=INITIAL_PROMPT,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


# ================= MOUTH (text-to-speech) =================
def speak(text: str):
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    engine.setProperty("voice", voices[VOICE_INDEX].id)
    engine.setProperty("rate", SPEECH_RATE)
    engine.say(text)
    engine.runAndWait()
    engine.stop()