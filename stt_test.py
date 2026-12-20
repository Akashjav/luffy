import time
import sounddevice as sd
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000   # Whisper expects 16,000 samples per second
SECONDS = 5           # how long to record

print("Loading Whisper model... (first time it downloads about 500 MB)")
model = WhisperModel("small", device="cpu", compute_type="int8")
print("Model ready!\n")

while True:
    choice = input("Press Enter and speak for 5 seconds (or type q to quit): ")
    if choice.strip().lower() == "q":
        break


    print("Listening...")
    audio = sd.rec(int(SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()

    print("Transcribing...")
    start = time.perf_counter()
    segments, info = model.transcribe(
            audio.flatten(),
            language="en",
            beam_size=5,
            vad_filter=True,
            initial_prompt="Luffy assistant commands: open Chrome, close VS Code, open Notepad, "
                       "find my resume, find my project, RAM usage, CPU, GPU, battery, "
                       "storage, add a task, show my tasks.",
    )
    text = " ".join(segment.text.strip() for segment in segments)
    took = time.perf_counter() - start

    print(f"You said: {text}")
    print(f"(took {took:.1f} seconds)\n")