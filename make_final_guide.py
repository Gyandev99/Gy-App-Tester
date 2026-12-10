from fpdf import FPDF
import os

class GyGuidePDF(FPDF):
    def header(self):
        self.set_fill_color(9, 13, 22)
        self.rect(0, 0, 210, 22, 'F')
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(192, 132, 252)
        self.cell(0, 12, "Gy App Tester (100-Point Suite) - Complete Setup & User Guide", align="C", ln=True)
        self.ln(5)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()} | Gy App Tester - Local Android QA & Security Audit Tool", align="C")

    def title_bar(self, txt):
        self.ln(3)
        self.set_fill_color(237, 233, 254)
        self.set_text_color(30, 27, 75)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, f"  {txt}", fill=True, ln=True)
        self.ln(2)

    def para(self, txt):
        self.set_text_color(30, 41, 59)
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, 5.5, txt)
        self.ln(1)

    def cmd_box(self, txt):
        self.set_fill_color(241, 245, 249)
        self.set_text_color(15, 23, 42)
        self.set_font("Courier", "B", 9.5)
        self.multi_cell(0, 5.5, txt, border=1, fill=True)
        self.ln(2)

pdf = GyGuidePDF()
pdf.set_auto_page_break(auto=True, margin=16)
pdf.add_page()

pdf.title_bar("1. Gy App Tester Kya Hai?")
pdf.para(
    "Gy App Tester ek standalone Windows desktop software (.exe) hai jo kisi bhi Android app ko 100 alag-alag "
    "points par check karta hai. Har ek point ko aap 5, 7, ya 10 baar repeat (500 se 1000 automated actions) karke "
    "check kar sakte hain. Jahan bhi app crash ho, lag kare, galat PIN/OTP par khule, ya security risk mile - "
    "wahan ye Screenshot kheench kar Saved_Reports folder mein permanent HTML report save kar deta hai."
)

pdf.title_bar("2. Naya Setup Kaise Banayein (Step-by-Step)")
pdf.para("STEP 1: D: Drive mein 'App_Tester' naam ka folder banayein aur usme apna logo 'logo.png' naam se rakhein.")
pdf.para("STEP 2: Android Studio ke SDK -> platform-tools folder se ye 3 files D:\\App_Tester mein copy karein:\n"
         "   - adb.exe\n   - AdbWinApi.dll\n   - AdbWinUsbApi.dll")
pdf.para("STEP 3: D:\\App_Tester folder mein CMD khol kar zaroori Python libraries install karein:")
pdf.cmd_box("pip install customtkinter pillow adbutils jinja2 pyinstaller fpdf2")
pdf.para("STEP 4: Folder mein 2 Python files banayein:\n"
         "   1. audit_engine_100.py (Isme 100 checkpoints aur 5x-10x loop testing logic rehta hai)\n"
         "   2. gy_auditor_app.py (Isme Full HD GUI, Saved Reports Vault, aur logo design rehta hai)")
pdf.para("STEP 5: Bina CMD window wali single .exe file banane ke liye CMD mein ye command chalayein:")
pdf.cmd_box("pyinstaller --noconsole --onefile --name \"GyAppTester\" --add-data \"logo.png;.\" --icon=\"logo.png\" gy_auditor_app.py\ncopy dist\\GyAppTester.exe .")

pdf.title_bar("3. GyAppTester.exe Kaise Use Karein?")
pdf.para(
    "1. Phone ko USB cable se PC mein lagayein aur USB Debugging ON karein (ya Android Studio Emulator chalayein).\n"
    "2. GyAppTester.exe par double-click karein (pichhe koi kala CMD nahi khulega).\n"
    "3. 'Refresh' dabakar connected phone ke installed apps ki list load karein ya package name type karein.\n"
    "4. Repeat Per Point mein '5x', '7x', ya '10x' chunein aur 'START 100-POINT AUDIT' dabayein.\n"
    "5. Test poora hone par 'Saved Reports Vault' tab mein jayein - wahan purani aur nayi saari HTML reports "
    "date, Green/Yellow/Red score, screenshots aur fix solution ke saath hamesha save rahengi."
)

pdf.title_bar("4. 100 Checkpoints Ki 10 Categories (10 Points Har Category Mein)")
cats = [
    "01 - 10  | Lifecycle & Stability: Cold/Warm launch, Back spam, Rotation, Split-screen, Low RAM, Force-stop.",
    "11 - 20  | UI & Visual Layout: DPI scaling, 130%/85% Font size, Dark/Light mode, Notch, Keyboard overlap, Wallpaper.",
    "21 - 30  | Input & Forms: Empty submit, Wrong PIN/Password, Invalid OTP, Double-click guard, Long text, Clipboard.",
    "31 - 40  | Navigation & Gestures: Fast scroll, Horizontal swipe, Pull-to-refresh, Bottom tabs, Deep links, WebView.",
    "41 - 50  | Network & Offline: Airplane mode, Wi-Fi drop, Mobile data switch, Offline cache, Slow net, JSON errors.",
    "51 - 60  | Hardware & Permissions: Permission deny/revoke, Screen lock/wake, Volume keys, Overlay, Accessibility.",
    "61 - 70  | Storage & Database: Scoped storage, Cache bloat, Disk full, DB migration, Concurrent read/write.",
    "71 - 80  | Background & Battery: Doze mode, Standby bucket, Foreground service, Auto-restart, Battery saver, Wakelock.",
    "81 - 90  | Security Configuration: Debuggable flag, AllowBackup, FLAG_SECURE, Exported activities, HTTP, Logcat leak.",
    "91 - 100 | Performance & Metrics: Cold/Warm startup ms, Janky frames %, RAM MB limit, ANR zero, APK size."
]
for c in cats:
    pdf.para(c)

out_pdf = os.path.join(os.getcwd(), "Gy_App_Tester_Complete_Guide.pdf")
pdf.output(out_pdf)
print(f"PDF Guide saved at: {out_pdf}")