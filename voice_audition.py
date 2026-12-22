import time

import numpy as np
import sounddevice as sd
from piper import PiperVoice, SynthesisConfig

VOICES = [
    "en_US-ryan-medium",
    "en_US-joe-medium",
    "en_US-hfc_male-medium",
    "en_US-lessac-medium",
]

TEXT = ("Oi captain! I'm LUFFY, your offline AI assistant. "
        "Your RAM usage is 76 percent. Let's go on an adventure!")

config = SynthesisConfig(length_scale=0.9)   # a little faster = more energetic

for number, name in enumerate(VOICES, start=1):
    input(f"\nPress Enter to hear voice {number}: {name}")
    voice = PiperVoice.load(f"{name}.onnx")

    start = time.perf_counter()
    chunks = list(voice.synthesize(TEXT, syn_config=config))
    took = time.perf_counter() - start

    audio = np.concatenate([np.frombuffer(c.audio_int16_bytes, dtype=np.int16) for c in chunks])
    print(f"  Generated in {took:.2f} seconds. Playing...")
    sd.play(audio, chunks[0].sample_rate)
    sd.wait()

print("\nDone! Which voice number did you like?")