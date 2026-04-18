import os
import time
from datetime import datetime

# Paths (Relative to project root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE = os.path.join(BASE_DIR, "logs", "server.log")

# Ensure logs directory exists
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

SAMPLES = {
    "1": ("[TIMESTAMP] ERROR: System partition /home/piran is 99% full. Disk space critical.", "Disk Failure"),
    "2": ("[TIMESTAMP] CRITICAL: Unauthorized sudo execution detected. User 'guest' attempted to access /etc/shadow. Security breach suspected.", "Security Breach"),
    "3": ("[TIMESTAMP] WARNING: Multiple failed login attempts for user 'root' from IP 192.168.1.105. Potential SSH brute force.", "Brute Force"),
    "4": ("[TIMESTAMP] ERROR: Connection lost to remote database at 10.0.0.5:5432. Service 'api-gateway' is failing.", "Database Error"),
    "5": ("[TIMESTAMP] INFO: System maintenance started. Cleaning up temp files.", "Generic Info"),
}

def log_event(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_msg = message.replace("[TIMESTAMP]", timestamp)
    with open(LOG_FILE, "a") as f:
        f.write(formatted_msg + "\n")
    print(f"[+] Logged: {formatted_msg}")

def main():
    print("=== Sentinel-Node Log Simulator ===")
    print("Select a log type to generate:")
    for key, (msg, name) in SAMPLES.items():
        print(f"{key}. {name}")
    print("6. Random Stream (every 5 seconds)")
    print("q. Quit")

    while True:
        choice = input("\nChoice > ").strip().lower()
        if choice == "q":
            break
        elif choice in SAMPLES:
            log_event(SAMPLES[choice][0])
        elif choice == "6":
            print("[*] Starting random stream... Press Ctrl+C to stop.")
            try:
                import random
                while True:
                    key = random.choice(list(SAMPLES.keys()))
                    log_event(SAMPLES[key][0])
                    time.sleep(5)
            except KeyboardInterrupt:
                print("\n[*] Random stream stopped.")
        else:
            print("[!] Invalid choice.")

if __name__ == "__main__":
    main()
