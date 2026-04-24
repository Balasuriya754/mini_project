from flask import Flask, request, jsonify
from flask_cors import CORS
import subprocess
import requests
import json
from datetime import datetime
import pyautogui
import base64
from io import BytesIO
from PIL import Image
import shutil

import psutil
import threading
import re
import time
import glob as glob_module
import smtplib
import imaplib
import email
from email.message import EmailMessage
try:
    import pyperclip
except ImportError:
    pyperclip = None
try:
    import pygetwindow as gw
except ImportError:
    gw = None
try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None
try:
    import pytesseract
except ImportError:
    pytesseract = None

import time

app = Flask(__name__)
CORS(app)

# Rate limiting implementation
tool_last_called = {}
RATE_LIMIT_INTERVAL = 3  # seconds between calls to same tool

def check_rate_limit(tool_name):
    """Check if a tool has been called too recently"""
    now = time.time()
    if tool_name in tool_last_called:
        elapsed = now - tool_last_called[tool_name]
        if elapsed < RATE_LIMIT_INTERVAL:
            return False, f"Rate limit exceeded. Please wait {int(RATE_LIMIT_INTERVAL - elapsed)} seconds before calling {tool_name} again."
    tool_last_called[tool_name] = now
    return True, None

# ---------- BASE WORKSPACE ----------
# Check if we are in Docker or Windows
import os
import platform

if platform.system() == "Windows":
    BASE_DIR = "C:/Desktop"
else:
    BASE_DIR = "/desktop"

os.makedirs(BASE_DIR, exist_ok=True)

def safe_path(path):
    path = path.replace("/desktop", BASE_DIR).replace("\\desktop", BASE_DIR)
    if os.path.isabs(path):
        return os.path.abspath(path)
    else:
        return os.path.abspath(os.path.join(BASE_DIR, path))


# ---------- FILE CREATE ----------
@app.route("/file_creation", methods=["POST"])
def file_creation():
    data = request.json
    print("FILE CREATION CALLED:", data)

    path = safe_path(data["path"])
    content = data.get("content", "")

    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w") as f:
        f.write(content)

    return jsonify({"result": f"File created at {path}"})


# ---------- FILE READ ----------
@app.route("/file_read", methods=["POST"])
def file_read():
    data = request.json
    print("FILE READ CALLED:", data)

    path = safe_path(data["path"])

    if not os.path.exists(path):
        return jsonify({"result": f"File not found: {path}"}), 404

    with open(path, "r") as f:
        content = f.read()

    return jsonify({"result": content})


# ---------- LIST FILES ----------
@app.route("/file_operations", methods=["POST"])
def file_operations():
    data = request.json
    print("FILE OPERATIONS CALLED:", data)

    path = safe_path(data.get("path", BASE_DIR))

    if not os.path.exists(path):
        return jsonify({"result": f"Path not found: {path}"}), 404

    files = os.listdir(path)
    return jsonify({"result": str(files)})


# ---------- FILE DELETE ----------
@app.route("/file_delete", methods=["POST"])
def file_delete():
    data = request.json
    print("FILE DELETE CALLED:", data)

    path = safe_path(data["path"])

    if not os.path.exists(path):
        return jsonify({"result": f"File not found: {path}"}), 404

    os.remove(path)
    return jsonify({"result": f"File deleted: {path}"})


# ---------- PYTHON EXECUTION ----------
@app.route("/execute_python", methods=["POST"])
def execute_python():
    data = request.json
    code = data["code"]
    print("PYTHON EXECUTION CALLED:", data)

    # Save code to a temp file and run it
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        file_path = f.name

    try:
        # On Windows, try 'python' first, then 'python3'
        import platform
        if platform.system() == "Windows":
            cmd = ["python", file_path]
        else:
            cmd = ["python3", file_path]

        result = subprocess.run(
            cmd,
            capture_output=True, text=True, timeout=15
        )
        os.unlink(file_path)  # Delete the temp file
        return jsonify({"stdout": result.stdout, "stderr": result.stderr, "success": True})
    except subprocess.TimeoutExpired:
        os.unlink(file_path)  # Delete the temp file
        return jsonify({"error": "Python execution timed out after 15 seconds", "success": False})
    except Exception as e:
        os.unlink(file_path)  # Delete the temp file
        return jsonify({"error": str(e), "success": False})


# ---------- SAFE SYSTEM COMMAND ----------
@app.route("/system_commands", methods=["POST"])
def system_commands():
    data = request.json
    print("SYSTEM COMMANDS CALLED:", data)

    cmd = data["command"]

    # Security: Restrict dangerous commands
    dangerous_patterns = [
        "rm ", "del ", "format", "shutdown", "reboot",
        "poweroff", "halt", "dd ", "mkfs", "passwd",
        ":>", ">", ">>", "wget", "curl", "mv ", "cp "
    ]

    cmd_lower = cmd.lower()
    for pattern in dangerous_patterns:
        if pattern in cmd_lower:
            return jsonify({"result": f"Command blocked for security: {cmd}", "success": False})

    # Security: Only allow safe commands from a whitelist
    safe_commands = [
        "dir", "ls", "pwd", "whoami", "hostname",
        "date", "time", "echo", "ping", "ipconfig",
        "ifconfig", "netstat", "ps", "top", "df", "du"
    ]

    # Extract base command
    base_cmd = cmd.split()[0].lower()
    if base_cmd not in safe_commands:
        return jsonify({"result": f"Command not in safe whitelist: {base_cmd}", "success": False})

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30  # 30 second timeout
        )
        output = result.stdout + result.stderr
        return jsonify({"result": output if output else "Command executed (no output)", "success": True})
    except subprocess.TimeoutExpired:
        return jsonify({"result": "Command timed out after 30 seconds", "success": False})
    except Exception as e:
        return jsonify({"result": f"Error executing command: {str(e)}", "success": False})


# ---------- MEMORY ----------
MEMORY_FILE = "memory.json"

def load_memory():
    """Load memory from file"""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_memory(memory):
    """Save memory to file"""
    with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(memory, f, indent=2, ensure_ascii=False)

@app.route("/memory_store", methods=["POST"])
def memory_store():
    data = request.json
    print("MEMORY STORE CALLED:", data)

    key = data["key"]
    value = data["value"]
    timestamp = datetime.now().isoformat()

    memory = load_memory()
    memory[key] = {
        "value": value,
        "timestamp": timestamp
    }
    save_memory(memory)

    return jsonify({"result": f"Stored in memory: {key}"})


@app.route("/memory_retrieve", methods=["POST"])
def memory_retrieve():
    data = request.json
    print("MEMORY RETRIEVE CALLED:", data)

    key = data["key"]

    memory = load_memory()
    if key in memory:
        return jsonify({"result": memory[key]["value"], "timestamp": memory[key]["timestamp"]})
    else:
        return jsonify({"result": "Key not found in memory"})


@app.route("/memory_list", methods=["GET"])
def memory_list():
    print("MEMORY LIST CALLED")

    memory = load_memory()
    return jsonify({"result": list(memory.keys())})


# ---------- SCREEN CAPTURE (VISION) ----------
@app.route("/screen_capture", methods=["GET"])
def screen_capture():
    """Takes a screenshot so the AI can 'see' what is happening"""
    print("SCREEN CAPTURE CALLED")

    # Check rate limit
    allowed, message = check_rate_limit("screen_capture")
    if not allowed:
        return jsonify({"result": message})

    # Enable fail-safe (recommended for safety)
    pyautogui.FAILSAFE = True

    try:
        screenshot = pyautogui.screenshot()
        # Save to desktop so you can see it
        path = os.path.join(BASE_DIR, "current_screen.png")
        screenshot.save(path)
        return jsonify({"result": f"Screenshot saved to {path}. Use this to find coordinates."})
    except Exception as e:
        return jsonify({"result": f"Error capturing screen: {str(e)}"})


# ---------- MOUSE CONTROL ----------
@app.route("/mouse_control", methods=["POST"])
def mouse_control():
    """Moves mouse and clicks: data = {'x': 100, 'y': 200, 'action': 'click'}"""
    data = request.json
    print("MOUSE CONTROL CALLED:", data)

    x = data.get("x")
    y = data.get("y")
    action = data.get("action", "move")  # move, click, double_click

    try:
        if x is not None and y is not None:
            if action == "click":
                pyautogui.click(x, y)
            elif action == "double_click":
                pyautogui.doubleClick(x, y)
            elif action == "right_click":
                pyautogui.rightClick(x, y)
            else:
                pyautogui.moveTo(x, y, duration=0.5)

        return jsonify({"result": f"Mouse {action} performed at {x}, {y}"})
    except Exception as e:
        return jsonify({"result": f"Error controlling mouse: {str(e)}"})


# ---------- KEYBOARD CONTROL ----------
@app.route("/keyboard_control", methods=["POST"])
def keyboard_control():
    """Types text or presses keys: data = {'text': 'hello', 'key': 'enter'}"""
    data = request.json
    print("KEYBOARD CONTROL CALLED:", data)

    text = data.get("text")
    key = data.get("key")
    hotkey = data.get("hotkey")  # For key combinations like 'ctrl+s'

    try:
        if text:
            pyautogui.write(text, interval=0.1)
        if key:
            pyautogui.press(key)
        if hotkey:
            # Split the hotkey string (e.g., "ctrl+s" -> ["ctrl", "s"])
            keys = hotkey.split('+')
            pyautogui.hotkey(*keys)

        return jsonify({"result": f"Typed '{text}' and/or pressed '{key}' and/or hotkey '{hotkey}'"})
    except Exception as e:
        return jsonify({"result": f"Error controlling keyboard: {str(e)}"})


# ---------- CLIPBOARD ----------
@app.route("/clipboard_read", methods=["GET"])
def clipboard_read():
    """Read text from the system clipboard"""
    print("CLIPBOARD READ CALLED")
    try:
        if pyperclip:
            content = pyperclip.paste()
        else:
            result = subprocess.run(
                ["powershell", "-command", "Get-Clipboard"],
                capture_output=True, text=True
            )
            content = result.stdout.strip()
        return jsonify({"result": content if content else "(clipboard is empty)"})
    except Exception as e:
        return jsonify({"result": f"Error reading clipboard: {str(e)}"})


@app.route("/clipboard_paste", methods=["POST"])
def clipboard_paste():
    """Set text on the system clipboard"""
    data = request.json
    print("CLIPBOARD PASTE CALLED:", data)
    text = data.get("text", "")
    try:
        if pyperclip:
            pyperclip.copy(text)
        else:
            process = subprocess.Popen(
                ["powershell", "-command", "-"],
                stdin=subprocess.PIPE, text=True
            )
            process.communicate(f"Set-Clipboard -Value '{text}'")
        return jsonify({"result": f"Copied {len(text)} characters to clipboard"})
    except Exception as e:
        return jsonify({"result": f"Error setting clipboard: {str(e)}"})


# ---------- FILE ENHANCEMENTS ----------
@app.route("/file_move", methods=["POST"])
def file_move():
    """Move or rename a file"""
    data = request.json
    print("FILE MOVE CALLED:", data)

    source = safe_path(data["source"])
    destination = safe_path(data["destination"])

    if not os.path.exists(source):
        return jsonify({"result": f"Source not found: {source}"}), 404

    try:
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.move(source, destination)
        return jsonify({"result": f"Moved {source} -> {destination}"})
    except Exception as e:
        return jsonify({"result": f"Error moving file: {str(e)}"})


@app.route("/file_info", methods=["POST"])
def file_info():
    """Get file metadata: size, modified date, type"""
    data = request.json
    print("FILE INFO CALLED:", data)

    path = safe_path(data["path"])

    if not os.path.exists(path):
        return jsonify({"result": f"Path not found: {path}"}), 404

    try:
        stat = os.stat(path)
        is_dir = os.path.isdir(path)
        size_bytes = stat.st_size
        modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        created = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")

        # Human-readable size
        if size_bytes < 1024:
            size_str = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            size_str = f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"

        ext = os.path.splitext(path)[1].lower()
        file_type = "directory" if is_dir else (ext if ext else "file")

        info = {
            "path": path,
            "type": file_type,
            "size": size_str,
            "size_bytes": size_bytes,
            "modified": modified,
            "created": created
        }
        return jsonify({"result": json.dumps(info, indent=2)})
    except Exception as e:
        return jsonify({"result": f"Error getting file info: {str(e)}"})


@app.route("/directory_create", methods=["POST"])
def directory_create():
    """Create a directory (including nested)"""
    data = request.json
    print("DIRECTORY CREATE CALLED:", data)

    path = safe_path(data["path"])

    try:
        os.makedirs(path, exist_ok=True)
        return jsonify({"result": f"Directory created: {path}"})
    except Exception as e:
        return jsonify({"result": f"Error creating directory: {str(e)}"})


# ---------- WINDOW MANAGEMENT ----------
@app.route("/window_list", methods=["GET"])
def window_list():
    """List all open windows with titles and positions"""
    print("WINDOW LIST CALLED")
    try:
        windows = []
        if gw:
            for win in gw.getAllWindows():
                if win.title:
                    try:
                        windows.append({
                            "title": win.title,
                            "left": win.left,
                            "top": win.top,
                            "width": win.width,
                            "height": win.height,
                            "active": win.isActive
                        })
                    except Exception:
                        windows.append({"title": win.title, "error": "could not read geometry"})
        else:
            result = subprocess.run(
                ["powershell", "-command",
                 "Get-Process | Where-Object {$_.MainWindowTitle} | "
                 "Select-Object MainWindowTitle, Id | ConvertTo-Json"],
                capture_output=True, text=True
            )
            windows = result.stdout.strip() if result.stdout.strip() else "[]"

        return jsonify({"result": json.dumps(windows, indent=2) if isinstance(windows, list) else windows})
    except Exception as e:
        return jsonify({"result": f"Error listing windows: {str(e)}"})


@app.route("/window_focus", methods=["POST"])
def window_focus():
    """Bring a window to the foreground by title"""
    data = request.json
    print("WINDOW FOCUS CALLED:", data)

    title = data.get("title", "")
    try:
        if gw:
            windows = gw.getWindowsWithTitle(title)
            if windows:
                win = windows[0]
                win.activate()
                return jsonify({"result": f"Focused window: {title}"})
            else:
                return jsonify({"result": f"No window found with title containing: {title}"})
        else:
            subprocess.run(
                ["powershell", "-command",
                 f"(New-Object -ComObject WScript.Shell).AppActivate('{title}')"],
                capture_output=True, text=True
            )
            return jsonify({"result": f"Attempted to focus: {title}"})
    except Exception as e:
        return jsonify({"result": f"Error focusing window: {str(e)}"})


@app.route("/window_resize", methods=["POST"])
def window_resize():
    """Move and/or resize a window by title"""
    data = request.json
    print("WINDOW RESIZE CALLED:", data)

    title = data.get("title", "")
    x = data.get("x")
    y = data.get("y")
    width = data.get("width")
    height = data.get("height")
    try:
        if gw:
            windows = gw.getWindowsWithTitle(title)
            if not windows:
                return jsonify({"result": f"No window found: {title}"})
            win = windows[0]
            if x is not None and y is not None:
                win.moveTo(x, y)
            if width is not None and height is not None:
                win.resizeTo(width, height)
            return jsonify({"result": f"Window '{title}' resized/moved"})
        else:
            return jsonify({"result": "pygetwindow not available, use pip install pygetwindow"})
    except Exception as e:
        return jsonify({"result": f"Error resizing window: {str(e)}"})


# ---------- PROCESS MANAGEMENT ----------
@app.route("/process_list", methods=["GET"])
def process_list():
    """List running processes (name, PID, CPU%, memory)"""
    print("PROCESS LIST CALLED")
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                processes.append({
                    "pid": info['pid'],
                    "name": info['name'],
                    "cpu_percent": info['cpu_percent'],
                    "memory_percent": round(info['memory_percent'], 1) if info['memory_percent'] else 0
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        # Sort by memory usage descending
        processes.sort(key=lambda p: p["memory_percent"], reverse=True)
        return jsonify({"result": json.dumps(processes[:50], indent=2)})
    except Exception as e:
        return jsonify({"result": f"Error listing processes: {str(e)}"})


@app.route("/process_kill", methods=["POST"])
def process_kill():
    """Kill a process by name or PID"""
    data = request.json
    print("PROCESS KILL CALLED:", data)

    name = data.get("name")
    pid = data.get("pid")
    killed = []

    try:
        if pid:
            proc = psutil.Process(pid)
            proc.kill()
            killed.append(str(pid))
        elif name:
            for proc in psutil.process_iter(['pid', 'name']):
                if name.lower() in proc.info['name'].lower():
                    try:
                        proc.kill()
                        killed.append(f"{proc.info['name']} (PID {proc.info['pid']})")
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue

        if killed:
            return jsonify({"result": f"Killed: {', '.join(killed)}"})
        else:
            return jsonify({"result": "No matching process found"})
    except Exception as e:
        return jsonify({"result": f"Error killing process: {str(e)}"})


@app.route("/app_launch", methods=["POST"])
def app_launch():
    """Launch an application by name or path"""
    data = request.json
    print("APP LAUNCH CALLED:", data)

    app_name = data.get("app", "")
    args = data.get("args", "")

    try:
        if platform.system() == "Windows":
            # Try common app name mappings
            app_map = {
                "copilot": "ms-copilot://",
                "ms-copilot": "ms-copilot://",
                "settings": "ms-settings:",
                "store": "Microsoft.WindowsStore",
                "microsoft store": "Microsoft.WindowsStore",
                "notepad": "notepad.exe",
                "chrome": "chrome.exe",
                "firefox": "firefox.exe",
                "edge": "msedge.exe",
                "calculator": "calc.exe",
                "cmd": "cmd.exe",
                "powershell": "powershell.exe",
                "task manager": "taskmgr.exe",
                "explorer": "explorer.exe",
                "paint": "mspaint.exe",
                "word": "winword.exe",
                "excel": "excel.exe",
                "powerpoint": "powerpnt.exe",
                "vscode": "code.exe",
                "terminal": "wt.exe",
                "onenote": "onenote.exe",
                "teams": "msteams.exe",
                "omen": "AD2F1837.OMENCommandCenter",
                "omen gaming hub": "AD2F1837.OMENCommandCenter",
                "omen light studio": "AD2F1837.OMENLightStudio",
            }

            target = app_map.get(app_name.lower().strip())

            # Fuzzy match: find closest key if exact match fails
            if not target:
                name = app_name.lower().strip()
                best_match = None
                best_score = 0
                for key in app_map:
                    # Count matching characters
                    score = sum(1 for c in name if c in key)
                    # Bonus for substring match
                    if key in name or name in key:
                        score += len(name)
                    if score > best_score:
                        best_score = score
                        best_match = key
                if best_score >= 3:
                    target = app_map[best_match]

            if not target:
                target = app_name

            # UWP/Store apps: launch via explorer protocol
            if target.startswith("AD2F1837.") or target.startswith("Microsoft.") or target.startswith("Windows."):
                subprocess.Popen(
                    f"explorer.exe shell:AppsFolder\\{target}!App",
                    shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
            else:
                os.startfile(target)

        else:
            subprocess.Popen([app_name] + args.split(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        return jsonify({"result": f"Launched: {app_name}"})
    except Exception as e:
        return jsonify({"result": f"Error launching app: {str(e)}"})


# ---------- SYSTEM INFO ----------
@app.route("/system_info", methods=["GET"])
def system_info():
    """Get system information: OS, CPU, RAM, disk usage"""
    print("SYSTEM INFO CALLED")

    # Check rate limit
    allowed, message = check_rate_limit("system_info")
    if not allowed:
        return jsonify({"result": message})

    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("C:/")

        info = {
            "os": platform.system(),
            "os_version": platform.version(),
            "hostname": platform.node(),
            "cpu_percent": cpu_percent,
            "cpu_count_physical": psutil.cpu_count(logical=False),
            "cpu_count_logical": psutil.cpu_count(logical=True),
            "ram_total_gb": round(memory.total / (1024**3), 1),
            "ram_used_gb": round(memory.used / (1024**3), 1),
            "ram_percent": memory.percent,
            "disk_total_gb": round(disk.total / (1024**3), 1),
            "disk_used_gb": round(disk.used / (1024**3), 1),
            "disk_free_gb": round(disk.free / (1024**3), 1),
            "disk_percent": disk.percent
        }
        return jsonify({"result": json.dumps(info, indent=2)})
    except Exception as e:
        return jsonify({"result": f"Error getting system info: {str(e)}"})


@app.route("/battery_status", methods=["GET"])
def battery_status():
    """Get laptop battery status"""
    print("BATTERY STATUS CALLED")
    try:
        battery = psutil.sensors_battery()
        if battery:
            info = {
                "percent": battery.percent,
                "plugged_in": battery.power_plugged,
                "secs_left": battery.secsleft if battery.secsleft != -1 else "calculating..."
            }
            return jsonify({"result": json.dumps(info, indent=2)})
        else:
            return jsonify({"result": "No battery detected (desktop or battery info unavailable)"})
    except Exception as e:
        return jsonify({"result": f"Error getting battery status: {str(e)}"})


# ---------- NETWORK ----------
@app.route("/web_scrape", methods=["POST"])
def web_scrape():
    """Extract readable text from a URL"""
    data = request.json
    print("WEB SCRAPE CALLED:", data)

    url = data["url"]
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        if BeautifulSoup:
            soup = BeautifulSoup(response.text, 'html.parser')
            # Remove script and style elements
            for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                tag.decompose()
            text = soup.get_text(separator='\n', strip=True)
            # Limit output
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            text = '\n'.join(lines[:200])
        else:
            text = response.text[:3000]

        return jsonify({"result": text[:5000]})
    except Exception as e:
        return jsonify({"result": f"Error scraping URL: {str(e)}"})


@app.route("/download_file", methods=["POST"])
def download_file():
    """Download a file from URL to desktop"""
    data = request.json
    print("DOWNLOAD FILE CALLED:", data)

    url = data["url"]
    filename = data.get("filename", "")
    try:
        if not filename:
            filename = url.split("/")[-1].split("?")[0]
            if not filename or '.' not in filename:
                filename = "downloaded_file"

        save_path = os.path.join(BASE_DIR, filename)
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()

        total = 0
        with open(save_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                total += len(chunk)

        size_mb = round(total / (1024 * 1024), 2)
        return jsonify({"result": f"Downloaded to {save_path} ({size_mb} MB)"})
    except Exception as e:
        return jsonify({"result": f"Error downloading file: {str(e)}"})


# ---------- NOTIFICATIONS ----------
@app.route("/notify", methods=["POST"])
def notify():
    """Show a Windows toast notification"""
    data = request.json
    print("NOTIFY CALLED:", data)

    title = data.get("title", "Notification")
    message = data.get("message", "")
    try:
        if platform.system() == "Windows":
            ps_cmd = (
                f'[System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms") | Out-Null; '
                f'$n = New-Object System.Windows.Forms.NotifyIcon; '
                f'$n.Icon = [System.Drawing.SystemIcons]::Information; '
                f'$n.Visible = $true; '
                f'$n.ShowBalloonTip(5000, "{title}", "{message}", "Info"); '
                f'Start-Sleep -Seconds 6; $n.Dispose()'
            )
            subprocess.Popen(
                ["powershell", "-command", ps_cmd],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        else:
            subprocess.Popen(
                ["notify-send", title, message],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        return jsonify({"result": f"Notification shown: {title} - {message}"})
    except Exception as e:
        return jsonify({"result": f"Error showing notification: {str(e)}"})


# ---------- TEXT UTILITIES ----------
@app.route("/text_to_speech", methods=["POST"])
def text_to_speech():
    """Speak text aloud using system TTS"""
    data = request.json
    print("TEXT TO SPEECH CALLED:", data)

    text = data.get("text", "")
    try:
        if platform.system() == "Windows":
            ps_cmd = (
                f'Add-Type -AssemblyName System.Speech; '
                f'$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; '
                f'$synth.Speak("{text}")'
            )
            subprocess.run(
                ["powershell", "-command", ps_cmd],
                capture_output=True, text=True, timeout=30
            )
        else:
            subprocess.Popen(
                ["espeak", text],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        return jsonify({"result": f"Spoke: {text[:50]}..."})
    except Exception as e:
        return jsonify({"result": f"Error in text-to-speech: {str(e)}"})


@app.route("/ocr", methods=["POST"])
def ocr():
    """Extract text from a screenshot or image file using OCR"""
    data = request.json
    print("OCR CALLED:", data)

    image_path = data.get("path")
    try:
        if image_path:
            path = safe_path(image_path)
            if not os.path.exists(path):
                return jsonify({"result": f"Image not found: {path}"}), 404
            img = Image.open(path)
        else:
            # Use current screenshot
            img = pyautogui.screenshot()

        if pytesseract:
            text = pytesseract.image_to_string(img)
            return jsonify({"result": text.strip() if text.strip() else "(no text detected)"})
        else:
            return jsonify({"result": "pytesseract not installed. Run: pip install pytesseract and install Tesseract OCR"})
    except Exception as e:
        return jsonify({"result": f"Error performing OCR: {str(e)}"})


# ---------- CODE SEARCH ----------
@app.route("/code_search", methods=["POST"])
def code_search():
    """Search for a string across all files in the workspace (Greps code)"""
    data = request.json
    query = data.get("query")
    results = []

    # Use BASE_DIR for search root
    search_root = BASE_DIR

    # Also search the project directory itself
    search_paths = [search_root, "D:/miniproject"]

    for search_path in search_paths:
        if not os.path.exists(search_path):
            continue

        for root, dirs, files in os.walk(search_path):
            # Skip common ignore directories
            dirs[:] = [d for d in dirs if d not in ['node_modules', '__pycache__', '.git', '.venv', 'venv', 'env']]

            for file in files:
                if file.endswith(('.py', '.js', '.html', '.css', '.json', '.txt', '.md', '.yml', '.yaml', '.sql', '.sh', '.bat', '.ts', '.tsx', '.jsx')):
                    full_path = os.path.join(root, file)
                    try:
                        with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                            for i, line in enumerate(f, 1):
                                if query.lower() in line.lower():
                                    # Escape the line for JSON safety
                                    safe_line = line.strip()[:200] if line.strip() else ""
                                    results.append(f"{full_path} [Line {i}]: {safe_line}")
                    except Exception:
                        continue

    return jsonify({"result": "\n".join(results[:100]) if results else "No matches found."})


# ---------- RUN AND REPORT ----------
@app.route("/run_and_report", methods=["POST"])
def run_and_report():
    """Runs a command and provides structured feedback for the agent to self-correct"""
    data = request.json
    cmd = data["command"]

    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)

        if result.returncode != 0:
            return jsonify({
                "success": False,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "instruction": "The command failed. Analyze the stderr, use 'file_read' to examine the code, and 'file_creation' to apply a fix."
            })
        return jsonify({"success": True, "stdout": result.stdout, "stderr": result.stderr})
    except subprocess.TimeoutExpired:
        return jsonify({
            "success": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": "Command timed out after 60 seconds",
            "instruction": "The command timed out. Consider optimizing the command or reducing workload."
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": str(e),
            "instruction": "An unexpected error occurred. Review the error details."
        })


# ---------- GIT MANAGER ----------
@app.route("/git_manager", methods=["POST"])
def git_manager():
    """Agentic Git control: action='status', 'diff', 'commit', 'branch', 'checkout', 'log'"""
    data = request.json
    action = data.get("action")
    message = data.get("message", "AI auto-commit")
    branch_name = data.get("branch")

    try:
        if action == "status":
            cmd = ["git", "status", "-s"]
        elif action == "diff":
            cmd = ["git", "diff", "HEAD"]
        elif action == "commit":
            cmd = ["git", "add", "."]
            subprocess.run(cmd, capture_output=True, text=True)
            cmd = ["git", "commit", "-m", message]
        elif action == "branch":
            cmd = ["git", "branch"]
        elif action == "checkout":
            if branch_name:
                cmd = ["git", "checkout", branch_name]
            else:
                return jsonify({"result": "Error: 'branch' parameter required for checkout action"})
        elif action == "create_branch":
            if branch_name:
                cmd = ["git", "checkout", "-b", branch_name]
            else:
                return jsonify({"result": "Error: 'branch' parameter required for create_branch action"})
        elif action == "log":
            cmd = ["git", "log", "--oneline", "-10"]
        else:
            return jsonify({"result": f"Unknown action: {action}. Valid actions: status, diff, commit, branch, checkout, create_branch, log"})

        result = subprocess.run(cmd, capture_output=True, text=True, cwd="D:/miniproject")
        return jsonify({"result": result.stdout + result.stderr})
    except Exception as e:
        return jsonify({"result": f"Error executing git command: {str(e)}"})


# ---------- BACKGROUND PROCESS MONITORING ----------
active_processes = {}
process_logs = {}

def _read_process_output(proc, name):
    """Background thread to read and store process output"""
    try:
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            if name not in process_logs:
                process_logs[name] = []
            process_logs[name].append(line.strip()[-500:])  # Limit log line length
            # Keep only last 1000 lines
            if len(process_logs[name]) > 1000:
                process_logs[name] = process_logs[name][-1000:]
    except:
        pass


@app.route("/start_background_app", methods=["POST"])
def start_background_app():
    """Start a server and return its logs without blocking"""
    data = request.json
    cmd = data["command"]
    name = data.get("name", "default")

    try:
        if name in active_processes:
            return jsonify({"result": f"Process {name} is already running. Use 'kill_process' to stop it first."})

        proc = subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        active_processes[name] = proc
        process_logs[name] = []

        # Start a thread to read output
        thread = threading.Thread(target=_read_process_output, args=(proc, name), daemon=True)
        thread.start()

        return jsonify({"result": f"Process {name} started in background. Use /check_logs to monitor output."})
    except Exception as e:
        return jsonify({"result": f"Error starting background process: {str(e)}"})


@app.route("/check_logs", methods=["POST"])
def check_logs():
    """Read the latest logs from a background process"""
    name = request.json.get("name", "default")

    if name not in active_processes:
        return jsonify({"result": f"Process {name} not found. Use /list_processes to see active processes."})

    proc = active_processes[name]

    if proc.poll() is not None:
        status = "exited"
        logs = "\n".join(process_logs.get(name, []))
    else:
        status = "running"
        logs = "\n".join(process_logs.get(name, [])[-50:])

    return jsonify({
        "status": status,
        "name": name,
        "logs": logs[-5000:] if logs else "No logs yet"
    })


@app.route("/list_processes", methods=["GET"])
def list_processes():
    """List all active background processes"""
    processes = []
    for name, proc in active_processes.items():
        status = "running" if proc.poll() is None else "exited"
        processes.append({"name": name, "status": status})

    return jsonify({"result": json.dumps(processes, indent=2)})


@app.route("/kill_process", methods=["POST"])
def kill_process():
    """Stop a background process"""
    name = request.json.get("name")

    if name not in active_processes:
        return jsonify({"result": f"Process {name} not found."})

    proc = active_processes[name]
    try:
        proc.terminate()
        time.sleep(0.5)
        if proc.poll() is None:
            proc.kill()
        del active_processes[name]
        return jsonify({"result": f"Process {name} stopped."})
    except Exception as e:
        return jsonify({"result": f"Error stopping process: {str(e)}"})


# ---------- PLANNING MODE ----------
PLAN_FILE = "execution_plan.json"

@app.route("/update_plan", methods=["POST"])
def update_plan():
    """Create or update a multi-step execution plan"""
    data = request.json
    steps = data.get("steps", [])
    current_step = data.get("current_step", 0)
    status = data.get("status", "active")  # active, completed, failed

    plan = {
        "steps": steps,
        "current_step": current_step,
        "status": status,
        "updated": datetime.now().isoformat()
    }

    try:
        with open(PLAN_FILE, 'w', encoding='utf-8') as f:
            json.dump(plan, f, indent=2)
        return jsonify({"result": f"Plan updated: {len(steps)} steps, current: {current_step}, status: {status}"})
    except Exception as e:
        return jsonify({"result": f"Error updating plan: {str(e)}"})


@app.route("/get_plan", methods=["GET"])
def get_plan():
    """Retrieve the current execution plan"""
    if not os.path.exists(PLAN_FILE):
        return jsonify({"result": "No active plan. Use /update_plan to create one."})

    try:
        with open(PLAN_FILE, 'r', encoding='utf-8') as f:
            plan = json.load(f)
        return jsonify({"result": json.dumps(plan, indent=2)})
    except Exception as e:
        return jsonify({"result": f"Error reading plan: {str(e)}"})


@app.route("/clear_plan", methods=["POST"])
def clear_plan():
    """Clear the current execution plan"""
    try:
        if os.path.exists(PLAN_FILE):
            os.remove(PLAN_FILE)
        return jsonify({"result": "Plan cleared."})
    except Exception as e:
        return jsonify({"result": f"Error clearing plan: {str(e)}"})


# ---------- EMAIL AUTOMATION ----------
# Import configuration
try:
    from config import EMAIL_CONFIG
    EMAIL_USER = EMAIL_CONFIG["user"]
    EMAIL_PASS = EMAIL_CONFIG["password"]
    SMTP_SERVER = EMAIL_CONFIG["smtp_server"]
    IMAP_SERVER = EMAIL_CONFIG["imap_server"]
    SMTP_PORT = EMAIL_CONFIG.get("port", 465)  # Default to 465 if not specified
except ImportError:
    # Fallback to hardcoded values if config module not found
    EMAIL_USER = "rajkavi754@gmail.com"
    EMAIL_PASS = "rasl idou wwaw ulux"
    SMTP_SERVER = "smtp.gmail.com"
    IMAP_SERVER = "imap.gmail.com"
    SMTP_PORT = 465

@app.route("/email_send", methods=["POST"])
def email_send():
    """Send an email autonomously"""
    data = request.json
    print("EMAIL SEND CALLED:", data)

    recipient = data.get("to")
    subject = data.get("subject")
    body = data.get("body")

    if not recipient or not subject or not body:
        return jsonify({"result": "Error: Missing required fields: to, subject, body"})

    msg = EmailMessage()
    msg.set_content(body)
    msg['Subject'] = subject
    msg['From'] = EMAIL_USER
    msg['To'] = recipient

    # Try primary configured port first
    try:
        # Use a timeout to prevent the server from hanging
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, timeout=10) as smtp:
            smtp.login(EMAIL_USER, EMAIL_PASS)
            smtp.send_message(msg)
        return jsonify({"result": f"Email successfully sent to {recipient} via port {SMTP_PORT}"})
    except smtplib.SMTPAuthenticationError:
        return jsonify({"result": "Authentication Failed: Check if your App Password is correct and 2FA is enabled."})
    except Exception as e:
        # This will tell you if it's a ConnectionTimeout, DNS issue, or something else
        error_msg = str(e)

        # Try alternative port 587 with STARTTLS if SSL fails
        if "SSL" in error_msg or "timeout" in error_msg.lower() or "connection" in error_msg.lower():
            try:
                with smtplib.SMTP(SMTP_SERVER, 587, timeout=10) as smtp:
                    smtp.starttls()  # Secure the connection
                    smtp.login(EMAIL_USER, EMAIL_PASS)
                    smtp.send_message(msg)
                return jsonify({"result": f"Email successfully sent via port 587 to {recipient}"})
            except smtplib.SMTPAuthenticationError:
                return jsonify({"result": f"Authentication Failed on both ports ({SMTP_PORT} and 587): Check if your App Password is correct and 2FA is enabled."})
            except Exception as alt_e:
                return jsonify({"result": f"Failed to send email on both ports ({SMTP_PORT} and 587): {str(alt_e)}"})
        else:
            return jsonify({"result": f"Failed to send email on port {SMTP_PORT}: {error_msg}"})

@app.route("/email_check_inbox", methods=["POST"])
def email_check_inbox():
    """Check the latest emails (Read last X messages)"""
    data = request.json
    count = data.get("count", 3) # Default check last 3 emails

    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, timeout=10)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select("inbox")

        # Search for all emails
        status, messages = mail.search(None, 'ALL')
        email_ids = messages[0].split()

        results = []
        # Get the last 'count' emails
        for i in range(len(email_ids), len(email_ids) - min(count, len(email_ids)), -1):
            if i <= 0: break
            res, msg_data = mail.fetch(email_ids[i-1], "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    subject = msg["subject"]
                    sender = msg["from"]
                    # Get body
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode()
                                break
                    else:
                        body = msg.get_payload(decode=True).decode()

                    results.append({
                        "from": sender,
                        "subject": subject,
                        "body": body[:200] + "..." # Truncate for AI context
                    })
        mail.close()
        mail.logout()
        return jsonify({"result": json.dumps(results, indent=2)})
    except Exception as e:
        return jsonify({"result": f"Error checking email: {str(e)}"})

# ---------- WEB SEARCH ----------
@app.route("/web_search", methods=["POST"])
def web_search():
    data = request.json
    query = data["query"]

    print("WEB SEARCH CALLED:", data)

    # Using DuckDuckGo API (safer than HTML scraping)
    import urllib.parse
    encoded_query = urllib.parse.quote(query.encode('utf-8'))
    url = f"https://api.duckduckgo.com/?q={encoded_query}&format=json&no_html=1&skip_disambig=1"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()

        # Extract relevant information from the API response
        results = []

        # Add heading if available
        if data.get("Heading"):
            results.append(f"Topic: {data['Heading']}")

        # Add abstract if available
        if data.get("Abstract"):
            results.append(f"Summary: {data['Abstract']}")

        # Add results from RelatedTopics if available
        if data.get("RelatedTopics"):
            for topic in data["RelatedTopics"][:3]:  # Limit to first 3 topics
                if "Text" in topic and "FirstURL" in topic:
                    results.append(f"- {topic['Text']}")

        result_text = "\n".join(results) if results else "No results found"

        return jsonify({"result": result_text[:2000]})  # Limit response size
    except Exception as e:
        return jsonify({"result": f"Error performing search: {str(e)}"})


# Serve health check
@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "MCP Server is running", "service": "email_automation", "version": "1.0.0"})


# ---------- OPENAPI ----------
@app.route("/openapi.json", methods=["GET"])
def openapi():
    return jsonify({
        "openapi": "3.0.0",
        "info": {
            "title": "AI MCP Server",
            "version": "1.0.0"
        },
        "servers": [{"url": "http://mcp-server:5001"}],
        "paths": {
            "/file_creation": {
                "post": {
                    "operationId": "file_creation",
                    "summary": "Create a file. Use /desktop/filename.py for Desktop. Example: /desktop/script.py",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {
                                            "type": "string",
                                            "description": "Full path to file. Desktop = /desktop/. Example: /desktop/hello.py"
                                        },
                                        "content": {
                                            "type": "string",
                                            "description": "Text content to write into the file"
                                        }
                                    },
                                    "required": ["path", "content"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/file_read": {
                "post": {
                    "operationId": "file_read",
                    "summary": "Read contents of a file. Example path: /desktop/hello.py",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {"type": "string", "description": "Full path to file"}
                                    },
                                    "required": ["path"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "File contents",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/file_operations": {
                "post": {
                    "operationId": "file_operations",
                    "summary": "List files in a directory. Default is /desktop",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {"type": "string", "description": "Directory path, e.g. /desktop"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "List of files",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/file_delete": {
                "post": {
                    "operationId": "file_delete",
                    "summary": "Delete a file. Example path: /desktop/hello.py",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {"type": "string", "description": "Full path to file to delete"}
                                    },
                                    "required": ["path"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/system_commands": {
                "post": {
                    "operationId": "system_commands",
                    "summary": "Run a shell command inside the container. Example: 'ls /desktop'",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "command": {
                                            "type": "string",
                                            "description": "Shell command, e.g. 'ls /desktop' or 'python /desktop/script.py'"
                                        }
                                    },
                                    "required": ["command"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Command output",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/web_search": {
                "post": {
                    "operationId": "web_search",
                    "summary": "Search the internet for current information",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "query": {"type": "string", "description": "Search query, e.g. 'latest Python frameworks'"}
                                    },
                                    "required": ["query"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Search results",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "result": {"type": "string", "description": "Search results content"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/memory_store": {
                "post": {
                    "operationId": "memory_store",
                    "summary": "Store information in persistent memory",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "key": {"type": "string", "description": "Unique identifier for the stored information"},
                                        "value": {"type": "string", "description": "Value to store in memory"}
                                    },
                                    "required": ["key", "value"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/memory_retrieve": {
                "post": {
                    "operationId": "memory_retrieve",
                    "summary": "Retrieve information from persistent memory",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "key": {"type": "string", "description": "Identifier of information to retrieve"}
                                    },
                                    "required": ["key"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Retrieved information",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "result": {"type": "string", "description": "Stored value"},
                                            "timestamp": {"type": "string", "description": "When it was stored"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/memory_list": {
                "get": {
                    "operationId": "memory_list",
                    "summary": "List all keys in persistent memory",
                    "responses": {
                        "200": {
                            "description": "List of memory keys",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "result": {"type": "array", "items": {"type": "string"}}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/execute_python": {
                "post": {
                    "operationId": "execute_python",
                    "summary": "Execute Python code and return the output",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "code": {"type": "string", "description": "Python code to execute"}
                                    },
                                    "required": ["code"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Execution results",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "stdout": {"type": "string", "description": "Standard output"},
                                            "stderr": {"type": "string", "description": "Standard error"},
                                            "success": {"type": "boolean", "description": "Whether execution was successful"},
                                            "error": {"type": "string", "description": "Error message if execution failed"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/screen_capture": {
                "get": {
                    "operationId": "screen_capture",
                    "summary": "Take a screenshot of the current screen",
                    "responses": {
                        "200": {
                            "description": "Screenshot result",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "result": {"type": "string", "description": "Result message with path to screenshot"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/mouse_control": {
                "post": {
                    "operationId": "mouse_control",
                    "summary": "Control the mouse: move, click, etc. Example: {'x': 100, 'y': 200, 'action': 'click'}",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "x": {"type": "integer", "description": "X coordinate"},
                                        "y": {"type": "integer", "description": "Y coordinate"},
                                        "action": {"type": "string", "description": "Action: move, click, double_click, right_click"}
                                    },
                                    "required": ["x", "y"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Mouse control result",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "result": {"type": "string", "description": "Result message"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/keyboard_control": {
                "post": {
                    "operationId": "keyboard_control",
                    "summary": "Control the keyboard: type text or press keys. Example: {'text': 'hello', 'key': 'enter', 'hotkey': 'ctrl+s'}",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string", "description": "Text to type"},
                                        "key": {"type": "string", "description": "Single key to press"},
                                        "hotkey": {"type": "string", "description": "Key combination to press, e.g. 'ctrl+s'"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Keyboard control result",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "result": {"type": "string", "description": "Result message"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/clipboard_read": {
                "get": {
                    "operationId": "clipboard_read",
                    "summary": "Read text from the system clipboard",
                    "responses": {
                        "200": {
                            "description": "Clipboard content",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/clipboard_paste": {
                "post": {
                    "operationId": "clipboard_paste",
                    "summary": "Set text on the system clipboard",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string", "description": "Text to copy to clipboard"}
                                    },
                                    "required": ["text"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/file_move": {
                "post": {
                    "operationId": "file_move",
                    "summary": "Move or rename a file",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "source": {"type": "string", "description": "Source file path"},
                                        "destination": {"type": "string", "description": "Destination path"}
                                    },
                                    "required": ["source", "destination"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/file_info": {
                "post": {
                    "operationId": "file_info",
                    "summary": "Get file metadata: size, modified date, type",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {"type": "string", "description": "File path"}
                                    },
                                    "required": ["path"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "File metadata",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/directory_create": {
                "post": {
                    "operationId": "directory_create",
                    "summary": "Create a directory (including nested)",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {"type": "string", "description": "Directory path to create"}
                                    },
                                    "required": ["path"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/window_list": {
                "get": {
                    "operationId": "window_list",
                    "summary": "List all open windows with titles and positions",
                    "responses": {
                        "200": {
                            "description": "Window list",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/window_focus": {
                "post": {
                    "operationId": "window_focus",
                    "summary": "Bring a window to the foreground by title",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "title": {"type": "string", "description": "Window title (partial match)"}
                                    },
                                    "required": ["title"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/window_resize": {
                "post": {
                    "operationId": "window_resize",
                    "summary": "Move and/or resize a window by title",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "title": {"type": "string", "description": "Window title"},
                                        "x": {"type": "integer", "description": "X position"},
                                        "y": {"type": "integer", "description": "Y position"},
                                        "width": {"type": "integer", "description": "Window width"},
                                        "height": {"type": "integer", "description": "Window height"}
                                    },
                                    "required": ["title"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/process_list": {
                "get": {
                    "operationId": "process_list",
                    "summary": "List running processes (name, PID, CPU%, memory)",
                    "responses": {
                        "200": {
                            "description": "Process list",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/process_kill": {
                "post": {
                    "operationId": "process_kill",
                    "summary": "Kill a process by name or PID",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string", "description": "Process name (partial match)"},
                                        "pid": {"type": "integer", "description": "Process ID"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app_launch": {
                "post": {
                    "operationId": "app_launch",
                    "summary": "Launch an application by name or path",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "app": {"type": "string", "description": "App name or path, e.g. 'notepad', 'chrome', 'C:/path/to/app.exe'"},
                                        "args": {"type": "string", "description": "Optional arguments"}
                                    },
                                    "required": ["app"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/system_info": {
                "get": {
                    "operationId": "system_info",
                    "summary": "Get system information: OS, CPU, RAM, disk usage",
                    "responses": {
                        "200": {
                            "description": "System info",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/battery_status": {
                "get": {
                    "operationId": "battery_status",
                    "summary": "Get laptop battery status",
                    "responses": {
                        "200": {
                            "description": "Battery info",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/web_scrape": {
                "post": {
                    "operationId": "web_scrape",
                    "summary": "Extract readable text from a URL",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "url": {"type": "string", "description": "URL to scrape"}
                                    },
                                    "required": ["url"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Scraped text",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/download_file": {
                "post": {
                    "operationId": "download_file",
                    "summary": "Download a file from URL to desktop",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "url": {"type": "string", "description": "URL to download from"},
                                        "filename": {"type": "string", "description": "Optional custom filename"}
                                    },
                                    "required": ["url"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Download result",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/notify": {
                "post": {
                    "operationId": "notify",
                    "summary": "Show a Windows toast notification",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "title": {"type": "string", "description": "Notification title"},
                                        "message": {"type": "string", "description": "Notification message"}
                                    },
                                    "required": ["message"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/text_to_speech": {
                "post": {
                    "operationId": "text_to_speech",
                    "summary": "Speak text aloud using system TTS",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string", "description": "Text to speak"}
                                    },
                                    "required": ["text"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/ocr": {
                "post": {
                    "operationId": "ocr",
                    "summary": "Extract text from a screenshot or image file using OCR",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "path": {"type": "string", "description": "Optional image file path. If omitted, uses current screenshot."}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "OCR result",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/email_send": {
                "post": {
                    "operationId": "email_send",
                    "summary": "Send an email autonomously to a recipient with subject and body. Tries port 465 (SSL) first, then falls back to port 587 (STARTTLS) if needed.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "to": {"type": "string", "description": "Recipient email address"},
                                        "subject": {"type": "string", "description": "Subject of the email"},
                                        "body": {"type": "string", "description": "Content of the email"}
                                    },
                                    "required": ["to", "subject", "body"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Email sent result with success or error message",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/email_check_inbox": {
                "post": {
                    "operationId": "email_check_inbox",
                    "summary": "Check the latest emails in the inbox (reads last X messages)",
                    "requestBody": {
                        "required": False,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "count": {"type": "integer", "description": "Number of recent emails to check (default: 3, max: 10)"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Inbox contents with error handling",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"result": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    })


if __name__ == "__main__":
    # Import configuration for server settings
    try:
        from config import SERVER_CONFIG, BASE_DIR
        HOST = SERVER_CONFIG["host"]
        PORT = SERVER_CONFIG["port"]
        DEBUG = SERVER_CONFIG["debug"]
    except ImportError:
        # Fallback to default values
        HOST = "0.0.0.0"
        PORT = 5001
        DEBUG = False

    print(f"MCP Server running on {HOST}:{PORT}")
    print(f"Default workspace: {BASE_DIR}")
    print(f"Debug mode: {DEBUG}")

    app.run(host=HOST, port=PORT, debug=DEBUG)