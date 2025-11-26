#!/usr/bin/env python3
"""
Simple Voice Assistant prototype_
Features:
- Wake word listening ("hey jarvis" / "hello assistant")
- Speech -> text (using SpeechRecognition with default Google recognizer)
- Basic intent handling: open website, search web, open app, play local music file, set simple reminder
- Text-to-speech replies using pyttsx3 (offline)
"""
import speech_recognition as sr
import pyttsx3
import webbrowser
import subprocess
import threading
import time
import os
import sys
from datetime import datetime, timedelta
from playsound import playsound

# ---------------- Configuration ----------------
WAKE_WORDS = ["hey jarvis", "hello jarvis", "hey assistant", "hello assistant"]
MUSIC_FOLDER = os.path.expanduser("~/Music")  # change if needed
REMINDERS = []  # in-memory reminders: list of (time, message)
# ------------------------------------------------

engine = pyttsx3.init()
engine.setProperty("rate", 170)  # speech rate

recognizer = sr.Recognizer()
mic = sr.Microphone()

def speak(text):
    """Speak text out loud (non-blocking)."""
    def run_say(txt):
        engine.say(txt)
        engine.runAndWait()
    t = threading.Thread(target=run_say, args=(text,), daemon=True)
    t.start()

def listen(timeout=None, phrase_time_limit=8):
    """Listen from microphone and return recognized text (or None)."""
    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.6)
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        except sr.WaitTimeoutError:
            return None
    try:
        text = recognizer.recognize_google(audio)
        return text.lower()
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        # network issue or API problem
        return None

def is_wake_word(text):
    if not text:
        return False
    for w in WAKE_WORDS:
        if w in text:
            return True
    return False

# ----------- Intent handlers -------------
def handle_open_website(command):
    # Examples: "open youtube", "open github"
    # We'll map simple names to urls or search directly
    tokens = command.split()
    # try pattern 'open <site>'
    if "open" in tokens:
        idx = tokens.index("open")
        target = " ".join(tokens[idx+1:]).strip()
        if not target:
            speak("Which website should I open?")
            return
        # quick mapping
        shortcuts = {
            "youtube": "https://youtube.com",
            "google": "https://google.com",
            "github": "https://github.com",
            "facebook": "https://facebook.com",
        }
        url = shortcuts.get(target, None)
        if url:
            speak(f"Opening {target}")
            webbrowser.open(url)
        else:
            # open google search
            speak(f"Searching the web for {target}")
            webbrowser.open(f"https://google.com/search?q={target.replace(' ','+')}")
        return True
    return False

def handle_search(command):
    # "search for cats on internet"
    if "search" in command or "look up" in command:
        # extract after 'search' or 'look up'
        if "search for" in command:
            q = command.split("search for",1)[1].strip()
        elif "search" in command:
            q = command.split("search",1)[1].strip()
        elif "look up" in command:
            q = command.split("look up",1)[1].strip()
        else:
            q = command
        if q:
            speak(f"Searching for {q}")
            webbrowser.open(f"https://google.com/search?q={q.replace(' ','+')}")
            return True
    return False

def handle_open_app(command):
    # macOS: try 'open -a "AppName"'
    if "open" in command and ("app" in command or "application" in command or "open spotify" in command or "open chrome" in command):
        # naive app name extraction
        for keyword in ["open", "launch"]:
            if keyword in command:
                candidate = command.replace(keyword, "").replace("please", "").strip()
                # try to open common apps
                if "spotify" in candidate:
                    speak("Opening Spotify")
                    subprocess.Popen(["open", "-a", "Spotify"])
                    return True
                if "chrome" in candidate or "google chrome" in candidate:
                    speak("Opening Google Chrome")
                    subprocess.Popen(["open", "-a", "Google Chrome"])
                    return True
                if "safari" in candidate:
                    speak("Opening Safari")
                    subprocess.Popen(["open", "-a", "Safari"])
                    return True
                # fallback: attempt to open candidate as app name
                if candidate:
                    speak(f"Trying to open {candidate}")
                    subprocess.Popen(["open", "-a", candidate])
                    return True
    return False

def handle_play_music(command):
    # "play music", "play song <name>"
    if "play" in command and ("music" in command or "song" in command):
        # try find mp3 in MUSIC_FOLDER
        files = []
        q = None
        if "play song" in command:
            q = command.split("play song",1)[1].strip()
        elif "play" in command and not ("play the" in command):
            parts = command.split("play",1)[1].strip()
            q = parts
        if q:
            # search for file containing q in name
            for root, _, filenames in os.walk(MUSIC_FOLDER):
                for f in filenames:
                    if q.lower() in f.lower() and f.lower().endswith(('.mp3','.wav','.m4a')):
                        files.append(os.path.join(root,f))
            if files:
                speak(f"Playing {os.path.basename(files[0])}")
                playsound(files[0])
                return True
            else:
                speak(f"I couldn't find a song named {q} in your Music folder. Do you want me to search online?")
                return True
        # play any music file
        for root, _, filenames in os.walk(MUSIC_FOLDER):
            for f in filenames:
                if f.lower().endswith(('.mp3','.wav','.m4a')):
                    files.append(os.path.join(root,f))
        if files:
            speak(f"Playing {os.path.basename(files[0])}")
            playsound(files[0])
            return True
    return False

def handle_reminder(command):
    # "remind me to call mom in 10 minutes" or "set reminder to buy milk at 6 pm"
    if "remind me" in command or "set reminder" in command:
        # very simple parsing: look for 'in <n> minutes' or 'at <time>'
        if "in " in command and "minute" in command:
            try:
                after_part = command.split("in",1)[1]
                number = int([tok for tok in after_part.split() if tok.isdigit()][0])
                msg = "reminder"
                # try to get action phrase
                if "to" in command:
                    msg = command.split("to",1)[1]
                remind_time = datetime.now() + timedelta(minutes=number)
                REMINDERS.append((remind_time, msg))
                speak(f"Okay, I will remind you {msg} in {number} minutes.")
                return True
            except Exception:
                speak("Sorry, I couldn't set the reminder. Please try again.")
                return True
        if "at " in command:
            try:
                at_part = command.split("at",1)[1].strip()
                # very simple: accept HH or HH:MM and assume today
                timestr = at_part.split()[0]
                now = datetime.now()
                if ":" in timestr:
                    hh, mm = timestr.split(":")
                else:
                    hh = timestr
                    mm = "00"
                remind_time = now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
                if remind_time < now:
                    remind_time += timedelta(days=1)
                msg = "reminder"
                if "to" in command:
                    msg = command.split("to",1)[1]
                REMINDERS.append((remind_time, msg))
                speak(f"Okay, reminder set at {timestr} for {msg}.")
                return True
            except Exception:
                speak("Couldn't parse the time. Use 'at 18:30' format.")
                return True
    return False

def handle_smalltalk(command):
    # greetings and short responses
    if any(g in command for g in ["how are you", "how are you doing"]):
        speak("I am doing great, Ujjawal. How can I help you today?")
        return True
    if any(g in command for g in ["hello", "hi", "hey"]):
        speak("Hello! I'm listening.")
        return True
    if "thank you" in command or "thanks" in command:
        speak("You're welcome!")
        return True
    return False

def check_reminders_loop():
    while True:
        now = datetime.now()
        to_fire = []
        for t,msg in REMINDERS:
            if now >= t:
                to_fire.append((t,msg))
        for item in to_fire:
            try:
                REMINDERS.remove(item)
            except ValueError:
                pass
            t,msg = item
            speak(f"Reminder: {msg}")
        time.sleep(10)

# Start background reminder thread
threading.Thread(target=check_reminders_loop, daemon=True).start()

def process_command(command):
    if not command:
        speak("I didn't catch that.")
        return
    print(f">>> Recognized: {command}")
    # priority: reminders, play music, open app, open website, search, smalltalk
    if handle_reminder(command): return
    if handle_play_music(command): return
    if handle_open_app(command): return
    if handle_open_website(command): return
    if handle_search(command): return
    if handle_smalltalk(command): return
    # fallback
    speak("Sorry, I don't know how to do that yet. I can open websites, play music, set reminders, and open apps.")

def main_loop():
    speak("Voice assistant ready. Say the wake word to start.")
    while True:
        print("Listening for wake word...")
        text = listen(timeout=5, phrase_time_limit=4)
        print("Heard:", text)
        if is_wake_word(text):
            speak("Yes?")
            # listen for actual command
            cmd = listen(timeout=6, phrase_time_limit=8)
            if cmd:
                process_command(cmd)
            else:
                speak("I didn't hear a command. Please try again.")
        # small sleep to avoid busy loop
        time.sleep(0.3)

if __name__ == "__main__":
    try:
        main_loop()
    except KeyboardInterrupt:
        print("Exiting...")
        sys.exit(0)
