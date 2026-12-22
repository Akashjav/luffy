from voice import _whisper, record_until_silence, INITIAL_PROMPT

SETTINGS = [
    ("en, no prompt", None),
    ("en + prompt", INITIAL_PROMPT),
]

while True:
    choice = input("Press Enter and say a sentence (or q to quit): ")
    if choice.strip().lower() == "q":
        break

    print("Listening...")
    audio = record_until_silence()
    if audio.size == 0:
        print("I didn't hear anything.\n")
        continue

    for label, prompt in SETTINGS:
        segments, _ = _whisper.transcribe(audio, language="en", beam_size=5,
                                          vad_filter=True, initial_prompt=prompt)
        text = " ".join(segment.text.strip() for segment in segments).strip()
        print(f"  [{label:>14}]  {text}")
    print()