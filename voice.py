import os
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np
import pyttsx3
import sounddevice as sd


# ================= GPU SETUP (must run before importing faster_whisper) =================
def _add_cuda_dlls():
    """Tell Windows where the NVIDIA libraries (installed with pip) are."""
    nvidia_dir = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    for library in ["cublas", "cudnn"]:
        bin_dir = nvidia_dir / library / "bin"
        if bin_dir.exists():
            os.add_dll_directory(str(bin_dir))
            os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]


_add_cuda_dlls()
from faster_whisper import WhisperModel  # noqa: E402
from piper import PiperVoice, SynthesisConfig  # noqa: E402

# ================= SETTINGS =================
SAMPLE_RATE = 16000
CHUNK_SECONDS = 0.1
SILENCE_TO_STOP = 0.6
MAX_SECONDS = 10
WAIT_FOR_SPEECH = 5
NOISE_MULTIPLIER = 3

VOICE_INDEX = 0            # 0 = Microsoft David
SPEECH_RATE = 175
PIPER_VOICE = "en_US-ryan-medium"   # LUFFY's neural voice
SPEECH_SPEED = 0.9                 # lower = faster and more energetic
END_PADDING = 0.25                  # seconds of silence after each sentence (stops endings being cut)

WAKE_VARIANTS = ["luffy", "luffi", "lufy", "lufi", "loofy", "luffie"]

INITIAL_PROMPT = (
    "Oi Luffy! Luffy assistant commands: open Chrome, close VS Code, open Notepad, "
    "find my resume, RAM usage, CPU, GPU, battery, storage, add a task, show my tasks, "
    "open YouTube, search Google. "
    "Tanglish: Chrome open pannu, YouTube open pannu, innaiku enna tasks irukku, "
    "naalaikku remind pannu, en laptop RAM usage enna, bored ah iruku, enna panra. "
    "AI terms: RAG, LLM, Gen AI, Python, Ollama."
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


def transcribe(model: WhisperModel, audio: np.ndarray) -> str:
    start = time.perf_counter()
    segments, _ = model.transcribe(
        audio,
        language="en",
        beam_size=1,
        vad_filter=True,
        initial_prompt=INITIAL_PROMPT,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    print(f"  [STT {time.perf_counter() - start:.1f}s]")
    return text


def _load_command_model():
    """Try the GPU first. If anything goes wrong, fall back to the CPU."""
    try:
        model = WhisperModel("small", device="cuda", compute_type="int8_float16")
        segments, _ = model.transcribe(np.zeros(SAMPLE_RATE, dtype=np.float32))
        list(segments)   # a test run, to make sure the GPU really works
        print("Whisper is running on the GPU!")
        return model, True
    except Exception as error:
        print(f"GPU Whisper failed ({error}). Using the CPU instead.")
        return WhisperModel("small", device="cpu", compute_type="int8"), False


# ================= STARTUP =================
print("Loading LUFFY's ears (Whisper small)...")
_whisper, _on_gpu = _load_command_model()

if _on_gpu:
    _wake_model = _whisper   # GPU is fast enough: one model for everything
else:
    print("Loading wake word listener (Whisper base.en on CPU)...")
    _wake_model = WhisperModel("base.en", device="cpu", compute_type="int8")

_threshold = calibrate()

print("Loading LUFFY's voice (Piper)...")
try:
    _piper = PiperVoice.load(str(Path(__file__).parent / f"{PIPER_VOICE}.onnx"))
    _piper_config = SynthesisConfig(length_scale=SPEECH_SPEED)
    print(f"Neural voice ready: {PIPER_VOICE}")
except Exception as error:
    _piper = None
    print(f"Neural voice failed ({error}). Using the Windows voice instead.")


# ================= RECORDING =================
def record_until_silence(wait_for_speech=WAIT_FOR_SPEECH, interrupt=None) -> np.ndarray:
    """Record until silence. wait_for_speech=None means wait forever for speech to start.
    interrupt: optional function. If it returns True before speech starts, stop and return nothing."""
    pre_roll = deque(maxlen=5)   # keep 0.5 sec before speech starts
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
                if interrupt is not None and interrupt():
                    return np.array([], dtype=np.float32)
                pre_roll.append(chunk)
                waited += CHUNK_SECONDS
                if level > _threshold:
                    started = True
                    chunks.extend(pre_roll)
                elif wait_for_speech is not None and waited >= wait_for_speech:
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

# ================= EARS: COMMAND =================
def listen() -> str:
    print("Listening... speak now!")
    audio = record_until_silence()
    if audio.size == 0:
        return ""
    print("Understanding...")
    return transcribe(_whisper, audio)


# ================= EARS: WAKE WORD =================
def text_after_wake_word(text: str) -> str:
    lower = text.lower()
    for variant in WAKE_VARIANTS:
        position = lower.find(variant)
        if position != -1:
            rest = text[position + len(variant):]
            return rest.strip(" ,.!?")
    return ""


def has_wake_word(text: str) -> bool:
    lower = text.lower()
    return any(variant in lower for variant in WAKE_VARIANTS)


def wait_for_wake_word(interrupt=None):
    """Wait until 'Oi Luffy' is heard. Returns any command said in the same breath.
    Returns None if interrupt() became True (for example, a typed message arrived)."""
    print("Sleeping... say 'Oi Luffy' to wake me up.")
    while True:
        audio = record_until_silence(wait_for_speech=None, interrupt=interrupt)
        if audio.size == 0:
            if interrupt is not None and interrupt():
                return None
            continue

        quick_text = transcribe(_wake_model, audio)
        if not has_wake_word(quick_text):
            if quick_text:
                print(f"  (heard: {quick_text})")
            continue

        print("Wake word detected!")
        if _wake_model is _whisper:
            full_text = quick_text
        else:
            full_text = transcribe(_whisper, audio)
        return text_after_wake_word(full_text)


# ================= MOUTH (text-to-speech) =================
def _speak_windows(text: str):
    """Old robotic Windows voice, kept as a backup."""
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    engine.setProperty("voice", voices[VOICE_INDEX].id)
    engine.setProperty("rate", SPEECH_RATE)
    engine.say(text)
    engine.runAndWait()
    engine.stop()


def speak(text: str):
    if not text or not text.strip():
        return
    if _piper is None:
        _speak_windows(text)
        return

    # Streaming: play each chunk (about one sentence) as soon as it is ready
    for chunk in _piper.synthesize(text, syn_config=_piper_config):
        audio = np.frombuffer(chunk.audio_int16_bytes, dtype=np.int16)
        silence = np.zeros(int(chunk.sample_rate * END_PADDING), dtype=np.int16)
        sd.play(np.concatenate([audio, silence]), chunk.sample_rate)
        sd.wait()


# ================= VOICE CONFIRMATION =================
YES_WORDS = {"yes", "yeah", "yep", "yup", "sure", "ok", "okay", "confirm",
             "aama", "ama", "seri", "sari", "haan"}
NO_WORDS = {"no", "nope", "cancel", "stop", "don't", "dont",
            "illa", "vendam", "venam", "venda"}


def confirm_by_voice(question: str) -> bool:
    """Ask a yes/no question by voice. If unclear after 2 tries, the answer is NO (safe)."""
    for attempt in range(2):
        print(f"[Safety check] {question} (say yes or no)")
        speak(question + " Say yes or no.")

        answer = listen().lower()
        print(f"  (heard: {answer})")

        for mark in [",", ".", "!", "?"]:
            answer = answer.replace(mark, " ")
        words = set(answer.split())

        if words & NO_WORDS:
            return False
        if words & YES_WORDS:
            return True

        speak("Sorry captain, I didn't catch that.")

    speak("I'm not sure, so I won't do it.")
    return False