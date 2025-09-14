
# Gemini Desktop Chatbot
# Uses Google Gemini API for text generation (replace with your own API key)
# Local TTS via pyttsx3
# Camera access via OpenCV
# Other features: open websites, tell time/date, jokes, system info
# GUI via Tkinter
# Requires: google-genai (or google-generativeai), pyttsx3, opencv-python, pywhatkit, pyjokes, psutil
# pip install google-genai pyttsx3 opencv-python pywhatkit pyjokes psutil
# Note: Google Gemini API access may be restricted; ensure you have proper access and billing set up.   
'''🔧 Suggested Commands to Add
Play a song on YouTube
play song <name> → opens and plays song.
Search Google
search <query> → opens Google with search results.
Tell the time/date
what time is it → speaks current time.
what date is it → speaks today’s date.
Open apps/websites
open camera → runs your camera.
open youtube → opens YouTube site.
open google → opens Google.
System info
what’s my ip → fetches and speaks your local IP.
battery status (if you want, using psutil).
Jokes / fun
tell me a joke → uses a Python jokes API (pyjokes).'''

import threading
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import pyttsx3
import cv2
import matplotlib.pyplot as plt
import time
import pywhatkit
import webbrowser
import datetime
import socket
import pyjokes
import psutil
import os
from google import genai

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY',)

GEMINI_CLIENT = genai.Client(api_key=GEMINI_API_KEY)

# --- TTS engine (offline fallback) ---
tts = pyttsx3.init()
tts.setProperty('rate', 170)  # speech rate


# Helper: speak text (non-blocking)
def speak_text(text):
    def _speak():
        try:
            tts.say(text)
            tts.runAndWait()
        except Exception as ex:
            print("TTS error:", ex)
    t = threading.Thread(target=_speak, daemon=True)
    t.start()


# Helper: call Gemini text generation
def query_gemini(prompt, model="gemini-2.5-flash"):
   
    if GEMINI_CLIENT is None:
        return "Gemini client not configured. Check your install and API key."
    try:
        # Example from official docs:
        resp = GEMINI_CLIENT.models.generate_content(
            model=model,
            contents=prompt
        )
        # We'll handle common patterns safely:
        text = getattr(resp, "text", None)
        if not text:
            # try alternative structure
            if hasattr(resp, "candidates"):
                text = resp.candidates[0].content
            elif isinstance(resp, dict) and "outputs" in resp:
                text = resp["outputs"][0].get("content", "")
        return text or "No text returned from Gemini."
    except Exception as e:
        print("Gemini call failed:", e)
        return f"Error calling Gemini: {e}"


# GUI
class GeminiChatApp:
    def __init__(self, root):
        self.root = root
        root.title("Gemini Desktop Chatbot")
        root.geometry("700x520")
        self.camera_running = False  

        # Chat display
        self.display = scrolledtext.ScrolledText(root, wrap=tk.WORD, state='disabled', height=18)
        self.display.pack(fill=tk.BOTH, padx=8, pady=8, expand=True)

        # Entry frame
        entry_frame = tk.Frame(root)
        entry_frame.pack(fill=tk.X, padx=8, pady=4)

        self.entry = tk.Entry(entry_frame)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.entry.bind("<Return>", lambda e: self.on_send())

        send_btn = tk.Button(entry_frame, text="Ask Gemini", command=self.on_send)
        send_btn.pack(side=tk.LEFT)

        # Buttons frame
        btn_frame = tk.Frame(root)
        btn_frame.pack(fill=tk.X, padx=8, pady=6)


        cam_btn = tk.Button(btn_frame, text="Open Camera", command=self.open_camera)
        cam_btn.pack(side=tk.LEFT, padx=4)

        greet_btn = tk.Button(btn_frame, text="Greet Me", command=self.greet_me)
        greet_btn.pack(side=tk.LEFT, padx=4)

        quit_btn = tk.Button(btn_frame, text="Quit", command=self.on_quit)
        quit_btn.pack(side=tk.RIGHT, padx=4)

        # Greet on startup
        self.post_system("System: Starting up...")

        # Small delay then greet
        root.after(500, self.greet_me)

    def post_system(self, text):
        self.display.config(state='normal')
        self.display.insert(tk.END, f"{text}\n\n")
        self.display.config(state='disabled')
        self.display.see(tk.END)

    def on_send(self):
        prompt = self.entry.get().strip()
        if not prompt:
            return
        self.entry.delete(0, tk.END)
        self.post_system(f"You: {prompt}")
        # Call Gemini in a separate thread
        threading.Thread(target=self.handle_gemini_query, args=(prompt,), daemon=True).start()
    
    def handle_gemini_query(self, prompt):
        text = prompt.lower().strip()

        # 🎵 Play song on YouTube
        if text.startswith("play song"):
            song = text.replace("play song", "").strip()
            if song:
                self.post_system(f"Bot: Playing {song} on YouTube...")
                speak_text(f"Playing {song} on YouTube")
                pywhatkit.playonyt(song)
            return

        # 🔍 Google search
        if text.startswith("search"):
            query = text.replace("search", "").strip()
            self.post_system(f"Bot: Searching for {query}...")
            speak_text(f"Searching for {query}")
            webbrowser.open(f"https://www.google.com/search?q={query}")
            return

        # 🕒 Time / Date
        if "time" in text:
            now = datetime.datetime.now().strftime("%H:%M %p")
            self.post_system(f"Bot: The time is {now}")
            speak_text(f"The time is {now}")
            return
        if "date" in text:
            today = datetime.date.today().strftime("%B %d, %Y")
            self.post_system(f"Bot: Today is {today}")
            speak_text(f"Today is {today}")
            return

        # 🌐 Open websites
        if "open youtube" in text:
            webbrowser.open("https://www.youtube.com")
            speak_text("Opening YouTube")
            return
        if "open google" in text:
            webbrowser.open("https://www.google.com")
            speak_text("Opening Google")
            return

        # 📷 Camera
        if "open camera" in text:
            self.open_camera()
            speak_text("Camera opened")
            return
        if "close camera" in text:
            self.close_camera()
            speak_text("Camera closed")
            return

        # 💻 System info
        if "what's my ip" in text or "what is my ip" in text:
            ip = socket.gethostbyname(socket.gethostname())
            self.post_system(f"Bot: Your IP address is {ip}")
            speak_text(f"Your IP address is {ip}")
            return
        if "battery status" in text:
            battery = psutil.sensors_battery()
            if battery:
                percent = battery.percent
                plugged = "charging" if battery.power_plugged else "not charging"
                self.post_system(f"Bot: Battery is {percent}% and {plugged}")
                speak_text(f"Battery is {percent} percent and {plugged}")
            else:
                self.post_system("Bot: Battery info not available")
            return

        # 😄 Jokes
        if "joke" in text:
            joke = pyjokes.get_joke()
            self.post_system(f"Bot: {joke}")
            speak_text(joke)
            return

        # 🤖 Default: ask Gemini
        self.post_system("Bot: Thinking... (querying Gemini)")
        result = query_gemini(prompt)
        self.post_system(f"Bot: {result}")
        speak_text(result)
    

    def _camera_loop(self):
        cap = cv2.VideoCapture(0)
        while self.camera_running and cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # ✅ Works in thread
            cv2.imshow("Gemini Chatbot - Camera", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        cap.release()
        cv2.destroyAllWindows()
        self.post_system("Camera closed.")

    def open_camera(self):
        self.camera_running = True
        speak_text("Camera opened")
        speak_text("Press Q to close the camera.")
        self._camera_loop()  # Run in main thread to avoid issues with OpenCV GUI

    def close_camera(self):
        self.camera_running = False


    def greet_me(self):
        greeting = "Hello! I'm your Gemini-powered assistant. How can I help you today?"
        self.post_system(f"Bot: {greeting}")
        speak_text(greeting)

    def on_quit(self):
        if messagebox.askokcancel("Quit", "Quit the chatbot?"):
            self.root.quit()


if __name__ == "__main__":
    root = tk.Tk()
    app = GeminiChatApp(root)
    root.mainloop()
