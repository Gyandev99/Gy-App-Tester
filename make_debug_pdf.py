from fpdf import FPDF

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()

pdf.set_font("Arial", "B", 16)
pdf.cell(0, 10, "Gy App Tester - API Debugging, fix_all.py & CMD Guide", ln=True)
pdf.ln(4)

sections = [
    ("1. API Connect Kyon Nahi Ho Raha Tha (5 Root Causes)", [
        "- Error Masking: Purana code HTTP errors chhupa kar sirf 'models unreachable' dikha raha tha.",
        "- Masked Box (show='*'): Double-paste aur quotes/spaces ki wajah se key format kharab ho raha tha.",
        "- sys._MEIPASS Path: PyInstaller temp bundle path missing hone se ModuleNotFoundError aaya.",
        "- AQ.Ab... Key Prefix: Google AI Studio ki 2026 keys 'AQ.Ab' se shuru hoti hain; purana code sirf 'AIza' check kar raha tha aur 'AQ.' ko Vertex URL par bhej kar 403 de raha tha.",
        "- Deprecated Model (404): gemini-2.5-pro deprecate hone se 404 aaya; live /v1beta/models auto-discovery se ye solve hua."
    ]),
    ("2. fix_all.py Kaise Kaam Karti Hai", [
        "- Clean Write: Bina Notepad manual copy-paste ke poori audit_engine_100.py ko exact indentation ke saath write karti hai.",
        "- Syntax Check: Build se pehle 'python -c \"import audit_engine_100\"' se error check karti hai.",
        "- Auto Build & Copy: Purane build/dist clean karke PyInstaller chalati hai aur final GyAppTester.exe ko main folder mein copy karti hai."
    ]),
    ("3. CMD Commands & PyInstaller Flags", [
        "- cd /d D:\\App_Tester : Drive aur folder change karta hai.",
        "- del /F /Q & rmdir /S /Q : Purani files aur build/dist folders ko force delete karta hai.",
        "- python -c \"...\" : Command line se direct Python snippet run karta hai.",
        "- copy /Y dist\\GyAppTester.exe . : Nayi .exe ko current folder mein overwrite copy karta hai.",
        "- PyInstaller Flags: --noconsole (no CMD popup), --onefile (single exe), --paths . (local module path), --add-data (bundle assets), --hidden-import (adbutils, jinja2, PIL)."
    ])
]

for title, items in sections:
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, title, ln=True)
    pdf.set_font("Arial", "", 10)
    for item in items:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 6, item)
    pdf.ln(3)

pdf.output("Gy_App_Tester_Debug_And_CMD_Guide.pdf")
print("PDF Created: Gy_App_Tester_Debug_And_CMD_Guide.pdf")