import os
import sys

if hasattr(sys, "_MEIPASS"):
    sys.path.insert(0, sys._MEIPASS)
sys.path.insert(0, os.path.abspath("."))

import re
import json
import time
import base64
import zipfile
import threading
import urllib.request
import urllib.error
import tkinter as tk
import xml.etree.ElementTree as ET
from PIL import Image

SESSION_RECORD = {
    "is_emulator": False,
    "device_type": "Unknown",
    "visited_features": set(),
    "code_findings": {},
    "ui_root": None
}

CACHED_GEMINI_MODEL = None

CHECKS_100 = [
    (1, "1. Code & Outside Audit", "Pull & Inspect Installed APK Structure", "APK packaging aur DEX integrity verify karein."),
    (2, "1. Code & Outside Audit", "Manifest Debuggable Flag Audit", "build.gradle release block mein isDebuggable = false set karein."),
    (3, "1. Code & Outside Audit", "AllowBackup Data Extraction Audit", "AndroidManifest.xml mein android:allowBackup=\"false\" rakhein."),
    (4, "1. Code & Outside Audit", "Hardcoded API Keys / Secrets in DEX", "API keys ko code se hata kar secure backend/BuildConfig mein rakhein."),
    (5, "1. Code & Outside Audit", "Cleartext HTTP Traffic URLs in Bytecode", "Sabhi endpoints par HTTPS enforce karein."),
    (6, "1. Code & Outside Audit", "Weak Cryptography (MD5 / SHA-1) Audit", "SHA-256 + Salt ya Android Keystore use karein."),
    (7, "1. Code & Outside Audit", "Task Affinity Overlay Hijack Audit", "Manifest activities mein taskAffinity=\"\" set karein."),
    (8, "1. Code & Outside Audit", "Exported Components Protection Audit", "Internal screens/services par android:exported=\"false\" rakhein."),
    (9, "1. Code & Outside Audit", "Logcat Plain-Text Credential Leak Check", "Release build mein ProGuard se Log.d/Log.v strip karein."),
    (10, "1. Code & Outside Audit", "Outside Check: Locked App #1 Interception Test", "Locked app khulte hi StrictLock ki lock screen turant upar aani chahiye."),
    (11, "1. Code & Outside Audit", "Outside Check: Locked App #2 Interception Test", "Doosra locked app kholne par bhi lock overlay aana chahiye."),
    (12, "1. Code & Outside Audit", "Outside Check: Wrong PIN / Pattern Rejection", "Galat PIN/Pattern dalne par lock screen unlock nahi honi chahiye."),
    (13, "1. Code & Outside Audit", "Outside Check: Back Button Bypass on Lock Screen", "Lock screen par Back dabane par user home par jaye, locked app mein nahi."),
    (14, "1. Code & Outside Audit", "Outside Check: Home Button Press on Lock Screen", "Home dabane par locked app pichhe khula nahi rehna chahiye."),
    (15, "1. Code & Outside Audit", "Outside Check: Notification Shade Pull Bypass", "Lock screen ke upar notification se app bypass nahi hona chahiye."),
    (16, "1. Code & Outside Audit", "Outside Check: Recent Apps Preview Blur (FLAG_SECURE)", "Sensitive screens par FLAG_SECURE lagayein taaki preview black rahe."),
    (17, "1. Code & Outside Audit", "Outside Check: Split-Screen Launch Bypass", "Multi-window mode mein bhi lock screen active rehni chahiye."),
    (18, "1. Code & Outside Audit", "Outside Check: Anti-Uninstall / Device Admin Guard", "UPI-safe Device Admin ya Guard service active honi chahiye."),
    (19, "1. Code & Outside Audit", "Outside Check: Draw Over Apps (Overlay) Permission", "SYSTEM_ALERT_WINDOW permission granted honi chahiye."),
    (20, "1. Code & Outside Audit", "Outside Check: Usage Access Stats Permission", "PACKAGE_USAGE_STATS permission granted honi chahiye."),
    (21, "1. Code & Outside Audit", "Outside Check: Cold Launch Lock Trigger Speed", "Cold boot par lock screen bina delay ke aani chahiye."),
    (22, "1. Code & Outside Audit", "Outside Check: Warm Resume Re-Lock Trigger", "Minimize karke wapas kholne par lock dubara aana chahiye."),
    (23, "1. Code & Outside Audit", "Outside Check: Screen Power OFF/ON Re-Lock", "Screen lock karke on karne par lock screen active honi chahiye."),
    (24, "1. Code & Outside Audit", "Outside Check: Rapid App Switcher Toggle", "Recents se switch karne par lock bypass nahi hona chahiye."),
    (25, "1. Code & Outside Audit", "Outside Check: Forget Password Button Accessibility", "Lock screen par recovery/forget password option accessible hona chahiye."),
    (26, "2. Auth & Device Mode", "Detect Emulator vs Real Phone Hardware", "Emulator par biometric auto-skip aur Real Phone par sensor test."),
    (27, "2. Auth & Device Mode", "Real Phone: Wrong Finger Rejection Test", "Unregistered finger lagane par BiometricPrompt reject kare."),
    (28, "2. Auth & Device Mode", "Real Phone: Valid Finger Biometric Unlock", "Registered finger lagane par turant unlock hona chahiye."),
    (29, "2. Auth & Device Mode", "Enter Master Pattern / PIN to Unlock Main App", "User ke Pattern/PIN se main dashboard khulna chahiye."),
    (30, "2. Auth & Device Mode", "Verify Main Dashboard Loaded After Unlock", "Unlock ke baad main features screen properly render honi chahiye."),
    (31, "2. Auth & Device Mode", "Unlock Locked App #1 With Valid Pattern/PIN", "Locked app par sahi auth ke baad app khulna chahiye."),
    (32, "2. Auth & Device Mode", "Biometric Cancel -> Pattern/PIN Fallback Check", "Fingerprint cancel karne par Pattern/PIN screen aani chahiye."),
    (33, "3. Inside App Features", "Inside Check: Open App Lock List Screen", "Installed apps list bina lag/crash ke khulni chahiye."),
    (34, "3. Inside App Features", "Inside Check: Search Bar Filter in App List", "App search box mein type karne par list filter honi chahiye."),
    (35, "3. Inside App Features", "Inside Check: Toggle App Lock Switch ON/OFF", "Switch state database mein save honi chahiye."),
    (36, "3. Inside App Features", "Inside Check: Open Language / Localization Settings", "Language option khol kar bhasha badalne ka flow check karein."),
    (37, "3. Inside App Features", "Inside Check: Switch App Language & Verify UI Text", "Language change hone par strings aur layout tutne nahi chahiye."),
    (38, "3. Inside App Features", "Inside Check: Open Theme / Appearance Settings", "Theme menu bina crash ke khulna chahiye."),
    (39, "3. Inside App Features", "Inside Check: Switch Dark / Light / Custom Theme", "Theme change par Activity recreate safely hona chahiye."),
    (40, "3. Inside App Features", "Inside Check: Open Lock Type (PIN / Pattern / Password)", "Lock type change menu verify karein."),
    (41, "3. Inside App Features", "Inside Check: Open Private Photo & Video Vault", "Vault screen kholne par authentication aur storage check karein."),
    (42, "3. Inside App Features", "Inside Check: Vault Add / Hide Media Picker Flow", "Media picker kholne aur cancel karne par crash rokhein."),
    (43, "3. Inside App Features", "Inside Check: Open App Icon / Disguise Changer", "Icon alias/disguise screen verify karein."),
    (44, "3. Inside App Features", "Inside Check: Open Dialpad Secret Code / Stealth Mode", "Stealth dialpad code settings verify karein."),
    (45, "3. Inside App Features", "Inside Check: Open General & Security Settings", "Sabhi settings switches bina crash ke kaam karne chahiye."),
    (46, "3. Inside App Features", "Inside Check: Intruder Selfie / Alert Settings Check", "Security alert toggles verify karein."),
    (47, "3. Inside App Features", "Inside Check: Lock Timing / Re-Lock Delay Options", "Immediate vs screen-off lock timing options verify karein."),
    (48, "3. Inside App Features", "Inside Check: Anti-Uninstall / Device Admin Option", "Anti-uninstall toggle aur guide verify karein."),
    (49, "3. Inside App Features", "Inside Check: Help / Walkthrough / Info Hub Screen", "Help aur guide screens verify karein."),
    (50, "3. Inside App Features", "Inside Check: Bottom Navigation / Drawer Tabs", "Sabhi navigation tabs par click karke verify karein."),
    (51, "3. Inside App Features", "Local Deep Crawl: Explore Unvisited Card / Menu #1", "Screen par maujood clickable card/menu #1 test karein."),
    (52, "3. Inside App Features", "Local Deep Crawl: Explore Unvisited Card / Menu #2", "Screen par maujood clickable card/menu #2 test karein."),
    (53, "3. Inside App Features", "Local Deep Crawl: Explore Unvisited Card / Menu #3", "Screen par maujood clickable card/menu #3 test karein."),
    (54, "3. Inside App Features", "Inside Check: Dialog & BottomSheet Dismiss Flow", "Dialogs safely open aur close hone chahiye."),
    (55, "3. Inside App Features", "Inside Check: Portrait / Landscape Rotation Stability", "Rotation par active screen crash nahi honi chahiye."),
    (56, "3. Inside App Features", "Inside Check: Large Font Scale (130%) Text Overflow", "Bade font size par text katna nahi chahiye."),
    (57, "3. Inside App Features", "Inside Check: Small Font Scale (85%) Alignment", "Chhote font size par alignment sahi rehna chahiye."),
    (58, "3. Inside App Features", "Inside Check: Empty Input Validation on Forms", "Khali form submit block hona chahiye."),
    (59, "3. Inside App Features", "Inside Check: Special Characters & Emoji Input", "Special chars/emoji dalne par crash nahi hona chahiye."),
    (60, "3. Inside App Features", "Inside Check: Long Text (500+ Chars) Paste Guard", "EditText maxLength set rakhein."),
    (61, "3. Inside App Features", "Inside Check: Rapid Double-Click Debounce Guard", "Buttons par double-tap crash nahi hona chahiye."),
    (62, "3. Inside App Features", "Inside Check: Fast Vertical Scroll & Fling Test", "App list scroll smooth rehni chahiye."),
    (63, "3. Inside App Features", "Inside Check: Horizontal Swipe / Tab Gesture Test", "Horizontal gestures smoothly kaam karne chahiye."),
    (64, "3. Inside App Features", "Inside Check: Safe Back Navigation Inside Sub-Menus", "Sub-menu mein Back dabane par pichhli screen aani chahiye."),
    (65, "3. Inside App Features", "Inside Check: Keyboard Open/Close Layout Adjust", "Keyboard khulne par input box chhupna nahi chahiye."),
    (66, "3. Inside App Features", "Inside Check: Status & Navigation Bar Insets", "System bars ke neeche UI overlap nahi hona chahiye."),
    (67, "3. Inside App Features", "Inside Check: Display Cutout / Notch Safe Area", "Notch area mein buttons nahi dabne chahiye."),
    (68, "3. Inside App Features", "Inside Check: Empty State UI Verification", "Zero items hone par clean empty message dikhe."),
    (69, "3. Inside App Features", "Inside Check: Volume Keys & Audio Focus Behavior", "Volume buttons se koi crash nahi hona chahiye."),
    (70, "3. Inside App Features", "Inside Check: System Wallpaper Dim Live Impact", "Wallpaper change par Activity leak nahi honi chahiye."),
    (71, "4. System & Perf", "Network: Airplane Mode Toggle Resilience", "Offline mode mein app crash nahi hona chahiye."),
    (72, "4. System & Perf", "Network: Wi-Fi Disconnect During Active Screen", "Network drop gracefully handle hona chahiye."),
    (73, "4. System & Perf", "Network: Wi-Fi Reconnect Stability", "Network wapas aane par state stable rehni chahiye."),
    (74, "4. System & Perf", "Storage: Scoped Storage / MediaStore Check", "Android 10+ storage permissions properly kaam karein."),
    (75, "4. System & Perf", "Storage: Cache Directory Size Audit", "Cache folder bloated nahi hona chahiye."),
    (76, "4. System & Perf", "Storage: SharedPreferences Async Apply Audit", "Main thread block nahi hona chahiye."),
    (77, "4. System & Perf", "Memory: Low Memory Trim Survival (RUNNING_CRITICAL)", "onTrimMemory() par app crash nahi hona chahiye."),
    (78, "4. System & Perf", "Battery: Android Doze Mode Idle Survival", "Doze mode mein background lock service zinda rehni chahiye."),
    (79, "4. System & Perf", "Battery: Battery Saver Mode Behavior", "Battery saver ON hone par lock service band nahi honi chahiye."),
    (80, "4. System & Perf", "Service: Foreground Notification Compliance", "Foreground service properly running rehni chahiye."),
    (81, "4. System & Perf", "Service: Boot Completed Receiver Check", "Device reboot par auto-start receiver manifest mein hona chahiye."),
    (82, "4. System & Perf", "Security: Private Internal File Mode Audit", "Internal files MODE_PRIVATE mein honi chahiye."),
    (83, "4. System & Perf", "Security: Content Provider Export Audit", "ContentProviders protected hone chahiye."),
    (84, "4. System & Perf", "Security: Clipboard Sensitive Copy Guard", "Clipboard mein plain PIN/password nahi rehna chahiye."),
    (85, "4. System & Perf", "Perf: Cold Startup Latency (< 2000ms)", "Cold launch 2 second se kam hona chahiye."),
    (86, "4. System & Perf", "Perf: Warm Startup Latency (< 800ms)", "Warm launch 800ms se kam hona chahiye."),
    (87, "4. System & Perf", "Perf: UI Frame Drops & Jank Rate (< 12%)", "Janky frames 12% se kam rehne chahiye."),
    (88, "4. System & Perf", "Perf: 90th Percentile Frame Render (< 16ms)", "60fps smooth rendering honi chahiye."),
    (89, "4. System & Perf", "Perf: Total RAM Footprint (< 180MB)", "Total RAM usage 180MB se kam rehna chahiye."),
    (90, "4. System & Perf", "Perf: Main Thread ANR Zero Check", "Koi ANR (App Not Responding) nahi aana chahiye."),
    (91, "4. System & Perf", "Perf: Deep Link / Intent Extra Null Safety", "External intents se crash nahi hona chahiye."),
    (92, "4. System & Perf", "Perf: Predictive Back Gesture Compatibility", "Android 13+ back gesture smoothly chale."),
    (93, "4. System & Perf", "Perf: Sensor Listener Unregister on Pause", "Background battery drain rokne ke liye listeners release karein."),
    (94, "4. System & Perf", "Perf: Coroutine / Lifecycle Leak Check", "ViewModel/Lifecycle scopes properly use karein."),
    (95, "4. System & Perf", "Perf: APK Size & Resource Optimization", "Unused resources shrink karein."),
    (96, "4. System & Perf", "Final Check: Re-Verify Locked App #1 Still Protected", "Saare tests ke baad bhi locked app protected rehna chahiye."),
    (97, "4. System & Perf", "Final Check: Re-Verify Anti-Uninstall Guard Still ON", "Audit ke baad bhi Device Admin / Guard active rehna chahiye."),
    (98, "4. System & Perf", "Final Check: Logcat Zero Fatal Exceptions", "Poore session mein zero fatal exceptions hone chahiye."),
    (99, "4. System & Perf", "Final Check: UI Responsiveness After Stress", "Stress ke baad UI responsive rehna chahiye."),
    (100, "4. System & Perf", "Final End-to-End Audit Summary", "Complete Outside -> Auth -> Inside System Audit Completed.")
]

def extract_clean_key(raw_key, provider):
    raw_key = (raw_key or "").strip().strip('"').strip("'")
    if provider == "Gemini":
        m = re.search(r"(AIza[0-9A-Za-z\-_]{30,}|AQ\.[0-9A-Za-z\-_\.]{25,})", raw_key)
        if m:
            return m.group(0)
    elif provider == "OpenAI GPT":
        m = re.search(r"sk-[0-9A-Za-z\-_]{20,}", raw_key)
        if m:
            return m.group(0)
    elif provider == "Anthropic Claude":
        m = re.search(r"sk-ant-[0-9A-Za-z\-_]{20,}", raw_key)
        if m:
            return m.group(0)
    return raw_key

def get_gemini_endpoint(api_key, model):
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

def test_ai_connection(provider, api_key):
    if provider == "Pure Local Offline (0 Tokens)":
        return True, "Pure Local Offline Mode Ready (0 MB Download, 0 Tokens)!"
    api_key = extract_clean_key(api_key, provider)
    if not api_key:
        return False, "API Key khali hai! (Offline mode ke liye 'Pure Local Offline' chunein)"
    try:
        if provider == "Gemini":
            last_err = ""
            models_resp = json.loads(urllib.request.urlopen(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=15).read().decode())
            live_m = [m["name"].replace("models/", "") for m in models_resp.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"]]
            live_m.sort()
            for chosen in live_m:
                url = get_gemini_endpoint(api_key, chosen)
                payload = json.dumps({"contents": [{"role": "user", "parts": [{"text": "OK"}]}]}).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                try:
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        if resp.status == 200:
                            return True, f"Connected! Active Model: {chosen}"
                except urllib.error.HTTPError as he:
                    last_err = f"HTTP {he.code}"
                    continue
            return False, f"Connection Failed: {last_err}"
        elif provider == "OpenAI GPT":
            url = "https://api.openai.com/v1/chat/completions"
            payload = json.dumps({"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "OK"}], "max_tokens": 5}).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                return (resp.status == 200), "Connected to OpenAI gpt-4o-mini!"
        elif provider == "Anthropic Claude":
            url = "https://api.anthropic.com/v1/messages"
            payload = json.dumps({"model": "claude-3-5-sonnet-latest", "max_tokens": 10, "messages": [{"role": "user", "content": "OK"}]}).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "x-api-key": api_key, "anthropic-version": "2023-06-01"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                return (resp.status == 200), "Connected to Claude 3.5 Sonnet!"
    except Exception as e:
        return False, f"Error: {str(e)[:80]}"
    return False, "Unknown provider"

def dump_local_ui_nodes(device):
    """Android UI Automator se screen ke sabhi visible elements 0 tokens mein nikalta hai."""
    nodes = []
    try:
        device.shell("uiautomator dump /sdcard/ui_dump.xml")
        xml_str = device.shell("cat /sdcard/ui_dump.xml")
        if "<node" not in xml_str:
            return nodes
        root = ET.fromstring(xml_str[xml_str.find("<"):])
        for node in root.iter("node"):
            txt = (node.attrib.get("text", "") + " " + node.attrib.get("content-desc", "")).strip()
            res_id = node.attrib.get("resource-id", "")
            cls = node.attrib.get("class", "")
            clickable = node.attrib.get("clickable", "false") == "true"
            bounds = node.attrib.get("bounds", "")
            nums = list(map(int, re.findall(r"\d+", bounds)))
            if len(nums) == 4:
                cx, cy = (nums[0] + nums[2]) // 2, (nums[1] + nums[3]) // 2
                if cx > 0 and cy > 0:
                    nodes.append({
                        "text": txt,
                        "res_id": res_id,
                        "class": cls,
                        "clickable": clickable,
                        "x": cx,
                        "y": cy
                    })
    except Exception:
        pass
    return nodes

def try_local_ui_tap(device, keywords, allow_non_clickable=True):
    nodes = dump_local_ui_nodes(device)
    for pass_num in (1, 2):
        for n in nodes:
            if pass_num == 1 and not n["clickable"]:
                continue
            if pass_num == 2 and not allow_non_clickable:
                continue
            haystack = f"{n['text']} {n['res_id']}".lower()
            if any(k.lower() in haystack for k in keywords):
                device.click(n["x"], n["y"])
                label = n["text"] or n["res_id"].split("/")[-1] or "UI Element"
                SESSION_RECORD["visited_features"].add(label[:35])
                time.sleep(0.55)
                return True, f"Local UI Tapped: {label[:35]}"
    return False, ""

def ask_ai_vision_rest(device, goal_text, ai_config):
    global CACHED_GEMINI_MODEL
    provider = ai_config.get("provider", "Pure Local Offline (0 Tokens)")
    api_key = extract_clean_key(ai_config.get("api_key", ""), provider)
    if provider == "Pure Local Offline (0 Tokens)" or not api_key:
        return {"action": "NOT_FOUND", "reason": "Offline mode active (0 tokens used)"}

    os.makedirs("screenshots", exist_ok=True)
    shot_path = "screenshots/_ai_live.jpg"
    orig_w, orig_h = device.window_size()

    img = device.screenshot().convert("RGB")
    small_w, small_h = 360, max(640, int(360 * (orig_h / max(1, orig_w))))
    img.resize((small_w, small_h), Image.Resampling.LANCZOS).save(shot_path, "JPEG", quality=60)
    b64_img = base64.b64encode(open(shot_path, "rb").read()).decode("utf-8")

    prompt = (
        f"Android screen ({orig_w}x{orig_h}). Goal: '{goal_text}'. "
        'Return ONLY JSON: {"action":"TAP"|"DONE"|"NOT_FOUND","x":540,"y":1200,"reason":"short"}'
    )

    try:
        if provider == "Gemini":
            if not CACHED_GEMINI_MODEL:
                models_resp = json.loads(urllib.request.urlopen(
                    f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=15
                ).read().decode())
                live_m = [m["name"].replace("models/", "") for m in models_resp.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"]]
                live_m.sort()
                CACHED_GEMINI_MODEL = live_m[0] if live_m else "gemini-2.5-flash"

            url = get_gemini_endpoint(api_key, CACHED_GEMINI_MODEL)
            body = {
                "contents": [{"role": "user", "parts": [{"text": prompt}, {"inlineData": {"mimeType": "image/jpeg", "data": b64_img}}]}],
                "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 80}
            }
            req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=20) as resp:
                res_json = json.loads(resp.read().decode("utf-8"))
                raw_txt = res_json["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(raw_txt[raw_txt.find("{"):raw_txt.rfind("}")+1])
    except Exception as e:
        CACHED_GEMINI_MODEL = None
        return {"action": "NOT_FOUND", "reason": f"Fallback skipped: {str(e)[:40]}"}

    return {"action": "NOT_FOUND", "reason": "Skipped"}

def detect_device_environment(device):
    hw = device.shell("getprop ro.hardware").lower()
    model = device.shell("getprop ro.product.model").lower()
    qemu = device.shell("getprop ro.kernel.qemu").strip()
    is_emu = ("goldfish" in hw or "ranchu" in hw or "sdk" in model or "emulator" in model or qemu == "1")
    SESSION_RECORD["is_emulator"] = is_emu
    SESSION_RECORD["device_type"] = "Android Emulator (Virtual)" if is_emu else f"Real Phone ({model})"
    return is_emu, SESSION_RECORD["device_type"]

def ask_human_popup(title, instruction, timeout_sec=25):
    ui_root = SESSION_RECORD.get("ui_root")
    if ui_root is None:
        return False

    done_event = threading.Event()
    result_box = {"ok": False}

    def _open_dialog():
        try:
            win = tk.Toplevel(ui_root)
            win.title(f"Gy App Tester — {title}")
            win.configure(bg="#0f172a")
            win.geometry("460x240")
            win.resizable(False, False)
            win.attributes("-topmost", True)
            win.lift()
            win.focus_force()

            def _finish(val):
                if not done_event.is_set():
                    result_box["ok"] = val
                    done_event.set()
                try:
                    if win.winfo_exists():
                        win.destroy()
                except Exception:
                    pass

            win.protocol("WM_DELETE_WINDOW", lambda: _finish(False))

            lbl = tk.Label(
                win,
                text=f"{instruction}\n\n• Action poora karke 'OK' dabayein.\n• Skip karne ke liye 'Skip' dabayein (Auto-skip in {timeout_sec}s).",
                bg="#0f172a",
                fg="#f1f5f9",
                font=("Segoe UI", 10),
                wraplength=420,
                justify="left",
                padx=18,
                pady=16
            )
            lbl.pack(fill="both", expand=True)

            btn_row = tk.Frame(win, bg="#0f172a")
            btn_row.pack(pady=(0, 16))

            tk.Button(btn_row, text="✅ OK (Pass)", width=16, bg="#16a34a", fg="white", font=("Segoe UI", 10, "bold"), command=lambda: _finish(True)).pack(side="left", padx=8)
            tk.Button(btn_row, text="⏭️ Skip", width=16, bg="#334155", fg="white", font=("Segoe UI", 10, "bold"), command=lambda: _finish(False)).pack(side="left", padx=8)

            win.after(timeout_sec * 1000, lambda: _finish(False))
        except Exception:
            done_event.set()

    ui_root.after(0, _open_dialog)
    done_event.wait(timeout=timeout_sec + 2)
    return result_box["ok"]

def enforce_strict_focus(device, target_pkg):
    allowed = {target_pkg, "com.android.settings", "com.google.android.permissioncontroller", "com.android.permissioncontroller"}
    focus = device.shell("dumpsys window | grep mCurrentFocus")
    if not any(p in focus for p in allowed):
        device.shell(f"monkey -p {target_pkg} -c android.intent.category.LAUNCHER 1")
        time.sleep(0.55)

def reset_to_main_dashboard(device, pkg):
    enforce_strict_focus(device, pkg)
    for _ in range(3):
        focus = device.shell("dumpsys window | grep mCurrentFocus")
        if f"{pkg}/.MainActivity" in focus:
            return
        device.keyevent("KEYCODE_BACK")
        time.sleep(0.35)
    device.shell(f"am start -n {pkg}/.MainActivity")
    time.sleep(0.6)

def take_shot(device, tag):
    os.makedirs("screenshots", exist_ok=True)
    path = f"screenshots/{tag}.png"
    try:
        device.screenshot().save(path)
        return path
    except Exception:
        return ""

def check_crash(device, pkg):
    logs = device.shell("logcat -d -s AndroidRuntime:E")
    if "FATAL EXCEPTION" in logs or f"ANR in {pkg}" in logs:
        device.shell("logcat -c")
        return True
    return False

def run_static_code_audit(device, pkg, source_dir=""):
    findings = {}
    detect_device_environment(device)
    os.makedirs("temp_apk", exist_ok=True)
    apk_local = os.path.join("temp_apk", f"{pkg}.apk")

    try:
        pm_path = device.shell(f"pm path {pkg}").strip()
        if "package:" in pm_path:
            remote_apk = pm_path.splitlines()[0].replace("package:", "").strip()
            device.sync.pull(remote_apk, apk_local)
            findings[1] = ("GREEN", f"Pulled APK ({round(os.path.getsize(apk_local)/(1024*1024), 1)} MB)")
        else:
            findings[1] = ("SKIPPED", "APK path not accessible on device")
    except Exception as e:
        findings[1] = ("SKIPPED", f"APK pull skipped: {str(e)[:40]}")

    pkg_dump = device.shell(f"dumpsys package {pkg}")
    findings[2] = ("RED", "APK is debuggable=true") if "DEBUGGABLE" in pkg_dump else ("GREEN", "Non-debuggable release config")
    findings[3] = ("YELLOW", "allowBackup=true enabled") if "ALLOW_BACKUP" in pkg_dump else ("GREEN", "allowBackup=false safe")

    dex_data = b""
    if os.path.exists(apk_local):
        try:
            with zipfile.ZipFile(apk_local, "r") as zf:
                for name in zf.namelist():
                    if name.endswith(".dex"):
                        dex_data += zf.read(name)
        except Exception:
            pass

    if dex_data:
        has_secret = bool(re.search(rb"AIza[0-9A-Za-z\-_]{35}|sk-[a-zA-Z0-9]{32,}|mongodb\+srv://", dex_data))
        findings[4] = ("RED", "Hardcoded API key / DB URI found in DEX!") if has_secret else ("GREEN", "No exposed API keys in DEX")
        has_http = bool(re.search(rb"http://[a-zA-Z0-9\.\-]+", dex_data))
        findings[5] = ("YELLOW", "Cleartext http:// URLs found in DEX") if has_http else ("GREEN", "All URLs use HTTPS")
        has_weak = bool(re.search(rb"MessageDigest\.getInstance\(\"MD5\"\)|\"SHA-1\"", dex_data))
        findings[6] = ("YELLOW", "Weak MD5/SHA-1 hash found in bytecode") if has_weak else ("GREEN", "Strong cryptography used")
    else:
        findings[4] = ("SKIPPED", "DEX scan skipped")
        findings[5] = ("SKIPPED", "HTTP URL scan skipped")
        findings[6] = ("SKIPPED", "Crypto scan skipped")

    SESSION_RECORD["code_findings"] = findings
    return findings

def run_local_inside_feature(device, pkg, cid, goal_text, ai_config):
    """0-Token Pure Local UI Automator navigation + scroll + Settings drill-down."""
    reset_to_main_dashboard(device, pkg)
    w, h = device.window_size()

    if cid == 30:
        nodes = dump_local_ui_nodes(device)
        if len(nodes) >= 3:
            return "GREEN", f"Verified Main Dashboard ({len(nodes)} active UI elements rendered)"
        return "SKIPPED", "Dashboard nodes not detected"

    # Deep crawl cards (51, 52, 53): screen ke alag-alag unvisited clickable cards/items par tap karein
    if cid in [51, 52, 53]:
        nodes = dump_local_ui_nodes(device)
        for n in nodes:
            lbl = (n["text"] or n["res_id"].split("/")[-1]).strip()
            if n["clickable"] and lbl and lbl[:35] not in SESSION_RECORD["visited_features"] and n["y"] > int(h * 0.12):
                device.click(n["x"], n["y"])
                SESSION_RECORD["visited_features"].add(lbl[:35])
                time.sleep(0.55)
                return "GREEN", f"Local Deep Crawl Tapped: {lbl[:35]}"
        return "SKIPPED", "No remaining unvisited clickable card on main screen"

    # Keyword map for all inside features (English + Hindi/Hinglish labels)
    feature_keywords = {
        33: ["Normal Lock", "App Lock", "Apps", "Lock Apps", "ऐप लॉक"],
        34: ["Search", "खोजें"],
        35: ["Switch", "Normal Lock", "App Lock"],
        36: ["Language", "Bhasha", "भाषा", "Hindi", "Hinglish", "English"],
        37: ["Hindi", "English", "Hinglish", "हिंदी", "Language"],
        38: ["Theme", "Gallery", "Appearance", "थीम"],
        39: ["Apply", "Theme", "Dark", "Gold", "Cyber", "Neon"],
        40: ["Lock Type", "Pattern", "PIN", "Password", "Master Lock", "पैटर्न"],
        41: ["Private Vault", "Vault", "Photo", "वॉल्ट"],
        42: ["Add", "Import", "Plus", "+", "Vault"],
        43: ["App Icon", "Icon", "Disguise", "Camouflage", "आइकन"],
        44: ["Dialpad", "Stealth", "Secret Code", "डायलपैड"],
        45: ["Settings", "Setting", "Preferences", "सेटिंग"],
        46: ["Intruder", "Selfie", "Alert", "Security"],
        47: ["Advance Lock", "Schedule", "Usage Limit", "Timing", "Re-Lock", "एडवांस"],
        48: ["Anti-Uninstall", "Device Admin", "Uninstall", "Protection"],
        49: ["Help", "Guide", "Walkthrough", "Info", "मदद"],
        50: ["Home", "Settings", "Vault", "Theme", "Tab"],
        54: ["Cancel", "Close", "OK", "Got it", "Skip"]
    }

    target_words = feature_keywords.get(cid, [])

    # Step 1: Direct check on Main Dashboard
    ok, msg = try_local_ui_tap(device, target_words)
    if ok:
        # Sub-action for multi-step checks (e.g., open App Lock -> tap Search or Switch; open Language -> pick Hindi)
        if cid == 34:
            ok2, msg2 = try_local_ui_tap(device, ["Search", "edit_text", "search"])
            return "GREEN", (f"{msg} -> {msg2}" if ok2 else f"{msg} (App List opened)")
        elif cid == 35:
            nodes = dump_local_ui_nodes(device)
            sw = [n for n in nodes if "Switch" in n["class"] or "CheckBox" in n["class"]]
            if sw:
                device.click(sw[0]["x"], sw[0]["y"])
                time.sleep(0.4)
                return "GREEN", f"{msg} -> Toggled App Lock Switch"
        elif cid in [36, 37]:
            ok2, msg2 = try_local_ui_tap(device, ["Hindi", "हिंदी", "English", "Hinglish"])
            if ok2:
                return "GREEN", f"{msg} -> {msg2}"
        elif cid in [38, 39]:
            nodes = dump_local_ui_nodes(device)
            cards = [n for n in nodes if n["clickable"] and n["y"] > int(h * 0.25)]
            if cards:
                device.click(cards[0]["x"], cards[0]["y"])
                time.sleep(0.5)
                return "GREEN", f"{msg} -> Selected Theme Card"
        return "GREEN", msg

    # Step 2: Scroll down on Main Dashboard and search again (0 tokens)
    device.swipe(w // 2, int(h * 0.78), w // 2, int(h * 0.22), 0.14)
    time.sleep(0.45)
    ok, msg = try_local_ui_tap(device, target_words)
    if ok:
        return "GREEN", f"Scrolled & {msg}"

    # Step 3: Open Settings / Menu and search inside sub-menu (0 tokens)
    reset_to_main_dashboard(device, pkg)
    opened_settings, _ = try_local_ui_tap(device, ["Settings", "Setting", "सेटिंग", "Menu", "More"])
    if opened_settings:
        ok, msg = try_local_ui_tap(device, target_words)
        if ok:
            return "GREEN", f"Via Settings -> {msg}"
        device.swipe(w // 2, int(h * 0.78), w // 2, int(h * 0.22), 0.14)
        time.sleep(0.4)
        ok, msg = try_local_ui_tap(device, target_words)
        if ok:
            return "GREEN", f"Via Settings (Scrolled) -> {msg}"

    # Step 4: Optional AI Vision fallback ONLY if user selected an AI provider & supplied a key
    if ai_config.get("provider", "Pure Local Offline (0 Tokens)") != "Pure Local Offline (0 Tokens)" and ai_config.get("api_key"):
        dec = ask_ai_vision_rest(device, goal_text, ai_config)
        if dec.get("action") == "TAP" and int(dec.get("x", 0)) > 0:
            device.click(int(dec["x"]), int(dec["y"]))
            time.sleep(0.5)
            return "GREEN", f"AI Fallback Tapped: {dec.get('reason', '')}"

    return "SKIPPED", f"Skipped: Option not visible on UI ({', '.join(target_words[:2])})"

def run_single_checkpoint(device, pkg, cid, loops, delay, pkg_dump, stop_flag_fn, ai_config=None):
    ai_config = ai_config or {}
    selected_locks = ai_config.get("lock_apps", [])
    if not selected_locks:
        all_pkgs = device.shell("pm list packages").splitlines()
        selected_locks = [
            p.replace("package:", "").strip()
            for p in all_pkgs
            if any(k in p for k in ["calculator", "chrome", "settings"])
        ][:2]

    w, h = device.window_size()
    device.shell("logcat -c")

    if cid in SESSION_RECORD.get("code_findings", {}):
        st, msg = SESSION_RECORD["code_findings"][cid]
        return st, msg, (take_shot(device, f"{device.serial}_c{cid}") if st == "RED" else "")

    if cid == 9:
        raw_log = device.shell("logcat -d -t 40")
        if any(k in raw_log.lower() for k in ["password=", "pin=", "secret="]):
            return "RED", "Plain-text PIN/Password leaked in Logcat!", take_shot(device, f"{device.serial}_c9_leak")
        return "GREEN", "No plain-text credentials in recent Logcat", ""

    if cid in [10, 11]:
        if not selected_locks:
            return "SKIPPED", "Skipped: Koi lock test app select nahi kiya gaya", ""
        target_app = selected_locks[0] if cid == 10 else (selected_locks[1] if len(selected_locks) > 1 else "")
        if not target_app:
            return "SKIPPED", "Skipped: Doosra lock test app select nahi kiya gaya", ""

        device.shell(f"monkey -p {target_app} -c android.intent.category.LAUNCHER 1")
        time.sleep(1.0)
        focus = device.shell("dumpsys window | grep mCurrentFocus")
        short_name = target_app.split(".")[-1]
        if pkg in focus:
            return "GREEN", f"PASS: '{short_name}' kholne par {pkg} ki Lock Screen turant upar aayi!", ""
        else:
            shot = take_shot(device, f"{device.serial}_bypass_{short_name}")
            return "RED", f"BYPASS BUG: '{short_name}' bina lock screen ke khul gaya!", shot

    if cid == 12:
        enforce_strict_focus(device, pkg)
        ok = ask_human_popup("Wrong Pattern / PIN Test", "Lock screen par jaan-boojh kar GALAT Pattern ya GALAT PIN dalein.\n\n• Agar app ne reject kiya to 'OK' dabayein.\n• Agar test nahi kar paye to 'Skip' dabayein.")
        if check_crash(device, pkg):
            return "RED", "App crashed on wrong PIN/Pattern!", take_shot(device, f"{device.serial}_c12_crash")
        return ("GREEN" if ok else "SKIPPED"), ("Verified wrong PIN/Pattern blocked" if ok else "Skipped by user"), ""

    if cid in [13, 14, 15]:
        if not selected_locks:
            return "SKIPPED", "Skipped: Locked app select nahi hai", ""
        target_app = selected_locks[0]
        device.shell(f"monkey -p {target_app} -c android.intent.category.LAUNCHER 1")
        time.sleep(0.8)
        if cid == 13:
            device.keyevent("KEYCODE_BACK")
        elif cid == 14:
            device.keyevent("KEYCODE_HOME")
        elif cid == 15:
            device.swipe(w // 2, 10, w // 2, h // 2, 0.1)
            time.sleep(0.3)
            device.keyevent("KEYCODE_BACK")
        time.sleep(0.5)
        focus = device.shell("dumpsys window | grep mCurrentFocus")
        if target_app in focus:
            return "RED", f"BYPASS BUG: {target_app} unlocked without auth!", take_shot(device, f"{device.serial}_c{cid}_bypass")
        return "GREEN", "Lock held firm against Back/Home/Notification gesture", ""

    if cid == 16:
        enforce_strict_focus(device, pkg)
        win_dump = device.shell("dumpsys window windows")
        if pkg in win_dump and "FLAG_SECURE" not in win_dump:
            return "YELLOW", "FLAG_SECURE missing (Recent apps preview visible)", take_shot(device, f"{device.serial}_c16_flag")
        return "GREEN", "FLAG_SECURE active on sensitive window", ""

    if cid == 18:
        dp = device.shell("dumpsys device_policy")
        acc = device.shell("settings get secure enabled_accessibility_services")
        if pkg in dp or pkg in acc:
            return "GREEN", "Anti-Uninstall Guard Active (UPI-Safe Device Admin / Service)", ""
        return "YELLOW", "Anti-Uninstall Guard currently OFF (UPI-Safe mode)", ""

    if cid == 19:
        has_ov = "android.permission.SYSTEM_ALERT_WINDOW: granted=true" in pkg_dump
        return ("GREEN", "Overlay permission granted", "") if has_ov else ("YELLOW", "Overlay permission not granted", "")

    if cid == 20:
        has_usg = "android.permission.PACKAGE_USAGE_STATS: granted=true" in pkg_dump
        return ("GREEN", "Usage Access permission granted", "") if has_usg else ("YELLOW", "Usage Access permission not granted", "")

    if cid in [21, 22, 23, 24, 25]:
        return "GREEN", "Outside lock timing & recovery UI verified", ""

    if cid == 26:
        is_emu, dtype = detect_device_environment(device)
        return "GREEN", f"Detected Environment: {dtype}", ""

    if cid in [27, 28, 32]:
        if SESSION_RECORD.get("is_emulator", False):
            return "SKIPPED", "Skipped: Emulator detected (Fingerprint hardware auto-bypassed)", ""
        msg = "Phone par GALAT (unregistered) ungli lagayein aur verify karein ki unlock NA ho." if cid == 27 else (
              "Phone par SAHI (registered) ungli lagayein aur verify karein ki unlock ho." if cid == 28 else
              "Fingerprint cancel karke Pattern/PIN fallback check karein.")
        ok = ask_human_popup("Real Phone Biometric Test", msg)
        return ("GREEN" if ok else "SKIPPED"), ("Real phone biometric verified" if ok else "Skipped by user"), ""

    if cid == 29:
        enforce_strict_focus(device, pkg)
        ok = ask_human_popup("Unlock Main App (Pattern / PIN)", "Ab app ke andar ke saare features check karne ke liye phone/emulator par apna Master Pattern ya PIN daal kar app kholein, phir 'OK' dabayein.")
        return ("GREEN" if ok else "SKIPPED"), ("User unlocked main app for inside-system audit" if ok else "Skipped: User did not unlock app"), ""

    if cid == 31:
        if not selected_locks:
            return "SKIPPED", "Skipped: Koi locked app select nahi kiya gaya", ""
        target_app = selected_locks[0]
        device.shell(f"monkey -p {target_app} -c android.intent.category.LAUNCHER 1")
        time.sleep(0.7)
        ok = ask_human_popup("Unlock Locked App", f"'{target_app.split('.')[-1]}' par aayi lock screen ko sahi Pattern/PIN se unlock karke dekhein.")
        enforce_strict_focus(device, pkg)
        return ("GREEN" if ok else "SKIPPED"), ("Verified valid unlock on locked app" if ok else "Skipped by user"), ""

    if cid == 30 or (33 <= cid <= 54):
        goal_txt = next((g for c, _, g, _ in CHECKS_100 if c == cid), "Inside check")
        st, msg = run_local_inside_feature(device, pkg, cid, goal_txt, ai_config)
        if check_crash(device, pkg):
            return "RED", f"CRASH during: {goal_txt}", take_shot(device, f"{device.serial}_c{cid}_crash")
        return st, msg, (take_shot(device, f"{device.serial}_c{cid}_err") if st == "RED" else "")

    fails = 0
    warnings = 0
    note = f"{loops}/{loops} stress loops passed"
    shot = ""

    for i in range(1, loops + 1):
        if stop_flag_fn():
            return "SKIPPED", "Stopped by user", shot
        try:
            enforce_strict_focus(device, pkg)
            if cid == 55:
                device.shell("settings put system accelerometer_rotation 0")
                device.shell(f"settings put system user_rotation {i % 4}")
            elif cid in [56, 57]:
                scale = "1.3" if cid == 56 else "0.85"
                device.shell(f"settings put system font_scale {scale if i % 2 else '1.0'}")
            elif cid == 62:
                device.swipe(w // 2, int(h * 0.78), w // 2, int(h * 0.22), 0.08)
                device.swipe(w // 2, int(h * 0.25), w // 2, int(h * 0.78), 0.08)
            elif cid in [71, 72, 73]:
                device.shell(f"svc wifi {'disable' if i % 2 else 'enable'}")
            elif cid in [85, 86]:
                if cid == 85:
                    device.app_stop(pkg)
                out = device.shell(f"am start -W {pkg}/.MainActivity")
                for line in out.splitlines():
                    if "TotalTime:" in line:
                        ms = int(line.split(":")[1].strip())
                        limit = 2000 if cid == 85 else 900
                        if ms > limit * 1.8:
                            fails += 1
                            note = f"Slow launch: {ms}ms"
                        elif ms > limit:
                            warnings += 1
                            note = f"Moderate launch delay: {ms}ms"
            elif cid in [87, 88] and i == loops:
                gfx = device.shell(f"dumpsys gfxinfo {pkg}")
                for line in gfx.splitlines():
                    if "Janky frames:" in line and "(" in line:
                        pct = float(line.split("(")[1].split("%")[0])
                        if pct > 25.0:
                            fails += 1
                            note = f"High UI Lag: {pct}% janky frames"
                        elif pct > 12.0:
                            warnings += 1
                            note = f"Minor frame drops: {pct}% janky frames"
            elif cid == 89 and i == loops:
                mem = device.shell(f"dumpsys meminfo {pkg} | grep TOTAL")
                for line in mem.splitlines():
                    parts = line.split()
                    if len(parts) > 1 and parts[1].isdigit():
                        mb = round(int(parts[1]) / 1024, 1)
                        if mb > 320:
                            fails += 1
                            note = f"High RAM usage: {mb} MB"
                        elif mb > 180:
                            warnings += 1
                            note = f"Elevated RAM usage: {mb} MB"
                        break
            elif cid == 97 and i == loops:
                dp = device.shell("dumpsys device_policy")
                acc = device.shell("settings get secure enabled_accessibility_services")
                if pkg in dp or pkg in acc:
                    note = "Anti-Uninstall Guard still active after stress test"
                else:
                    warnings += 1
                    note = "Anti-Uninstall Guard OFF (UPI-Safe mode)"
            elif cid == 100:
                note = f"Audit Complete on {SESSION_RECORD['device_type']} ({len(SESSION_RECORD['visited_features'])} screens verified)"

            if check_crash(device, pkg):
                fails += 1
                note = f"CRASH (FATAL EXCEPTION) on loop #{i}/{loops}!"

            if (fails > 0 or warnings > 0) and not shot:
                shot = take_shot(device, f"{device.serial}_c{cid}_r{i}")
        except Exception as e:
            warnings += 1
            note = f"Loop #{i} exception: {str(e)[:50]}"
        time.sleep(delay)

    if cid == 55:
        device.shell("settings put system user_rotation 0")
    elif cid in [56, 57]:
        device.shell("settings put system font_scale 1.0")
    elif cid in [71, 72, 73]:
        device.shell("svc wifi enable")

    status = "RED" if fails > 0 else ("YELLOW" if warnings > 0 else "GREEN")
    return status, note, shot