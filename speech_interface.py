import speech_recognition as sr
import httpx
import time
import os

# Configuration
API_URL = "http://localhost:8000"
COMMANDS = {
    "check disk": "Disk Failure",
    "security report": "Security Breach",
    "fix database": "Database Error",
    "manual test": "Manual Sentinel-Node Heartbeat"
}

def send_command(text):
    """Sends the transcribed text to the Sentinel API."""
    print(f"[*] Sending command to API: {text}")
    try:
        # Check if the text matches a known command for simulation
        found_command = None
        for cmd, issue in COMMANDS.items():
            if cmd in text.lower():
                found_command = issue
                break
        
        if found_command:
            print(f"[+] Command recognized: Triggering {found_command} simulation...")
            response = httpx.post(f"{API_URL}/remediate", json={"issue_type": found_command}, timeout=10)
            print(f"[+] API Response: {response.json()}")
        else:
            print(f"[!] Command not recognized. Try saying 'check disk' or 'security report'.")
            
    except Exception as e:
        print(f"[!] API Error: {e}")

def listen_for_command():
    recognizer = sr.Recognizer()
    microphone = sr.Microphone()

    print("\n=== Sentinel-Node Speech Interface ===")
    print("Commands available: 'check disk', 'security report', 'fix database'")
    print("Listening... (Press Ctrl+C to stop)")

    with microphone as source:
        recognizer.adjust_for_ambient_noise(source)
        while True:
            try:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                print("[*] Processing speech...")
                text = recognizer.recognize_google(audio)
                print(f"[+] You said: {text}")
                send_command(text)
            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                print("[?] Could not understand audio")
            except sr.RequestError as e:
                print(f"[!] could not request results; {e}")
            except KeyboardInterrupt:
                break

if __name__ == "__main__":
    try:
        listen_for_command()
    except Exception as e:
        print(f"[!] Speech Interface Error: {e}")
        print("[TIP] Ensure 'SpeechRecognition' and 'PyAudio' are installed.")
