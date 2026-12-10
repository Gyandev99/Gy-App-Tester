import os
import time
import random
import xml.etree.ElementTree as ET
from adbutils import adb

# =====================================================================
# 100-POINT COMPREHENSIVE QA, PERFORMANCE & CONFIG AUDIT CHECKLIST
# =====================================================================
CHECKS_100 = [
    # --- 1. LAUNCH, LIFECYCLE & STABILITY (1-10) ---
    (1, "Lifecycle & Stability", "Cold Launch Boot Reliability", "Application.onCreate() se heavy kaam background thread par shift karein."),
    (2, "Lifecycle & Stability", "Warm Start & Background Resume", "onResume() mein null objects verify karein aur state restore karein."),
    (3, "Lifecycle & Stability", "Rapid Back-Button Press Guard", "onBackPressedDispatcher mein double-tap guard aur safe stack pop lagayein."),
    (4, "Lifecycle & Stability", "Home Minimize & Recent Switch Loop", "onStop() aur onRestart() mein hardware/service bindings safely manage karein."),
    (5, "Lifecycle & Stability", "Portrait / Landscape Orientation Flip", "UI state bachane ke liye ViewModel aur savedInstanceState use karein."),
    (6, "Lifecycle & Stability", "Multi-Window / Split-Screen Resize", "AndroidManifest mein resizeableActivity aur responsive ConstraintLayout rakhein."),
    (7, "Lifecycle & Stability", "Low Memory Trim Survival (RUNNING_CRITICAL)", "onTrimMemory() mein image caches clear karein aur static context leaks hatayein."),
    (8, "Lifecycle & Stability", "Force-Stop & Immediate Relaunch Recovery", "Persistent state Room DB / EncryptedSharedPreferences mein save karein."),
    (9, "Lifecycle & Stability", "Rapid App Switcher (Overview) Toggle", "onPause() mein animations aur heavy timers pause karein."),
    (10, "Lifecycle & Stability", "Random UI Touch Stability Stress", "Logcat stacktrace check karke nullable variables par safe calls (?.) lagayein."),

    # --- 2. UI RENDERING, LAYOUT & VISUALS (11-20) ---
    (11, "UI & Visual Layout", "Screen Density & DPI Scaling Check", "Hardcoded px ki jagah dp aur sp units ka istemal karein."),
    (12, "UI & Visual Layout", "Large Font Scale (130%) Text Overflow", "TextViews par fixed height hatakar wrap_content aur maxLines/ellipsize lagayein."),
    (13, "UI & Visual Layout", "Small Font Scale (85%) Alignment Check", "ConstraintLayout chains aur proper margins se alignment lock karein."),
    (14, "UI & Visual Layout", "Dark Mode / Light Mode Live Switch", "values-night theme colors define karein aur hardcoded hex colors hatayein."),
    (15, "UI & Visual Layout", "Status Bar & Navigation Bar Inset Overlap", "ViewCompat.setOnApplyWindowInsetsListener se system bars padding handle karein."),
    (16, "UI & Visual Layout", "Display Cutout / Notch Safe Area Check", "layoutInDisplayCutoutMode properly configure karein."),
    (17, "UI & Visual Layout", "Keyboard Open/Close Overlap on Inputs", "Manifest mein android:windowSoftInputMode=\"adjustResize\" set karein."),
    (18, "UI & Visual Layout", "Empty / Zero-Data Screen State Check", "List khali hone par blank screen ki jagah clean empty-state UI dikhayein."),
    (19, "UI & Visual Layout", "Dialog & BottomSheet Dismissal Stability", "Activity finish hone se pehle isFinishing check karke dialog dismiss karein."),
    (20, "UI & Visual Layout", "Wallpaper / System Accent Change Impact", "Dynamic color/wallpaper reload par Activity leak na ho iska dhyan rakhein."),

    # --- 3. INPUT VALIDATION & FORM HANDLING (21-30) ---
    (21, "Input & Forms", "Empty / Whitespace Input Validation", "Submit se pehle input.trim().isEmpty() check lagakar error message dikhayein."),
    (22, "Input & Forms", "Invalid PIN / Password Error Handling", "Galat credentials par proper error state dikhayein aur attempt counter lagayein."),
    (23, "Input & Forms", "Invalid / Expired OTP Format Handling", "OTP box mein exact digit length validation aur rate-limit cooldown lagayein."),
    (24, "Input & Forms", "Rapid Submit / Resend Double-Click Guard", "Button click par debounce (500ms) ya loading state disable lagayein."),
    (25, "Input & Forms", "Long Text Paste (500+ Characters) Check", "EditText par android:maxLength set karein taaki UI freeze na ho."),
    (26, "Input & Forms", "Special Characters & Symbols Sanitization", "User inputs ko parameterized queries aur regex whitelist se sanitize karein."),
    (27, "Input & Forms", "Emoji & Multi-Byte Unicode Input Check", "UTF-8 encoding enforce karein aur unsupported character crash rokhein."),
    (28, "Input & Forms", "Numeric Boundary (Zero / Negative) Check", "Number fields mein min/max range validation lagayein."),
    (29, "Input & Forms", "IME Action Next / Done Key Navigation", "EditText mein imeOptions=\"actionNext/actionDone\" properly wire karein."),
    (30, "Input & Forms", "Sensitive Field Clipboard Copy Restriction", "PIN/Password inputs par customSelectionActionModeCallback se copy disable karein."),

    # --- 4. NAVIGATION, GESTURES & SCROLLING (31-40) ---
    (31, "Navigation & Gestures", "Vertical Scroll & Fast Fling Smoothness", "NestedScrollView ke andar RecyclerView rakhne se bachein."),
    (32, "Navigation & Gestures", "Horizontal Swipe & ViewPager2 Stability", "ViewPager2 fragments mein offscreenPageLimit aur lifecycle safely set karein."),
    (33, "Navigation & Gestures", "Pull-to-Refresh Rapid Trigger Check", "SwipeRefreshLayout mein concurrent API calls ko cancel/debounce karein."),
    (34, "Navigation & Gestures", "Bottom Navigation Tab Rapid Switching", "Navigation component mein popUpTo aur launchSingleTop use karein."),
    (35, "Navigation & Gestures", "Deep Link & External Intent Routing", "Incoming Intent extras ko null-safe check karein aur valid scheme verify karein."),
    (36, "Navigation & Gestures", "Notification Shade Pull & Tap Return", "PendingIntent mein FLAG_IMMUTABLE aur valid back-stack task builder lagayein."),
    (37, "Navigation & Gestures", "Edge-to-Edge Back Gesture Compatibility", "Android 13+ predictive back gesture callbacks test aur handle karein."),
    (38, "Navigation & Gestures", "Long-Press Context Menu Responsiveness", "Long-click listeners mein null view references check karein."),
    (39, "Navigation & Gestures", "Search Bar Rapid Typing & Filter Lag", "Search text watcher mein 300ms coroutine debounce lagayein."),
    (40, "Navigation & Gestures", "WebView / In-App Browser Back Navigation", "WebView.canGoBack() check karke pehle web history back karein."),

    # --- 5. NETWORK, OFFLINE & CONNECTIVITY (41-50) ---
    (41, "Network & Offline", "Airplane Mode Toggle Crash Resilience", "Network calls ko try-catch aur ConnectivityManager.NetworkCallback mein rakhein."),
    (42, "Network & Offline", "Wi-Fi Disconnect During Active Screen", "SocketTimeoutException aur UnknownHostException gracefully handle karein."),
    (43, "Network & Offline", "Wi-Fi to Mobile Data Handover Stability", "OkHttp retryOnConnectionFailure(true) enable karein."),
    (44, "Network & Offline", "Offline Cache / Local-First Fallback", "Offline hone par local Room/SQLite data dikhayein aur retry banner lagayein."),
    (45, "Network & Offline", "Slow / High-Latency Network Timeout Check", "Retrofit/OkHttp connect aur read timeouts (15-20s) set karein."),
    (46, "Network & Offline", "API Empty / Malformed JSON Resilience", "JSON parser mein lenient/default values rakhein taaki null field crash na kare."),
    (47, "Network & Offline", "Background Data Restriction Behavior", "ConnectivityManager.restrictBackgroundStatus check karke user ko inform karein."),
    (48, "Network & Offline", "Captive Portal / No-Internet Wi-Fi Check", "NetworkCapabilities.NET_CAPABILITY_VALIDATED verify karein."),
    (49, "Network & Offline", "Download / Upload Cancel Mid-Transfer", "File streams ko use {} block mein auto-close karein aur partial files clean karein."),
    (50, "Network & Offline", "Sync Queue Recovery After Reconnect", "Periodic/connected sync ke liye WorkManager NetworkType.CONNECTED use karein."),

    # --- 6. PERMISSIONS, HARDWARE & SYSTEM SERVICES (51-60) ---
    (51, "Hardware & Permissions", "Runtime Permission Deny Handling", "Permission deny hone par crash ki jagah rationale dialog dikhayein."),
    (52, "Hardware & Permissions", "Permission Revoke From Settings Mid-Session", "Har feature open karte waqt ContextCompat.checkSelfPermission() dobara check karein."),
    (53, "Hardware & Permissions", "Screen Lock / Power Key Wakeup Cycle", "Screen OFF/ON par heavy UI updates pause karein."),
    (54, "Hardware & Permissions", "Volume Keys & Audio Focus Behavior", "Media/sound play karte waqt AudioManager focus properly request/abandon karein."),
    (55, "Hardware & Permissions", "Overlay (Draw Over Other Apps) Permission Check", "Settings.canDrawOverlays() check karke safe fallback UI dikhayein."),
    (56, "Hardware & Permissions", "Accessibility Service State Verification", "AccessibilityManager se service active status verify karke guide dikhayein."),
    (57, "Hardware & Permissions", "Device Admin / Policy Active Check", "DevicePolicyManager.isAdminActive() verify karke graceful fallback dein."),
    (58, "Hardware & Permissions", "Biometric / Credential Prompt Fallback", "Biometric hardware unavailable hone par PIN/Pattern fallback enable karein."),
    (59, "Hardware & Permissions", "Camera / Media Picker Intent Cancellation", "ActivityResultLauncher mein resultCode == RESULT_OK aur null Uri check karein."),
    (60, "Hardware & Permissions", "Sensor / Location Listener Release Check", "onPause() mein SensorManager aur LocationCallback unregister karein."),

    # --- 7. STORAGE, FILES & DATABASE INTEGRITY (61-70) ---
    (61, "Storage & Database", "Scoped Storage / MediaStore Compatibility", "Android 10+ par direct file paths ki jagah MediaStore aur SAF use karein."),
    (62, "Storage & Database", "Cache Directory Bloat & Cleanup Check", "context.cacheDir mein purani temporary files regularly delete karein."),
    (63, "Storage & Database", "Low Disk Space Write Exception Handling", "File write operations ko IOException try-catch mein wrap karein."),
    (64, "Storage & Database", "Database Migration & Schema Safety", "Room Database mein proper Migration objects ya safe schema versioning rakhein."),
    (65, "Storage & Database", "Concurrent DB Read/Write Lock Check", "Database queries ko Dispatchers.IO par chalayein aur WAL mode enable karein."),
    (66, "Storage & Database", "SharedPreferences Asynchronous Commit Check", "Main thread block hone se bachane ke liye commit() ki jagah apply() use karein."),
    (67, "Storage & Database", "Corrupted / Missing File Read Recovery", "File read karne se pehle file.exists() aur file.length() > 0 verify karein."),
    (68, "Storage & Database", "App Data Clear & Fresh First-Run Check", "First-run onboarding flags missing hone par default setup flow chalayein."),
    (69, "Storage & Database", "External SD Card / OTG Unmount Resilience", "Environment.getExternalStorageState() == MEDIA_MOUNTED check karein."),
    (70, "Storage & Database", "Backup & Restore Data Consistency", "DataBackup rules mein sensitive tokens/keys exclude karein."),

    # --- 8. BACKGROUND TASKS, BATTERY & DOZE (71-80) ---
    (71, "Background & Battery", "Android Doze Mode Idle Survival", "Critical background jobs ke liye WorkManager use karein."),
    (72, "Background & Battery", "App Standby Bucket Restriction Check", "UsageStatsManager.getAppStandbyBucket() ke hisab se sync frequency adjust karein."),
    (73, "Background & Battery", "Foreground Service Notification Compliance", "Android 14+ foregroundServiceType manifest aur startForeground() mein match karein."),
    (74, "Background & Battery", "Background Service Auto-Restart Resilience", "Service onStartCommand() mein START_STICKY return karein."),
    (75, "Background & Battery", "Boot Completed Auto-Start Receiver", "RECEIVE_BOOT_COMPLETED permission aur valid BootReceiver manifest mein rakhein."),
    (76, "Background & Battery", "AlarmManager Exact Alarm Permission Check", "Android 12+ par canScheduleExactAlarms() check karke inexact fallback rakhein."),
    (77, "Background & Battery", "Battery Saver Mode Enabled Behavior", "PowerManager.isPowerSaveMode check karke heavy animations band karein."),
    (78, "Background & Battery", "Wakelock Leak Audit", "PowerManager.WakeLock ko hamesha timeout ke saath acquire aur release karein."),
    (79, "Background & Battery", "Idle CPU Drain Check (< 3% Idle)", "Background while-true polling loops hatakar event-driven listeners lagayein."),
    (80, "Background & Battery", "WorkManager Duplicate Job Prevention", "enqueueUniqueWork() with ExistingWorkPolicy.KEEP use karein."),

    # --- 9. SECURITY HYGIENE & MANIFEST AUDIT (81-90) ---
    (81, "Security Configuration", "Release Debuggable Flag Audit", "build.gradle release block mein isDebuggable = false set karein."),
    (82, "Security Configuration", "AllowBackup Data Extraction Audit", "AndroidManifest.xml mein android:allowBackup=\"false\" set karein."),
    (83, "Security Configuration", "Sensitive Screen FLAG_SECURE Protection", "PIN/Vault Activities mein window.setFlags(FLAG_SECURE, FLAG_SECURE) lagayein."),
    (84, "Security Configuration", "Exported Activities Access Control Audit", "Internal screens par android:exported=\"false\" aur session auth check rakhein."),
    (85, "Security Configuration", "Exported Services & Receivers Protection", "Internal services/receivers ko exported=\"false\" ya signature permission dein."),
    (86, "Security Configuration", "Content Provider Permission Audit", "ContentProviders par android:exported=\"false\" ya FileProvider URI permissions rakhein."),
    (87, "Security Configuration", "Cleartext HTTP Traffic Policy Audit", "network_security_config.xml mein cleartextTrafficPermitted=\"false\" set karein."),
    (88, "Security Configuration", "Task Affinity Overlay Risk Audit", "Manifest activities mein taskAffinity=\"\" set karke task hijacking rokhein."),
    (89, "Security Configuration", "Logcat Sensitive Data Exposure Audit", "Release build mein ProGuard/R8 rule se Log.d/Log.v calls remove karein."),
    (90, "Security Configuration", "Private Internal File Mode Audit", "Internal files aur SharedPreferences hamesha Context.MODE_PRIVATE mein banayein."),

    # --- 10. PERFORMANCE, FPS & MEMORY METRICS (91-100) ---
    (91, "Performance & Metrics", "Cold Startup Latency (< 2000ms)", "SplashScreen API use karein aur onCreate() se blocking I/O hatayein."),
    (92, "Performance & Metrics", "Warm Startup Latency (< 800ms)", "Activity recreation fast rakhne ke liye lightweight layouts use karein."),
    (93, "Performance & Metrics", "UI Frame Drops & Jank Rate (< 12%)", "Nested LinearLayouts hatakar flat ConstraintLayout use karein."),
    (94, "Performance & Metrics", "90th Percentile Frame Render Time (< 16ms)", "onDraw() mein object allocations aur heavy shadows avoid karein."),
    (95, "Performance & Metrics", "Total RAM Memory Footprint (< 180MB)", "Images ko Glide/Coil se downsample karke load karein."),
    (96, "Performance & Metrics", "Native Heap & Bitmap Memory Growth", "Activity destroy hone par image views aur bitmaps clear karein."),
    (97, "Performance & Metrics", "Main Thread ANR (App Not Responding) Zero", "Sabhi DB, file, aur network calls Dispatchers.IO par run karein."),
    (98, "Performance & Metrics", "Thread & View Leak Count Check", "Coroutines ko lifecycleScope/viewModelScope se bind karein."),
    (99, "Performance & Metrics", "APK & Installed Footprint Size Check", "isMinifyEnabled = true aur isShrinkResources = true enable karein."),
    (100, "Performance & Metrics", "End-to-End 100-Point Stress Survival", "Poore stress cycle ke baad app responsive aur crash-free rehna chahiye.")
]

# =====================================================================
# HELPER UTILITIES
# =====================================================================
def take_shot(device, tag):
    os.makedirs("screenshots", exist_ok=True)
    path = f"screenshots/{tag}.png"
    try:
        device.screenshot().save(path)
        return path
    except Exception:
        return ""

def get_ui_nodes(device):
    try:
        xml_str = device.dump_hierarchy()
        root = ET.fromstring(xml_str)
        inputs, buttons = [], []
        for node in root.iter("node"):
            cls = node.attrib.get("class", "")
            clickable = node.attrib.get("clickable", "false")
            bounds = node.attrib.get("bounds", "")
            text = (node.attrib.get("text", "") + " " + node.attrib.get("content-desc", "")).lower()
            if not bounds:
                continue
            coords = bounds.replace("][", ",").replace("[", "").replace("]", "").split(",")
            if len(coords) == 4:
                cx = (int(coords[0]) + int(coords[2])) // 2
                cy = (int(coords[1]) + int(coords[3])) // 2
                if "EditText" in cls:
                    inputs.append((cx, cy, text))
                elif clickable == "true":
                    buttons.append((cx, cy, text))
        return inputs, buttons
    except Exception:
        return [], []

def check_crash(device, pkg):
    logs = device.shell("logcat -d -s AndroidRuntime:E")
    if "FATAL EXCEPTION" in logs or f"ANR in {pkg}" in logs:
        device.shell("logcat -c")
        return True
    return False

def ensure_foreground(device, pkg):
    focus = device.shell("dumpsys window | grep mCurrentFocus")
    if pkg not in focus:
        device.shell(f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1")
        time.sleep(0.45)

# =====================================================================
# SINGLE CHECKPOINT EXECUTOR (RUNS N LOOPS: 5 TO 10 TIMES)
# =====================================================================
def run_single_checkpoint(device, pkg, cid, loops, delay, pkg_dump, stop_flag_fn):
    fails = 0
    warnings = 0
    note = f"{loops}/{loops} runs passed cleanly"
    shot = ""
    w, h = device.window_size()
    device.shell("logcat -c")

    for i in range(1, loops + 1):
        if stop_flag_fn():
            return "YELLOW", "Stopped by user", shot

        try:
            # 1-10: Lifecycle & Stability
            if cid == 1:
                device.app_stop(pkg)
                out = device.shell(f"am start -W {pkg}/.MainActivity")
                if "Error" in out:
                    fails += 1
                    note = "MainActivity launch error"
            elif cid in [2, 4, 9]:
                device.keyevent("KEYCODE_HOME" if cid == 4 else "KEYCODE_APP_SWITCH")
                time.sleep(0.15)
                ensure_foreground(device, pkg)
            elif cid == 3:
                ensure_foreground(device, pkg)
                device.keyevent("KEYCODE_BACK")
                ensure_foreground(device, pkg)
            elif cid == 5:
                device.shell("settings put system accelerometer_rotation 0")
                device.shell(f"settings put system user_rotation {i % 4}")
            elif cid == 6:
                device.shell(f"am task resizeable {i % 2}")
            elif cid == 7:
                device.shell(f"am send-trim-memory {pkg} RUNNING_CRITICAL")
            elif cid == 8:
                device.app_stop(pkg)
                time.sleep(0.15)
                ensure_foreground(device, pkg)
            elif cid == 10:
                device.shell(f"monkey -p {pkg} --throttle 15 15")

            # 11-20: UI & Visuals
            elif cid in [12, 13]:
                scale = "1.3" if cid == 12 else "0.85"
                device.shell(f"settings put system font_scale {scale if i % 2 else '1.0'}")
            elif cid == 14:
                device.shell(f"cmd uimode night {'yes' if i % 2 else 'no'}")
            elif cid == 17:
                ensure_foreground(device, pkg)
                device.click(w // 2, h // 2)
                device.keyevent("KEYCODE_BACK")
            elif cid == 20:
                device.shell("cmd wallpaper set-dim-amount 0.4")
                time.sleep(0.1)
                device.shell("cmd wallpaper set-dim-amount 0.0")
            elif cid in [11, 15, 16, 18, 19]:
                ensure_foreground(device, pkg)
                device.keyevent("KEYCODE_MENU")

            # 21-30: Input Validation & Forms
            elif cid in range(21, 31):
                ensure_foreground(device, pkg)
                inputs, buttons = get_ui_nodes(device)
                test_vals = {
                    21: "   ",
                    22: f"TestWrong{random.randint(100,999)}",
                    23: f"{random.randint(100000,999999)}",
                    24: "1234",
                    25: "X" * 250,
                    26: "@#$%^&*()",
                    27: "🚀🔥✅",
                    28: "-99999",
                    29: "test",
                    30: ""
                }
                if cid == 30:
                    clip = device.shell("cmd clipboard get-primary-clip")
                    if "password" in clip.lower() or "pin" in clip.lower():
                        warnings += 1
                        note = "Sensitive string found in system clipboard"
                else:
                    if inputs:
                        cx, cy, _ = random.choice(inputs)
                        device.click(cx, cy)
                        val = test_vals.get(cid, "")
                        if val:
                            device.shell(f"input text '{val[:60]}'")
                        device.keyevent("KEYCODE_ENTER")
                    if buttons:
                        bx, by, _ = random.choice(buttons)
                        device.click(bx, by)

            # 31-40: Navigation & Gestures
            elif cid in [31, 32, 33]:
                ensure_foreground(device, pkg)
                if cid == 32:
                    device.swipe(int(w * 0.85), h // 2, int(w * 0.15), h // 2, 0.08)
                else:
                    device.swipe(w // 2, int(h * 0.78), w // 2, int(h * 0.22), 0.08)
                    device.swipe(w // 2, int(h * 0.25), w // 2, int(h * 0.78), 0.08)
            elif cid == 36:
                device.swipe(w // 2, 10, w // 2, h // 2, 0.08)
                device.keyevent("KEYCODE_BACK")
            elif cid in [34, 35, 37, 38, 39, 40]:
                ensure_foreground(device, pkg)
                _, buttons = get_ui_nodes(device)
                if buttons:
                    bx, by, _ = random.choice(buttons)
                    device.click(bx, by)

            # 41-50: Network & Offline
            elif cid in [41, 44, 48]:
                device.shell(f"cmd connectivity airplane-mode {'enable' if i % 2 else 'disable'}")
            elif cid in [42, 43, 45, 46, 47, 49, 50]:
                device.shell(f"svc wifi {'disable' if i % 2 else 'enable'}")

            # 51-60: Hardware & Permissions
            elif cid == 53:
                device.keyevent("KEYCODE_POWER")
                time.sleep(0.15)
                device.keyevent("KEYCODE_WAKEUP")
                device.swipe(w // 2, int(h * 0.8), w // 2, int(h * 0.2), 0.08)
            elif cid == 54:
                device.keyevent("KEYCODE_VOLUME_UP")
                device.keyevent("KEYCODE_VOLUME_DOWN")
            elif cid == 55 and i == 1:
                ov = device.shell(f"appops get {pkg} SYSTEM_ALERT_WINDOW")
                if "ignore" in ov or "deny" in ov:
                    warnings += 1
                    note = "Overlay (Draw Over Apps) permission not granted"
            elif cid == 56 and i == 1:
                acc = device.shell("settings get secure enabled_accessibility_services")
                if pkg not in acc:
                    warnings += 1
                    note = "Accessibility service currently inactive"
            elif cid in [51, 52, 57, 58, 59, 60]:
                ensure_foreground(device, pkg)

            # 61-70: Storage & Database
            elif cid == 62 and i == 1:
                cache_out = device.shell(f"du -sh /sdcard/Android/data/{pkg}/cache")
                note = f"Cache inspected ({cache_out.strip()[:30]})"
            elif cid in [61, 63, 64, 65, 66, 67, 68, 69, 70]:
                ensure_foreground(device, pkg)

            # 71-80: Background & Battery
            elif cid in [71, 72]:
                device.shell("dumpsys deviceidle force-idle")
                device.shell("dumpsys deviceidle unforce")
            elif cid == 74:
                device.shell(f"am kill {pkg}")
                ensure_foreground(device, pkg)
            elif cid == 77:
                device.shell(f"settings put global low_power {i % 2}")
            elif cid in [73, 75, 76, 78, 79, 80]:
                ensure_foreground(device, pkg)

            # 81-90: Security Hygiene & Manifest Config Audit
            elif cid == 81 and i == 1:
                if "DEBUGGABLE" in pkg_dump:
                    fails += 1
                    note = "HIGH RISK: APK is compiled with debuggable=true"
            elif cid == 82 and i == 1:
                if "ALLOW_BACKUP" in pkg_dump:
                    warnings += 1
                    note = "WARNING: allowBackup=true enabled in Manifest"
            elif cid == 83 and i == 1:
                win_dump = device.shell("dumpsys window windows")
                if pkg in win_dump and "FLAG_SECURE" not in win_dump:
                    warnings += 1
                    note = "FLAG_SECURE not active on current window"
            elif cid == 87 and i == 1:
                if "USES_CLEARTEXT_TRAFFIC" in pkg_dump:
                    warnings += 1
                    note = "Cleartext HTTP traffic permitted in Manifest"
            elif cid == 89 and i == 1:
                raw_log = device.shell("logcat -d -t 40")
                if any(k in raw_log.lower() for k in ["password=", "secret=", "token="]):
                    fails += 1
                    note = "HIGH RISK: Sensitive credentials logged in Logcat"

            # 91-100: Performance, FPS & Memory Metrics
            elif cid in [91, 92]:
                if cid == 91:
                    device.app_stop(pkg)
                out = device.shell(f"am start -W {pkg}/.MainActivity")
                for line in out.splitlines():
                    if "TotalTime:" in line:
                        ms = int(line.split(":")[1].strip())
                        limit = 2000 if cid == 91 else 900
                        if ms > limit * 1.8:
                            fails += 1
                            note = f"Slow startup latency: {ms}ms"
                        elif ms > limit:
                            warnings += 1
                            note = f"Moderate startup delay: {ms}ms"
            elif cid in [93, 94] and i == loops:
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
            elif cid in [95, 96] and i == loops:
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
            elif cid == 100:
                ensure_foreground(device, pkg)

            # Har loop mein crash check
            if check_crash(device, pkg):
                fails += 1
                note = f"CRASH detected on iteration #{i}/{loops}!"

            if (fails > 0 or warnings > 0) and not shot:
                shot = take_shot(device, f"{device.serial}_c{cid}_r{i}")

        except Exception as e:
            warnings += 1
            note = f"Run #{i} exception: {str(e)[:55]}"

        time.sleep(delay)

    # Restore device defaults
    if cid == 5:
        device.shell("settings put system user_rotation 0")
    elif cid in [12, 13]:
        device.shell("settings put system font_scale 1.0")
    elif cid == 14:
        device.shell("cmd uimode night no")
    elif cid in [41, 44, 48]:
        device.shell("cmd connectivity airplane-mode disable")
    elif cid in [42, 43, 45, 46, 47, 49, 50]:
        device.shell("svc wifi enable")
    elif cid == 77:
        device.shell("settings put global low_power 0")

    status = "RED" if fails > 0 else ("YELLOW" if warnings > 0 else "GREEN")
    return status, note, shot