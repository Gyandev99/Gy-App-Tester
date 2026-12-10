import os
import sys
import json
import time
import threading
import webbrowser
from datetime import datetime
import customtkinter as ctk
from PIL import Image, ImageDraw
from adbutils import adb
from jinja2 import Template
import audit_engine_100 as engine

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def resource_path(rel_path):
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, rel_path)

class GyAppTester(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Gy App Tester — 100-Point Deep QA & Stress Suite")
        self.geometry("1260x720")
        self.minsize(1100, 650)

        os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ["PATH"]
        os.makedirs("Saved_Reports", exist_ok=True)
        os.makedirs("screenshots", exist_ok=True)
        self.history_file = os.path.join("Saved_Reports", "reports_index.json")

        self.is_running = False
        self.stop_requested = False

        self._load_logo()
        self._build_ui()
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
        self.logo_img = ctk.CTkImage(Image.open(logo_path), size=(48, 48))

    def _build_ui(self):
        header = ctk.CTkFrame(self, height=74, corner_radius=0, fg_color="#090d16")
        header.pack(fill="x", side="top")

        ctk.CTkLabel(header, image=self.logo_img, text="").pack(side="left", padx=(20, 12), pady=12)

        t_frame = ctk.CTkFrame(header, fg_color="transparent")
        t_frame.pack(side="left", pady=10)
        ctk.CTkLabel(t_frame, text="Gy App Tester", font=("Segoe UI", 22, "bold"), text_color="#a855f7").pack(anchor="w")
        ctk.CTkLabel(t_frame, text="100-Point Complete Functional, UI, Network, Security Config & Stress Suite", font=("Segoe UI", 12), text_color="#94a3b8").pack(anchor="w")

        self.dev_status = ctk.CTkLabel(header, text="Scanning Devices...", font=("Segoe UI", 13, "bold"), fg_color="#1e293b", corner_radius=8, padx=14, pady=8)
        self.dev_status.pack(side="right", padx=20)

        self.tabs = ctk.CTkTabview(self, corner_radius=12, fg_color="#0f172a")
        self.tabs.pack(fill="both", expand=True, padx=16, pady=12)

        self.tab_run = self.tabs.add("🚀  100-Point Live Audit")
        self.tab_vault = self.tabs.add("📂  Saved Reports Vault")

        self._build_run_tab()
        self._build_vault_tab()

    def _build_run_tab(self):
        card = ctk.CTkFrame(self.tab_run, fg_color="#1e293b", corner_radius=12)
        card.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(card, text="Target App Package Name:", font=("Segoe UI", 13, "bold"), text_color="#cbd5e1").grid(row=0, column=0, padx=(14, 8), pady=(10, 4), sticky="w")
        ctk.CTkLabel(card, text="Or Pick Installed App:", font=("Segoe UI", 13, "bold"), text_color="#cbd5e1").grid(row=0, column=1, padx=8, pady=(10, 4), sticky="w")
        ctk.CTkLabel(card, text="Repeat Per Point:", font=("Segoe UI", 13, "bold"), text_color="#cbd5e1").grid(row=0, column=2, padx=8, pady=(10, 4), sticky="w")

        self.pkg_input = ctk.CTkEntry(card, width=240, height=38, font=("Segoe UI", 13))
        self.pkg_input.insert(0, "com.strictlock.app")
        self.pkg_input.grid(row=1, column=0, padx=(14, 8), pady=(0, 12))

        self.app_menu = ctk.CTkOptionMenu(card, width=215, height=38, values=["Refresh to load..."], command=self._select_pkg)
        self.app_menu.grid(row=1, column=1, padx=8, pady=(0, 12))

        self.loop_menu = ctk.CTkOptionMenu(card, width=135, height=38, values=["5x (500 runs)", "7x (700 runs)", "10x (1000 runs)"])
        self.loop_menu.set("7x (700 runs)")
        self.loop_menu.grid(row=1, column=2, padx=8, pady=(0, 12))

        ctk.CTkButton(card, text="🔄 Refresh", width=100, height=38, fg_color="#334155", hover_color="#475569", command=self.refresh_devices).grid(row=1, column=3, padx=6, pady=(0, 12))

        self.btn_start = ctk.CTkButton(card, text="▶ START 100-POINT AUDIT", width=200, height=38, font=("Segoe UI", 13, "bold"), fg_color="#7e22ce", hover_color="#6b21a8", command=self.start_audit)
        self.btn_start.grid(row=1, column=4, padx=6, pady=(0, 12))

        self.btn_stop = ctk.CTkButton(card, text="⏹ STOP", width=90, height=38, font=("Segoe UI", 13, "bold"), fg_color="#dc2626", hover_color="#b91c1c", state="disabled", command=self.stop_audit)
        self.btn_stop.grid(row=1, column=5, padx=(6, 14), pady=(0, 12))

        score_bar = ctk.CTkFrame(self.tab_run, fg_color="transparent")
        score_bar.pack(fill="x", padx=12, pady=4)

        self.badge_green = ctk.CTkLabel(score_bar, text="✅ GREEN (OK): 0", font=("Segoe UI", 14, "bold"), text_color="#4ade80", fg_color="#1e293b", corner_radius=8, width=200, height=40)
        self.badge_green.pack(side="left", padx=(0, 8))

        self.badge_yellow = ctk.CTkLabel(score_bar, text="⚠️ YELLOW (Minor): 0", font=("Segoe UI", 14, "bold"), text_color="#facc15", fg_color="#1e293b", corner_radius=8, width=200, height=40)
        self.badge_yellow.pack(side="left", padx=8)

        self.badge_red = ctk.CTkLabel(score_bar, text="❌ RED (Critical): 0", font=("Segoe UI", 14, "bold"), text_color="#f87171", fg_color="#1e293b", corner_radius=8, width=200, height=40)
        self.badge_red.pack(side="left", padx=8)

        self.lbl_prog = ctk.CTkLabel(score_bar, text="Progress: 0 / 100 Checkpoints", font=("Segoe UI", 14, "bold"), text_color="#c084fc")
        self.lbl_prog.pack(side="right", padx=8)

        self.prog_bar = ctk.CTkProgressBar(self.tab_run, height=14, corner_radius=7)
        self.prog_bar.set(0)
        self.prog_bar.pack(fill="x", padx=12, pady=(8, 10))

        self.console = ctk.CTkTextbox(self.tab_run, font=("Consolas", 13), fg_color="#060911", text_color="#e2e8f0", corner_radius=10)
        self.console.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.write_log("Gy App Tester Ready! Connect device via ADB, select app & repeat count, then click START.")

    def _build_vault_tab(self):
        bar = ctk.CTkFrame(self.tab_vault, fg_color="#1e293b", corner_radius=10)
        bar.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(bar, text="All Saved HTML Audit Reports (Stored Permanently in Saved_Reports Folder)", font=("Segoe UI", 14, "bold")).pack(side="left", padx=16, pady=12)
        ctk.CTkButton(bar, text="📁 Open Folder", width=135, fg_color="#334155", command=lambda: os.startfile(os.path.abspath("Saved_Reports"))).pack(side="right", padx=14, pady=10)
        ctk.CTkButton(bar, text="🔄 Reload Reports", width=135, command=self.load_saved_reports).pack(side="right", padx=6, pady=10)

        self.vault_list = ctk.CTkScrollableFrame(self.tab_vault, fg_color="#090d16", corner_radius=10)
        self.vault_list.pack(fill="both", expand=True, padx=12, pady=(0, 12))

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
            info = f"{devs[0].prop.model} (Android {devs[0].prop.get('ro.build.version.release')})"
            self.dev_status.configure(text=f"✅ {len(devs)} Connected: {info}", text_color="#4ade80")

            pkgs = sorted([p.replace("package:", "").strip() for p in devs[0].shell("pm list packages -3").splitlines() if p.strip()])
            if pkgs:
                self.app_menu.configure(values=pkgs)
                self.app_menu.set(pkgs[0])
        except Exception as e:
            self.dev_status.configure(text="⚠️ ADB Not Ready", text_color="#facc15")
            self.write_log(f"Device refresh error: {e}")

    def load_saved_reports(self):
        for child in self.vault_list.winfo_children():
            child.destroy()

        records = []
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    records = json.load(f)
            except Exception:
                records = []

        if not records:
            htmls = sorted([f for f in os.listdir("Saved_Reports") if f.endswith(".html")], reverse=True)
            for h in htmls:
                records.append({"file": h, "pkg": h.split("_Audit_")[0], "date": "Saved Report", "g": "-", "y": "-", "r": "-"})

        if not records:
            ctk.CTkLabel(self.vault_list, text="No reports saved yet. Run your first 100-point test!", font=("Segoe UI", 14), text_color="#94a3b8").pack(pady=40)
            return

        for rec in reversed(records):
            fpath = os.path.abspath(os.path.join("Saved_Reports", rec["file"]))
            if not os.path.exists(fpath):
                continue
            row = ctk.CTkFrame(self.vault_list, fg_color="#1e293b", corner_radius=8)
            row.pack(fill="x", padx=10, pady=6)

            ctk.CTkLabel(row, text=f"📄 {rec['pkg']}", font=("Segoe UI", 14, "bold"), text_color="#c084fc").pack(side="left", padx=(16, 12), pady=12)
            ctk.CTkLabel(row, text=f"🕒 {rec['date']}", font=("Segoe UI", 12), text_color="#94a3b8").pack(side="left", padx=10)
            ctk.CTkLabel(row, text=f"✅ {rec['g']}   ⚠️ {rec['y']}   ❌ {rec['r']}", font=("Segoe UI", 13, "bold")).pack(side="left", padx=20)

            ctk.CTkButton(row, text="🌐 Open Report", width=150, fg_color="#7e22ce", command=lambda p=fpath: webbrowser.open(f"file:///{p}")).pack(side="right", padx=14, pady=8)

    def start_audit(self):
        if self.is_running:
            return
        pkg = self.pkg_input.get().strip()
        if not pkg:
            self.write_log("ERROR: Enter a valid package name first.")
            return
        loops = int(self.loop_menu.get().split("x")[0])
        self.is_running = True
        self.stop_requested = False
        self.btn_start.configure(state="disabled", text="⏳ AUDIT IN PROGRESS...")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self._worker, args=(pkg, loops), daemon=True).start()

    def stop_audit(self):
        self.stop_requested = True
        self.write_log("Stopping audit safely after current checkpoint...")

    def _worker(self, pkg, loops):
        devs = adb.device_list()
        if not devs:
            self.write_log("ERROR: No device connected!")
            self._finish_state()
            return

        g_cnt = y_cnt = r_cnt = 0
        results = []
        start_time = time.time()
        total = len(devs) * 100
        done = 0

        for dev in devs:
            dev_name = f"{dev.prop.model or 'Android'} (v{dev.prop.get('ro.build.version.release') or '?'})"
            self.write_log(f"=== Starting 100-Point x {loops}-Loop Audit on {dev_name} ===")
            pkg_dump = dev.shell(f"dumpsys package {pkg}")

            for cid, cat, name, fix in engine.CHECKS_100:
                if self.stop_requested:
                    break
                status, note, shot = engine.run_single_checkpoint(
                    dev, pkg, cid, loops, 0.12, pkg_dump, lambda: self.stop_requested
                )
                done += 1
                if status == "GREEN":
                    g_cnt += 1
                elif status == "YELLOW":
                    y_cnt += 1
                else:
                    r_cnt += 1

                rel_shot = f"../{shot}" if shot else ""
                results.append({
                    "id": cid, "dev": dev_name, "cat": cat, "name": name,
                    "note": note, "status": status, "shot": rel_shot,
                    "fix": f"Passed ({loops}/{loops} runs)" if status == "GREEN" else fix
                })
                self.after(0, lambda g=g_cnt, y=y_cnt, r=r_cnt, d=done, t=total, c=cid, n=name, s=status: self._refresh_progress(g, y, r, d, t, c, n, s))

        mins = round((time.time() - start_time) / 60, 1)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        fname = f"{pkg}_Audit_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        fpath = os.path.join("Saved_Reports", fname)

        html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>100-Point Audit: {{ pkg }}</title>
        <style>body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f1f5f9;padding:24px;}
        .bar{display:flex;gap:16px;margin-bottom:20px;flex-wrap:wrap;}.card{background:#1e293b;padding:14px 22px;border-radius:8px;border:1px solid #334155;}
        table{width:100%;border-collapse:collapse;background:#1e293b;}th,td{padding:11px;border-bottom:1px solid #334155;text-align:left;font-size:13px;}
        th{background:#020617;color:#94a3b8;}.GREEN{color:#4ade80;font-weight:bold;}.YELLOW{color:#facc15;font-weight:bold;}.RED{color:#f87171;font-weight:bold;}
        img{width:120px;border-radius:6px;border:2px solid #ef4444;}</style></head><body>
        <h1>Gy App Tester — 100-Point Audit Report: {{ pkg }}</h1>
        <div class="bar"><div class="card">Date: <b>{{ dt }}</b></div><div class="card">Duration: <b>{{ mins }} mins</b> ({{ loops }}x/check)</div>
        <div class="card" style="color:#4ade80">✅ GREEN: <b>{{ g }}</b></div>
        <div class="card" style="color:#facc15">⚠️ YELLOW: <b>{{ y }}</b></div>
        <div class="card" style="color:#f87171">❌ RED: <b>{{ r }}</b></div></div>
        <table><tr><th>#</th><th>Device</th><th>Category</th><th>100-Point Check</th><th>Execution Result</th><th>Status</th><th>Screenshot</th><th>Fix Solution</th></tr>
        {% for row in rows %}<tr><td>{{ row.id }}</td><td>{{ row.dev }}</td><td>{{ row.cat }}</td><td><b>{{ row.name }}</b></td><td>{{ row.note }}</td>
        <td class="{{ row.status }}">{{ row.status }}</td>
        <td>{% if row.shot %}<a href="{{ row.shot }}" target="_blank"><img src="{{ row.shot }}"></a>{% else %}-{% endif %}</td>
        <td>{{ row.fix }}</td></tr>{% endfor %}</table></body></html>"""

        with open(fpath, "w", encoding="utf-8") as f:
            f.write(Template(html).render(pkg=pkg, dt=now_str, mins=mins, loops=loops, g=g_cnt, y=y_cnt, r=r_cnt, rows=results))

        records = []
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    records = json.load(f)
            except Exception:
                records = []
        records.append({"file": fname, "pkg": pkg, "date": now_str, "g": g_cnt, "y": y_cnt, "r": r_cnt})
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)

        self.after(0, self.load_saved_reports)
        self.write_log(f"✅ AUDIT FINISHED ({mins} mins)! Saved in Saved_Reports\\{fname}")
        self._finish_state()

    def _refresh_progress(self, g, y, r, done, total, cid, name, status):
        self.badge_green.configure(text=f"✅ GREEN (OK): {g}")
        self.badge_yellow.configure(text=f"⚠️ YELLOW (Minor): {y}")
        self.badge_red.configure(text=f"❌ RED (Critical): {r}")
        self.prog_bar.set(done / total)
        self.lbl_prog.configure(text=f"Progress: {done} / {total} Checkpoints")
        self.write_log(f"[{cid:03d}/100] {name}  =>  {status}")

    def _finish_state(self):
        self.is_running = False
        self.after(0, lambda: self.btn_start.configure(state="normal", text="▶ START 100-POINT AUDIT"))
        self.after(0, lambda: self.btn_stop.configure(state="disabled"))

if __name__ == "__main__":
    app = GyAppTester()
    app.mainloop()