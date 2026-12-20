import pyttsx3
import sounddevice as sd
from faster_whisper import WhisperModel

# ================= SETTINGS =================
SAMPLE_RATE = 16000
RECORD_SECONDS = 5
VOICE_INDEX = 0        # 0 = Microsoft David
SPEECH_RATE = 175

INITIAL_PROMPT = (
    "Luffy assistant commands: open Chrome, close VS Code, open Notepad, "
    "find my resume, find my project, RAM usage, CPU, GPU, battery, "
    "storage, add a task, show my tasks."
)


# ================= EARS (speech-to-text) =================
print("Loading LUFFY's ears (Whisper)...")
_whisper = WhisperModel("small", device="cpu", compute_type="int8")


def listen() -> str:
    print("Listening... speak now!")
    audio = sd.rec(int(RECORD_SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=1, dtype="float32")
    sd.wait()
    print("Understanding...")

    segments, _ = _whisper.transcribe(
        audio.flatten(),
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