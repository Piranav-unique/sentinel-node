from fastapi import FastAPI
import os
import glob
import subprocess
from datetime import datetime
from typing import Optional
import time
import httpx
import threading
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler
from sentinel_kg import SentinelKG

app = FastAPI()
kg_viz = SentinelKG(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs/sentinel_graph.html"))

# Initialize Transformer Model (Zero-Shot Classifier)
print("[*] Loading Transformer model (DistilBERT)...")
try:
    from transformers import pipeline
    # Using a small, fast model for local execution
    classifier = pipeline("zero-shot-classification", model="typeform/distilbert-base-uncased-mnli")
    print("[+] Transformer model loaded successfully.")
except Exception as e:
    print(f"[!] Could not load Transformer model: {e}")
    classifier = None


# Detect the directory where the script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Configuration (Relative paths)
CONFIG = {
    "LOG_DIR": os.getenv("SENTINEL_LOG_DIR", os.path.join(BASE_DIR, "logs")),
    "REMEDIATIONS_DIR": os.getenv("SENTINEL_REMEDIATIONS_DIR", os.path.join(BASE_DIR, "remediations")),
    "N8N_WEBHOOK_URL": os.getenv("N8N_WEBHOOK_URL", "https://bianca-unslimmed-amada.ngrok-free.dev/webhook-test/sentinel-test"),
}

def to_linux_path(win_path):
    """Converts a Windows WSL network path to a real Linux path for bash."""
    # Example: \\wsl.localhost\Ubuntu\home\piran -> /home/piran
    if win_path.startswith("\\\\wsl.localhost\\Ubuntu"):
        linux_path = win_path.replace("\\\\wsl.localhost\\Ubuntu", "").replace("\\", "/")
        return linux_path if linux_path else "/"
    return win_path

def read_file_safely(path, seek_pos=None):
    """Reads a file handle with UTF-8 primarily, fallback to UTF-16 for PowerShell compatibility."""
    # We try reading with utf-8-sig first to handle the BOM
    encodings = ["utf-8-sig", "utf-16", "latin-1"]
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc) as f:
                if seek_pos is not None:
                    f.seek(seek_pos)
                return f.read(), enc
        except (UnicodeDecodeError, UnicodeError):
            continue
    return "Error: Could not decode file content with known encodings.", "none"

@app.get("/")
def root():
    return {
        "message": "Sentinel-Node API is running",
        "version": "2.0.0",
        "config": {
            "log_dir": CONFIG["LOG_DIR"],
            "remediations_available": len(glob.glob(os.path.join(CONFIG["REMEDIATIONS_DIR"], "*.sh")))
        },
        "links": {
            "view_graph": "/graph"
        }
    }

@app.get("/graph")
def get_graph():
    """Returns the interactive Knowledge Graph HTML."""
    from fastapi.responses import FileResponse
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs/sentinel_graph.html")
    if os.path.exists(path):
        return FileResponse(path)
    return {"error": "Graph not generated yet. Trigger a remediation first!"}

@app.post("/analyze")
def analyze_log(data: dict):
    """Manually test the DistilBERT Transformer model."""
    text = data.get("text")
    if not text:
        return {"error": "No text provided"}
    
    if not classifier:
        return {"error": "Transformer model not loaded"}

    candidate_labels = ["Disk Failure", "Security Breach", "Brute Force", "Database Error", "Network Issue", "Generic Info"]
    result = classifier(text, candidate_labels)
    
    return {
        "text": text,
        "classification": result['labels'][0],
        "confidence": result['scores'][0],
        "all_scores": dict(zip(result['labels'], result['scores']))
    }

@app.get("/test-webhook")
def test_webhook():
    """Manual trigger to verify n8n connectivity."""
    content = "TEST: Manual Sentinel-Node Heartbeat"
    print(f"[*] Sending manual HEARTBEAT to {CONFIG['N8N_WEBHOOK_URL']}...")
    # Create a temporary handler to send the webhook
    handler = LogWatcher(CONFIG["N8N_WEBHOOK_URL"])
    handler.send_webhook("manual_test.log", content)
    return {"status": "test_sent", "target": CONFIG["N8N_WEBHOOK_URL"]}

@app.get("/logs")
def get_logs(file_name: Optional[str] = None):
    """
    Fetch logs dynamically. If file_name is provided, return only that file.
    Otherwise, return all .log files in the LOG_DIR.
    """
    logs = {}
    
    if file_name:
        # Security check: prevent directory traversal
        base_name = os.path.basename(file_name)
        path = os.path.join(CONFIG["LOG_DIR"], base_name)
        if os.path.exists(path):
            content, _ = read_file_safely(path)
            logs[base_name] = content
        else:
            return {"error": f"File {base_name} not found"}, 404
    else:
        # Scan for all .log files
        log_files = glob.glob(os.path.join(CONFIG["LOG_DIR"], "*.log"))
        for path in log_files:
            name = os.path.basename(path)
            content, _ = read_file_safely(path)
            logs[name] = content
    
    return {"logs": logs}

@app.post("/remediate")
def remediate(data: dict):
    issue_type = data.get("issue_type")
    if not issue_type:
        return {"status": "error", "message": "No issue_type provided"}

    # Slugify issue_type for file matching (e.g., "Disk Full" -> "disk_full")
    slug = issue_type.lower().replace(" ", "_")
    script_path = os.path.join(CONFIG["REMEDIATIONS_DIR"], f"{slug}.sh")
    
    action = f"Attempting remediation for: {issue_type}"
    status = "unknown"

    # 1. Check if a dedicated script exists in remediations/
    if os.path.exists(script_path):
        try:
            # Detect environment: Windows (nt) vs Linux (posix)
            is_windows = os.name == "nt"
            linux_script = to_linux_path(script_path)
            
            # Use 'wsl' prefix only if we are on Windows
            cmd_prefix = ["wsl"] if is_windows else []
            
            # Ensure script is executable
            subprocess.run(cmd_prefix + ["chmod", "+x", linux_script], check=True)
            
            # Execute the script
            result = subprocess.run(
                cmd_prefix + ["bash", linux_script],
                capture_output=True,
                text=True,
                check=True
            )
            status = "success"
            action = f"Executed script: {slug}.sh. Output: {result.stdout.strip()}"
        except subprocess.CalledProcessError as e:
            status = "failed"
            action = f"Script {slug}.sh failed with code {e.returncode}. Error: {e.stderr or e.stdout}"
        except Exception as e:
            status = "failed"
            action = f"Error executing script: {str(e)}"
    
    # 2. Fallback to generic simulation if specific script not found
    else:
        # You can add generic fallback logic here if desired
        status = "ignored"
        action = f"No remediation script found for '{issue_type}' at {script_path}. No action taken."

    # --- Update Knowledge Graph ---
    try:
        log_id = datetime.now().strftime("%H%M%S")
        kg_viz.add_incident(log_id, "Log trigger", issue_type, action)
    except Exception as e:
        print(f"[!] KG Update failed: {e}")

    return {"status": status, "action": action}



# --- Real-time Log Watcher Logic ---

class LogWatcher(FileSystemEventHandler):
    def __init__(self, webhook_url):
        self.webhook_url = webhook_url
        self.last_positions = {}
        # Pre-populate positions to avoid sending old logs on startup
        for log_file in glob.glob(os.path.join(CONFIG["LOG_DIR"], "*.log")):
            self.last_positions[log_file] = os.path.getsize(log_file)

    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith(".log"):
            self.process_log(event.src_path)

    def process_log(self, file_path):
        filename = os.path.basename(file_path)
        try:
            # We need to be careful with byte offsets in UTF-16
            # For simplicity in this logic, if it's an edit, we read the whole thing
            last_pos = self.last_positions.get(file_path, 0)
            current_size = os.path.getsize(file_path)

            if current_size > last_pos:
                # Appended content
                new_content, _ = read_file_safely(file_path, seek_pos=last_pos)
                self.last_positions[file_path] = current_size
                if new_content.strip():
                    print(f"[*] New log detected in {filename}, analyzing...")
                    
                    # --- AI ANALYTICS (Transformer) ---
                    issue_category = "Unknown"
                    confidence = 0.0
                    if classifier:
                        candidate_labels = ["Disk Failure", "Security Breach", "Brute Force", "Database Error", "Network Issue"]
                        result = classifier(new_content, candidate_labels)
                        issue_category = result['labels'][0]
                        confidence = result['scores'][0]
                        print(f"[+] AI Classification: {issue_category} ({confidence:.2f})")
                        
                        # --- UPDATE KNOWLEDGE GRAPH IMMEDIATELY ---
                        try:
                            log_id = datetime.now().strftime("%H%M%S")
                            kg_viz.add_incident(log_id, new_content[:30]+"...", issue_category, "Pending Analysis")
                        except Exception as e:
                            print(f"[!] KG Update failed: {e}")
                    
                    self.send_webhook(filename, new_content, category=issue_category, confidence=confidence)
            else:
                # Potential edit or truncation
                all_content, _ = read_file_safely(file_path)
                self.last_positions[file_path] = current_size
                if all_content.strip():
                    print(f"[*] File change (edit) detected in {filename}, pushing...")
                    self.send_webhook(filename, all_content)
        except Exception as e:
            print(f"[!] Error reading {filename}: {str(e)}")

    def send_webhook(self, filename, content, category="Unknown", confidence=0.0):
        payload = {
            "filename": filename,
            "logs": content.strip(),
            "timestamp": datetime.now().isoformat(),
            "source": "Sentinel-Node AI Watcher",
            "ai_analysis": {
                "category": category,
                "confidence": confidence,
                "model": "DistilBERT (Transformer)"
            },
            "type": "error" if "error" in content.lower() or confidence > 0.5 else "info"
        }
        # Run HTTP POST in a background thread
        threading.Thread(target=self._do_post, args=(payload,), daemon=True).start()

    def _do_post(self, payload):
        try:
            with httpx.Client() as client:
                response = client.post(self.webhook_url, json=payload, timeout=5)
                if response.status_code >= 400:
                    print(f"[!] Webhook failed with status {response.status_code}")
                # Log success only once to avoid spamming console
                else:
                    print(f"[+] Webhook triggered successfully for {payload['filename']}")
        except Exception as e:
            print(f"[!] Webhook connection error: {str(e)}")

def start_watcher():
    event_handler = LogWatcher(CONFIG["N8N_WEBHOOK_URL"])
    observer = PollingObserver()
    observer.schedule(event_handler, CONFIG["LOG_DIR"], recursive=False)
    observer.start()
    print(f"[*] Log watcher active on: {CONFIG['LOG_DIR']}")
    try:
        while True:
            time.sleep(1)
    except Exception as e:
        print(f"[!] Watcher error: {e}")
        observer.stop()
    observer.join()

@app.on_event("startup")
def startup_event():
    # Launch the log watcher in the background
    thread = threading.Thread(target=start_watcher, daemon=True)
    thread.start()
