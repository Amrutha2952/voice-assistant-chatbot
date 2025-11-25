"""
Voice-Activated AI Chatbot 

Full feature assistant with:
 - Wikipedia search
 - Web search
 - Websites
 - Notes & reminders
 - System commands
 - Custom commands
 - Photo capture
 - Speech recognition
 - Text-to-speech 
"""

import speech_recognition as sr
import wikipediaapi
import webbrowser
import datetime
import time
import os
import platform
import json
import threading
import subprocess
import sys
from pathlib import Path

# Config 
PAUSE_THRESHOLD = 0.8
LISTEN_TIMEOUT = 6
CUSTOM_CMDS_FILE = Path("custom_commands.json")
NOTES_FILE = Path("notes.txt")


def speak(text):
    print(f"Assistant: {text}")
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 165)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
        del engine
    except:
        print("TTS failed:", text)

# Wikipedia setup
wiki_wiki = wikipediaapi.Wikipedia(
    language='en', 
    extract_format=wikipediaapi.ExtractFormat.WIKI,
    user_agent="VoiceAssistant/1.0"
)

#  Speech recognition 
recognizer = sr.Recognizer()
recognizer.pause_threshold = PAUSE_THRESHOLD

def takeCommand():
    """Listen and return recognized text."""
    with sr.Microphone(sample_rate=16000, chunk_size=1024) as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)

        try:
            audio = recognizer.listen(source, timeout=LISTEN_TIMEOUT, phrase_time_limit=6)
        except:
            print("No speech detected.")
            return None

    print("Recognizing...")
    try:
        query = recognizer.recognize_google(audio, language="en-IN")
        print("User:", query)
        return query
    except:
        speak("Could not understand audio.")
        return None

# Greeting 
def wishMe():
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12:
        speak("Good morning!")
    elif 12 <= hour < 17:
        speak("Good afternoon!")
    elif 17 <= hour < 22:
        speak("Good evening!")
    else:
        speak("Hello — what can I do for you at this hour?")
    speak("I am your voice assistant. How can I help?")

# Load/save custom commands
def load_custom_commands():
    if CUSTOM_CMDS_FILE.exists():
        try:
            return json.load(open(CUSTOM_CMDS_FILE, "r"))
        except:
            return {}
    return {}

def save_custom_commands(cmds):
    json.dump(cmds, open(CUSTOM_CMDS_FILE, "w"), indent=2)

#  Actions 
def open_website(url):
    if not url.startswith("http"):
        url = "https://" + url
    speak(f"Opening {url}")
    webbrowser.open(url)

def search_wikipedia(query):
    speak(f"Searching Wikipedia for {query}")
    page = wiki_wiki.page(query)
    if not page.exists():
        speak("I couldn't find that on Wikipedia.")
        return
    summary = page.summary[:600]
    speak(summary.split("\n")[0])

def tell_time():
    now = datetime.datetime.now().strftime("%I:%M %p")
    speak(f"The time is {now}")

def write_note(text):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    NOTES_FILE.write_text(NOTES_FILE.read_text() + f"\n[{timestamp}] {text}" if NOTES_FILE.exists() else f"[{timestamp}] {text}\n")
    speak("Note saved.")

def set_reminder(delay, message):
    def remind():
        speak(f"Reminder: {message}")
    threading.Timer(delay, remind).start()
    speak(f"Reminder set for {delay} seconds from now.")

def take_photo():
    try:
        import cv2
    except:
        speak("OpenCV not installed.")
        return
    cam = cv2.VideoCapture(0)
    ret, frame = cam.read()
    cam.release()
    if not ret:
        speak("Failed to capture photo.")
        return
    fname = f"photo_{int(time.time())}.png"
    cv2.imwrite(fname, frame)
    speak(f"Photo saved as {fname}")

def shutdown_system():
    speak("Shutting down.")
    if platform.system() == "Windows":
        os.system("shutdown /s /t 0")

def restart_system():
    speak("Restarting.")
    if platform.system() == "Windows":
        os.system("shutdown /r /t 0")

def lock_system():
    if platform.system() == "Windows":
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        speak("Locked your system.")

#  Main Command Processor 
def process_query(raw_query, custom_cmds):
    if not raw_query:
        return True

    query = raw_query.lower()

    # Custom commands
    for phrase, action in custom_cmds.items():
        if phrase in query:
            if action["type"] == "open":
                open_website(action["value"])
            elif action["type"] == "say":
                speak(action["value"])
            elif action["type"] == "run":
                subprocess.Popen(action["value"], shell=True)
                speak("Command executed.")
            return True

    # Built-in commands
    if "wikipedia" in query:
        search_wikipedia(query.replace("wikipedia", "").strip())

    elif query.startswith("open ") or query.startswith("launch "):
        target = query.split(" ", 1)[1]
        if "." in target:
            open_website(target)
        else:
            open_website(target + ".com")

    elif "search for" in query:
        term = query.replace("search for", "").strip()
        open_website(f"https://www.google.com/search?q={term.replace(' ', '+')}")

    elif "time" in query:
        tell_time()

    elif "note" in query:
        speak("What should I write?")
        note = takeCommand()
        if note:
            write_note(note)

    elif "set reminder" in query:
        speak("In how many seconds?")
        sec = takeCommand()
        speak("What should I remind you about?")
        msg = takeCommand()
        if sec and msg:
            set_reminder(int(sec), msg)

    elif "photo" in query:
        take_photo()

    elif "shutdown" in query:
        speak("Say yes to confirm.")
        if "yes" in (takeCommand() or "").lower():
            shutdown_system()

    elif "restart" in query:
        speak("Say yes to confirm.")
        if "yes" in (takeCommand() or "").lower():
            restart_system()

    elif "lock" in query:
        lock_system()

    elif "add custom command" in query:
        speak("Say the trigger phrase.")
        trigger = takeCommand().lower()
        speak("Say the action (open/say/run) and value.")
        act = takeCommand()
        t, v = act.split(" ", 1)
        custom_cmds[trigger] = {"type": t, "value": v}
        save_custom_commands(custom_cmds)
        speak("Custom command saved.")

    elif any(w in query for w in ["exit", "quit", "stop"]):
        speak("Goodbye!")
        return False

    else:
        speak("I did not understand that. Should I search the web?")
        conf = takeCommand()
        if conf and "yes" in conf.lower():
            open_website(f"https://www.google.com/search?q={raw_query.replace(' ', '+')}")

    return True

#  Main 
def main():
    speak("Starting assistant...")
    wishMe()
    custom_cmds = load_custom_commands()

    running = True
    while running:
        speak("Listening for your command.")
        query = takeCommand()
        running = process_query(query, custom_cmds)
        time.sleep(0.5)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        speak("Assistant terminated.")
        sys.exit()
