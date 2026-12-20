import pyttsx3

RATE = 175   # speaking speed (words per minute)


def list_voices():
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    engine.stop()
    return voices


def speak(text: str, voice_id: str):
    engine = pyttsx3.init()
    engine.setProperty("voice", voice_id)
    engine.setProperty("rate", RATE)
    engine.say(text)
    engine.runAndWait()
    engine.stop()


voices = list_voices()
print("Voices on this laptop:")
for i, voice in enumerate(voices):
    print(f"  {i}: {voice.name}")

choice = input("\nPick a voice number: ")
voice_id = voices[int(choice)].id

speak("Hello captain! I am LUFFY, your offline AI assistant.", voice_id)

while True:
    text = input("\nType something for LUFFY to say (or q to quit): ")
    if text.strip().lower() == "q":
        break
    speak(text, voice_id)