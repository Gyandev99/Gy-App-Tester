import os
import sys

if hasattr(sys, "_MEIPASS"):
    sys.path.insert(0, sys._MEIPASS)
sys.path.insert(0, os.path.abspath("."))

import json
import time
import threading
import webbrowser
from datetime import datetime
from tkinter import filedialog
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk
from adbutils import adb
from jinja2 import Template
import audit_engine_100 as engine

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def resource_path(rel_path):
    local_file = os.path.join(os.path.abspath("."), rel_path)
    if os.path.exists(local_file):
        return local_file
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, rel_path)

class GyAppTester(ctk.CTk):
    def __init__(self):
        super().__init__()
        engine.SESSION_RECORD["ui_root"] = self
        self.title("Gy App Tester — Zero-Token Local & AI QA Suite")
        self.geometry("1280x740")
        self.minsize(1120, 660)

        os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ["PATH"]
        os.makedirs("Saved_Reports", exist_ok=True)
        os.makedirs("screenshots", exist_ok=True)
        self.history_file = os.path.join("Saved_Reports", "reports_index.json")
        self.config_file = "ai_config.json"

        self.is_running = False
        self.stop_requested = False
        self.lock_checkboxes = {}
        self.source_folder = ""

        self._load_logo()
        self._build_ui()
        self._load_saved_ai_config()
        self.refresh_devices()
        self.load_saved_reports()

    def _load_logo(self):
        logo_path = resource_path("logo.png")
        if not os.path.exists(logo_path):
            img = Image.new("RGBA", (128, 128), (126, 34, 206, 255))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([8, 8, 120, 120], radius=26, outline="white", width=6)
            img.save("logo.png")
            logo_path = "logo.png"
        pil_logo = Image.open(logo_path)
        self.logo_img = ctk.CTkImage(pil_logo, size=(48, 48))
        try:
            self._icon_tk = ImageTk.PhotoImage(pil_logo)
            self.iconphoto(False, self._icon_tk)
        except Exception:
            pass

    def _build_ui(self):
        header = ctk.CTkFrame(self, height=72, corner_radius=0, fg_color="#090d16")
        header.pack(fill="x", side="top")

        ctk.CTkLabel(header, image=self.logo_img, text="").pack(side="left", padx=(20, 12), pady=12)

        t_frame = ctk.CTkFrame(header, fg_color="transparent")
        t_frame.pack(side="left", pady=10)
        ctk.CTkLabel(t_frame, text="Gy App Tester (Zero-Token Local + Real Audit)", font=("Segoe UI", 21, "bold"), text_color="#a855f7").pack(anchor="w")
        ctk.CTkLabel(t_frame, text="Outside Lock/Bypass Audit -> Emulator/Phone Auth -> Inside Language, Theme & Feature Verification", font=("Segoe UI", 12), text_color="#94a3b8").pack(anchor="w")

        self.dev_status = ctk.CTkLabel(header, text="Scanning Devices...", font=("Segoe UI", 13, "bold"), fg_color="#1e293b", corner_radius=8, padx=14, pady=8)
        self.dev_status.pack(side="right", padx=20)

        self.tabs = ctk.CTkTabview(self, corner_radius=12, fg_color="#0f172a")
        self.tabs.pack(fill="both", expand=True, padx=16, pady=10)

        self.tab_run = self.tabs.add("🚀  Live Audit & Target Setup")
        self.tab_lock_apps = self.tabs.add("🔒  Select Apps To Lock & Test")
        self.tab_vault = self.tabs.add("📂  Saved Reports Vault")

        self._build_run_tab()
        self._build_lock_apps_tab()
        self._build_vault_tab()

    def _build_run_tab(self):
        ai_card = ctk.CTkFrame(self.tab_run, fg_color="#1e293b", corner_radius=10)
        ai_card.pack(fill="x", padx=12, pady=(8, 6))

        ctk.CTkLabel(ai_card, text="Engine Mode:", font=("Segoe UI", 13, "bold"), text_color="#c084fc").pack(side="left", padx=(14, 6), pady=10)
        self.ai_provider = ctk.CTkOptionMenu(
            ai_card,
            width=215,
            height=34,
            values=["Pure Local Offline (0 Tokens)", "Gemini", "OpenAI GPT", "Anthropic Claude"]
        )
        self.ai_provider.set("Pure Local Offline (0 Tokens)")
        self.ai_provider.pack(side="left", padx=6, pady=10)

        ctk.CTkLabel(ai_card, text="API Key (Optional):", font=("Segoe UI", 13, "bold"), text_color="#cbd5e1").pack(side="left", padx=(10, 6), pady=10)
        self.api_key_entry = ctk.CTkEntry(ai_card, width=260, height=34, placeholder_text="Optional (Not needed for Offline Mode)")
        self.api_key_entry.pack(side="left", padx=6, pady=10)

        ctk.CTkButton(ai_card, text="🔌 Test & Save", width=125, height=34, fg_color="#0284c7", hover_color="#0369a1", command=self._test_and_save_ai).pack(side="left", padx=6, pady=10)

        ctk.CTkButton(ai_card, text="📁 Code Folder", width=130, height=34, fg_color="#0f766e", hover_color="#115e59", command=self._pick_source_folder).pack(side="right", padx=14, pady=10)

        card = ctk.CTkFrame(self.tab_run, fg_color="#1e293b", corner_radius=10)
        card.pack(fill="x", padx=12, pady=6)

        self.pkg_input = ctk.CTkEntry(card, width=230, height=38, font=("Segoe UI", 13))
        self.pkg_input.insert(0, "com.strictlock.app")
        self.pkg_input.pack(side="left", padx=(14, 8), pady=10)

        self.app_menu = ctk.CTkOptionMenu(card, width=215, height=38, values=["Refresh to load..."], command=self._select_pkg)
        self.app_menu.pack(side="left", padx=6, pady=10)

        self.loop_menu = ctk.CTkOptionMenu(card, width=130, height=38, values=["3x (Quick)", "5x (Standard)", "7x (Deep)", "10x (Heavy)"])
        self.loop_menu.set("5x (Standard)")
        self.loop_menu.pack(side="left", padx=6, pady=10)

        ctk.CTkButton(card, text="🔄 Refresh", width=95, height=38, fg_color="#334155", command=self.refresh_devices).pack(side="left", padx=6, pady=10)

        self.btn_stop = ctk.CTkButton(card, text="⏹ STOP", width=85, height=38, font=("Segoe UI", 13, "bold"), fg_color="#dc2626", state="disabled", command=self.stop_audit)
        self.btn_stop.pack(side="right", padx=(6, 14), pady=10)

        self.btn_start = ctk.CTkButton(card, text="▶ START REAL AUDIT", width=200, height=38, font=("Segoe UI", 13, "bold"), fg_color="#7e22ce", hover_color="#6b21a8", command=self.start_audit)
        self.btn_start.pack(side="right", padx=6, pady=10)

        score_bar = ctk.CTkFrame(self.tab_run, fg_color="transparent")
        score_bar.pack(fill="x", padx=12, pady=4)

        self.badge_green = ctk.CTkLabel(score_bar, text="✅ PASS: 0", font=("Segoe UI", 13, "bold"), text_color="#4ade80", fg_color="#1e293b", corner_radius=8, width=145, height=38)
        self.badge_green.pack(side="left", padx=(0, 6))

        self.badge_yellow = ctk.CTkLabel(score_bar, text="⚠️ WARN: 0", font=("Segoe UI", 13, "bold"), text_color="#facc15", fg_color="#1e293b", corner_radius=8, width=145, height=38)
        self.badge_yellow.pack(side="left", padx=6)

        self.badge_red = ctk.CTkLabel(score_bar, text="❌ FAIL: 0", font=("Segoe UI", 13, "bold"), text_color="#f87171", fg_color="#1e293b", corner_radius=8, width=145, height=38)
        self.badge_red.pack(side="left", padx=6)

        self.badge_skip = ctk.CTkLabel(score_bar, text="⏭ SKIPPED: 0", font=("Segoe UI", 13, "bold"), text_color="#38bdf8", fg_color="#1e293b", corner_radius=8, width=155, height=38)
        self.badge_skip.pack(side="left", padx=6)

        self.lbl_prog = ctk.CTkLabel(score_bar, text="Progress: 0 / 100", font=("Segoe UI", 14, "bold"), text_color="#c084fc")
        self.lbl_prog.pack(side="right", padx=8)

        self.prog_bar = ctk.CTkProgressBar(self.tab_run, height=12, corner_radius=6)
        self.prog_bar.set(0)
        self.prog_bar.pack(fill="x", padx=12, pady=(6, 8))

        self.console = ctk.CTkTextbox(self.tab_run, font=("Consolas", 13), fg_color="#060911", text_color="#e2e8f0", corner_radius=10)
        self.console.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.write_log("Ready! Pure Local Offline (0 Tokens) mode active hai. Seedha 'START REAL AUDIT' dabayein!")

    def _build_lock_apps_tab(self):
        top = ctk.CTkFrame(self.tab_lock_apps, fg_color="#1e293b", corner_radius=10)
        top.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(top, text="Tick the apps you have LOCKED (or want to test locking) inside your App Locker:", font=("Segoe UI", 14, "bold")).pack(side="left", padx=16, pady=12)
        ctk.CTkButton(top, text="🔄 Reload Apps", width=150, command=self.refresh_devices).pack(side="right", padx=14, pady=10)

        self.lock_scroll = ctk.CTkScrollableFrame(self.tab_lock_apps, fg_color="#090d16", corner_radius=10)
        self.lock_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def _build_vault_tab(self):
        bar = ctk.CTkFrame(self.tab_vault, fg_color="#1e293b", corner_radius=10)
        bar.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(bar, text="All Saved HTML Audit Reports (Stored Permanently in Saved_Reports Folder)", font=("Segoe UI", 14, "bold")).pack(side="left", padx=16, pady=12)
        ctk.CTkButton(bar, text="📁 Open Folder", width=135, fg_color="#334155", command=lambda: os.startfile(os.path.abspath("Saved_Reports"))).pack(side="right", padx=14, pady=10)
        ctk.CTkButton(bar, text="🔄 Reload Reports", width=135, command=self.load_saved_reports).pack(side="right", padx=6, pady=10)

        self.vault_list = ctk.CTkScrollableFrame(self.tab_vault, fg_color="#090d16", corner_radius=10)
        self.vault_list.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def _test_and_save_ai(self):
        provider = self.ai_provider.get()
        clean_key = engine.extract_clean_key(self.api_key_entry.get(), provider)
        self.api_key_entry.delete(0, "end")
        self.api_key_entry.insert(0, clean_key)
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump({"provider": provider, "api_key": clean_key}, f)
        self.write_log(f"Testing {provider} mode...")
        def _ping():
            ok, msg = engine.test_ai_connection(provider, clean_key)
            self.after(0, lambda: self.write_log(f"{'✅' if ok else '❌'} {msg}"))
        threading.Thread(target=_ping, daemon=True).start()

    def _load_saved_ai_config(self):
        if os.path.exists(self.config_file):
            try:
                data = json.load(open(self.config_file, "r", encoding="utf-8"))
                prov = data.get("provider", "Pure Local Offline (0 Tokens)")
                self.ai_provider.set(prov)
                clean = engine.extract_clean_key(data.get("api_key", ""), prov)
                self.api_key_entry.delete(0, "end")
                self.api_key_entry.insert(0, clean)
            except Exception:
                pass

    def _pick_source_folder(self):
        folder = filedialog.askdirectory(title="Select Android Project Source Folder (Optional)")
        if folder:
            self.source_folder = folder
            self.write_log(f"📁 Selected Source Code Folder: {folder}")

    def write_log(self, msg):
        self.console.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
        self.console.see("end")

    def _select_pkg(self, val):
        if val and "Refresh" not in val:
            self.pkg_input.delete(0, "end")
            self.pkg_input.insert(0, val)

    def refresh_devices(self):
        try:
            devs = adb.device_list()
            if not devs:
                self.dev_status.configure(text="❌ No Device Connected", text_color="#f87171")
                return
            is_emu, dtype = engine.detect_device_environment(devs[0])
            self.dev_status.configure(text=f"✅ {dtype}", text_color="#4ade80")

            pkgs = sorted([p.replace("package:", "").strip() for p in devs[0].shell("pm list packages").splitlines() if p.strip()])
            third_party = sorted([p.replace("package:", "").strip() for p in devs[0].shell("pm list packages -3").splitlines() if p.strip()])
            if third_party:
                self.app_menu.configure(values=third_party)
                if self.pkg_input.get().strip() not in third_party:
                    self.app_menu.set(third_party[0])

            for w in self.lock_scroll.winfo_children():
                w.destroy()
            self.lock_checkboxes.clear()

            candidates = [p for p in pkgs if any(k in p for k in ["calc", "chrome", "settings", "gallery", "photos", "youtube", "whatsapp", "instagram", "dialer", "contacts", "messaging"]) or p in third_party]
            for p in sorted(set(candidates)):
                if p == self.pkg_input.get().strip():
                    continue
                var = ctk.BooleanVar(value=("calc" in p))
                cb = ctk.CTkCheckBox(self.lock_scroll, text=p, variable=var, font=("Segoe UI", 13))
                cb.pack(anchor="w", padx=16, pady=5)
                self.lock_checkboxes[p] = var

        except Exception as e:
            self.dev_status.configure(text="⚠️ ADB Not Ready", text_color="#facc15")
            self.write_log(f"Device refresh error: {e}")

    def load_saved_reports(self):
        for child in self.vault_list.winfo_children():
            child.destroy()
        records = []
        if os.path.exists(self.history_file):
            try:
                records = json.load(open(self.history_file, "r", encoding="utf-8"))
            except Exception:
                records = []
        if not records:
            ctk.CTkLabel(self.vault_list, text="No reports saved yet.", font=("Segoe UI", 14), text_color="#94a3b8").pack(pady=40)
            return
        for rec in reversed(records):
            fpath = os.path.abspath(os.path.join("Saved_Reports", rec["file"]))
            if not os.path.exists(fpath):
                continue
            row = ctk.CTkFrame(self.vault_list, fg_color="#1e293b", corner_radius=8)
            row.pack(fill="x", padx=10, pady=6)
            ctk.CTkLabel(row, text=f"📄 {rec['pkg']}", font=("Segoe UI", 14, "bold"), text_color="#c084fc").pack(side="left", padx=(16, 12), pady=12)
            ctk.CTkLabel(row, text=f"🕒 {rec['date']}", font=("Segoe UI", 12), text_color="#94a3b8").pack(side="left", padx=10)
            ctk.CTkLabel(row, text=f"✅ {rec.get('g',0)}   ⚠️ {rec.get('y',0)}   ❌ {rec.get('r',0)}   ⏭ {rec.get('s',0)}", font=("Segoe UI", 13, "bold")).pack(side="left", padx=20)
            ctk.CTkButton(row, text="🌐 Open Report", width=150, fg_color="#7e22ce", command=lambda p=fpath: webbrowser.open(f"file:///{p}")).pack(side="right", padx=14, pady=8)

    def start_audit(self):
        if self.is_running:
            return
        pkg = self.pkg_input.get().strip()
        provider = self.ai_provider.get()
        api_key = engine.extract_clean_key(self.api_key_entry.get(), provider)
        if not pkg:
            self.write_log("ERROR: Package name zaroori hai!")
            return

        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump({"provider": provider, "api_key": api_key}, f)

        loops = int(self.loop_menu.get().split("x")[0])
        selected_locks = [p for p, v in self.lock_checkboxes.items() if v.get()]
        ai_cfg = {"provider": provider, "api_key": api_key, "lock_apps": selected_locks}

        self.is_running = True
        self.stop_requested = False
        self.btn_start.configure(state="disabled", text="⏳ REAL AUDIT RUNNING...")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self._worker, args=(pkg, loops, ai_cfg), daemon=True).start()

    def stop_audit(self):
        self.stop_requested = True
        self.write_log("Stopping audit after current step...")

    def _worker(self, pkg, loops, ai_cfg):
        devs = adb.device_list()
        if not devs:
            self.write_log("ERROR: No device connected!")
            self._finish_state()
            return

        g_cnt = y_cnt = r_cnt = s_cnt = 0
        results = []
        start_time = time.time()
        total = len(devs) * 100
        done = 0

        for dev in devs:
            _, dev_name = engine.detect_device_environment(dev)
            self.write_log(f"=== Phase 1: Code Audit & Outside Lock Checks on {dev_name} ===")
            engine.run_static_code_audit(dev, pkg, self.source_folder)
            pkg_dump = dev.shell(f"dumpsys package {pkg}")

            for cid, cat, name, fix in engine.CHECKS_100:
                if self.stop_requested:
                    break
                status, note, shot = engine.run_single_checkpoint(
                    dev, pkg, cid, loops, 0.12, pkg_dump, lambda: self.stop_requested, ai_cfg
                )
                done += 1
                if status == "GREEN":
                    g_cnt += 1
                elif status == "YELLOW":
                    y_cnt += 1
                elif status == "RED":
                    r_cnt += 1
                else:
                    s_cnt += 1

                rel_shot = f"../{shot}" if shot else ""
                results.append({
                    "id": cid, "dev": dev_name, "cat": cat, "name": name,
                    "note": note, "status": status, "shot": rel_shot,
                    "fix": "Passed" if status == "GREEN" else ("Not executed / Skipped" if status == "SKIPPED" else fix)
                })
                self.after(0, lambda g=g_cnt, y=y_cnt, r=r_cnt, sk=s_cnt, d=done, t=total, c=cid, n=name, s=status: self._refresh_progress(g, y, r, sk, d, t, c, n, s))

        mins = round((time.time() - start_time) / 60, 1)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        fname = f"{pkg}_Audit_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        fpath = os.path.join("Saved_Reports", fname)

        html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Honest Audit: {{ pkg }}</title>
        <style>body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f1f5f9;padding:24px;}
        .bar{display:flex;gap:14px;margin-bottom:20px;flex-wrap:wrap;}.card{background:#1e293b;padding:12px 20px;border-radius:8px;border:1px solid #334155;}
        table{width:100%;border-collapse:collapse;background:#1e293b;}th,td{padding:11px;border-bottom:1px solid #334155;text-align:left;font-size:13px;}
        th{background:#020617;color:#94a3b8;}.GREEN{color:#4ade80;font-weight:bold;}.YELLOW{color:#facc15;font-weight:bold;}.RED{color:#f87171;font-weight:bold;}.SKIPPED{color:#38bdf8;font-weight:bold;}
        img{width:120px;border-radius:6px;border:2px solid #ef4444;}</style></head><body>
        <h1>Gy App Tester ({{ ai }}) — Real Audit Report: {{ pkg }}</h1>
        <div class="bar"><div class="card">Date: <b>{{ dt }}</b></div><div class="card">Duration: <b>{{ mins }} mins</b></div>
        <div class="card" style="color:#4ade80">✅ PASS: <b>{{ g }}</b></div>
        <div class="card" style="color:#facc15">⚠️ WARN: <b>{{ y }}</b></div>
        <div class="card" style="color:#f87171">❌ FAIL: <b>{{ r }}</b></div>
        <div class="card" style="color:#38bdf8">⏭ SKIPPED: <b>{{ sk }}</b></div></div>
        <table><tr><th>#</th><th>Device</th><th>Phase / Category</th><th>Checkpoint</th><th>Actual Result</th><th>Status</th><th>Screenshot</th><th>Fix / Reason</th></tr>
        {% for row in rows %}<tr><td>{{ row.id }}</td><td>{{ row.dev }}</td><td>{{ row.cat }}</td><td><b>{{ row.name }}</b></td><td>{{ row.note }}</td>
        <td class="{{ row.status }}">{{ row.status }}</td>
        <td>{% if row.shot %}<a href="{{ row.shot }}" target="_blank"><img src="{{ row.shot }}"></a>{% else %}-{% endif %}</td>
        <td>{{ row.fix }}</td></tr>{% endfor %}</table></body></html>"""

        with open(fpath, "w", encoding="utf-8") as f:
            f.write(Template(html).render(pkg=pkg, ai=ai_cfg["provider"], dt=now_str, mins=mins, g=g_cnt, y=y_cnt, r=r_cnt, sk=s_cnt, rows=results))

        records = []
        if os.path.exists(self.history_file):
            try:
                records = json.load(open(self.history_file, "r", encoding="utf-8"))
            except Exception:
                records = []
        records.append({"file": fname, "pkg": pkg, "date": now_str, "g": g_cnt, "y": y_cnt, "r": r_cnt, "s": s_cnt})
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)

        self.after(0, self.load_saved_reports)
        self.write_log(f"✅ AUDIT FINISHED ({mins} mins)! Saved in Saved_Reports\\{fname}")
        self._finish_state()

    def _refresh_progress(self, g, y, r, sk, done, total, cid, name, status):
        self.badge_green.configure(text=f"✅ PASS: {g}")
        self.badge_yellow.configure(text=f"⚠️ WARN: {y}")
        self.badge_red.configure(text=f"❌ FAIL: {r}")
        self.badge_skip.configure(text=f"⏭ SKIPPED: {sk}")
        self.prog_bar.set(done / total)
        self.lbl_prog.configure(text=f"Progress: {done} / {total}")
        self.write_log(f"[{cid:03d}/100] {name}  =>  {status}")

    def _finish_state(self):
        self.is_running = False
        self.after(0, lambda: self.btn_start.configure(state="normal", text="▶ START REAL AUDIT"))
        self.after(0, lambda: self.btn_stop.configure(state="disabled"))

if __name__ == "__main__":
    app = GyAppTester()
    app.mainloop()