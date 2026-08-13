import sqlite3
import requests
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse

app = FastAPI(title="Bangna Internship Logbook System")

# ตั้งค่าการแจ้งเตือน
DISCORD_WEBHOOK_URL = "วาง_DISCORD_WEBHOOK_URL_ตรงนี้"
LINE_CHANNEL_ACCESS_TOKEN = "QXvr2Yc0ZKuXwFWk0+GUuzvcQ6++4FNA6Tp1ZKzjCpj5fC9rnzaUWxJRuRcGWVE4pnz7ZHPISj+LAS8ZlmSF1JywBwC3kfeLhSW0Vnk4GvusIqXDk5u2NrYJDPxgOFKzBHBhW0jf52tCsV9Zi3RhNgdB04t89/1O/w1cDnyilFU="
LINE_USER_ID = "U7ecf867e979742e11e37139300520426"

def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS internship_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            student_id TEXT NOT NULL,
            work_date TEXT NOT NULL,
            work_detail TEXT NOT NULL,
            problem TEXT,
            status TEXT DEFAULT 'รอการตรวจ'
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.get("/", response_class=HTMLResponse)
def home():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, student_name, student_id, work_date, work_detail, problem, status FROM internship_logs ORDER BY id DESC")
    logs = cursor.fetchall()
    conn.close()

    rows_html = ""
    for log in logs:
        log_id, name, s_id, date, detail, problem, status = log
        status_color = "#e67e22" if status == 'รอการตรวจ' else "#2ecc71"
        rows_html += f"""
        <tr>
            <td style="padding: 10px; border: 1px solid #ddd;">{date}</td>
            <td style="padding: 10px; border: 1px solid #ddd;">{name} ({s_id})</td>
            <td style="padding: 10px; border: 1px solid #ddd;">{detail}</td>
            <td style="padding: 10px; border: 1px solid #ddd;">{problem or '-'}</td>
            <td style="padding: 10px; border: 1px solid #ddd; color: {status_color}; font-weight: bold;">{status}</td>
        </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>สมุดบันทึกการฝึกงาน - พณิชยการบางนา</title>
        <meta charset="utf-8">
    </head>
    <body style="font-family: Arial, sans-serif; margin: 40px; background-color: #f9f9f9;">
        <div style="max-width: 800px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1);">
            <h2 style="color: #2c3e50; text-align: center;">📘 ระบบบันทึกสมุดฝึกงาน พณิชยการบางนา</h2>
            <hr>
            
            <h3>📝 บันทึกการฝึกงานประจำวัน</h3>
            <form action="/submit-log" method="post" style="display: flex; flex-direction: column; gap: 10px;">
                <input type="text" name="student_name" placeholder="ชื่อ-นามสกุล นักศึกษา" required style="padding: 8px;">
                <input type="text" name="student_id" placeholder="รหัสนักศึกษา" required style="padding: 8px;">
                <input type="date" name="work_date" required style="padding: 8px;">
                <textarea name="work_detail" placeholder="รายละเอียดงานที่ได้รับมอบหมายในวันนี้..." rows="4" required style="padding: 8px;"></textarea>
                <textarea name="problem" placeholder="ปัญหาที่พบ / สิ่งที่ได้เรียนรู้ (ถ้ามี)..." rows="2" style="padding: 8px;"></textarea>
                <button type="submit" style="background-color: #3498db; color: white; border: none; padding: 10px; font-size: 16px; cursor: pointer; border-radius: 4px;">
                    📌 บันทึกและส่งให้อาจารย์ตรวจ
                </button>
            </form>

            <hr style="margin-top: 30px;">
            <h3>📋 ประวัติการบันทึกฝึกงาน</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background-color: #34495e; color: white;">
                        <th style="padding: 10px; border: 1px solid #ddd;">วันที่</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">นักศึกษา</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">งานที่ทำ</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">ปัญหา/สิ่งที่เรียนรู้</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">สถานะ</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else '<tr><td colspan="5" style="text-align:center; padding:10px;">ยังไม่มีข้อมูลการบันทึก</td></tr>'}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """

@app.post("/submit-log")
def submit_log(
    student_name: str = Form(...),
    student_id: str = Form(...),
    work_date: str = Form(...),
    work_detail: str = Form(...),
    problem: str = Form("")
):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO internship_logs (student_name, student_id, work_date, work_detail, problem)
        VALUES (?, ?, ?, ?, ?)
    """, (student_name, student_id, work_date, work_detail, problem))
    conn.commit()
    conn.close()

    message_text = (
        f"📬 [มีบันทึกฝึกงานใหม่!]\n"
        f"👤 นักศึกษา: {student_name} ({student_id})\n"
        f"📅 วันที่: {work_date}\n"
        f"📝 งานที่ทำ: {work_detail}\n"
        f"❓ ปัญหา/สิ่งที่เรียนรู้: {problem if problem else 'ไม่มี'}"
    )

    # 1. แจ้งเตือนเข้า Discord Webhook
    if DISCORD_WEBHOOK_URL and "http" in DISCORD_WEBHOOK_URL:
        try:
            requests.post(DISCORD_WEBHOOK_URL, json={"content": message_text})
        except Exception as e:
            print("Discord Webhook Error:", e)

    # 2. แจ้งเตือนเข้า LINE พร้อม Print Debug เช็กสถานะ
    if LINE_CHANNEL_ACCESS_TOKEN and "วาง_" not in LINE_CHANNEL_ACCESS_TOKEN:
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}"
            }
            payload = {
                "to": LINE_USER_ID,
                "messages": [{
                    "type": "text",
                    "text": message_text
                }]
            }
            res = requests.post("https://api.line.me/v2/bot/message/push", headers=headers, json=payload)
            print("--- LINE DEBUG ---")
            print("Status Code:", res.status_code)
            print("Response:", res.text)
            print("------------------")
        except Exception as e:
            print("LINE Messaging API Error:", e)

    return HTMLResponse(content="<script>alert('บันทึกสมุดฝึกงานเรียบร้อยแล้ว!'); window.location.href='/';</script>")
    import sqlite3
import requests
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse

app = FastAPI(title="Bangna Internship Logbook System")

DISCORD_WEBHOOK_URL = "วาง_DISCORD_WEBHOOK_URL_ตรงนี้"
LINE_CHANNEL_ACCESS_TOKEN = "วาง_CHANNEL_ACCESS_TOKEN_ตรงนี้"
LINE_USER_ID = "วาง_USER_ID_ตรงนี้"

def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS internship_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            student_id TEXT NOT NULL,
            work_date TEXT NOT NULL,
            work_detail TEXT NOT NULL,
            problem TEXT,
            status TEXT DEFAULT 'รอการตรวจ'
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.get("/", response_class=HTMLResponse)
def home():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, student_name, student_id, work_date, work_detail, problem, status FROM internship_logs ORDER BY id DESC")
    logs = cursor.fetchall()
    conn.close()

    rows_html = ""
    for log in logs:
        log_id, name, s_id, date, detail, problem, status = log
        status_color = "#e67e22" if status == 'รอการตรวจ' else "#2ecc71"
        
        # เพิ่มปุ่มกดตรวจในคอลัมน์สถานะ (ถ้ายSTATUS เป็นรอการตรวจ จะแสดงปุ่มกดตรวจ)
        if status == 'รอการตรวจ':
            action_btn = f"""
            <form action="/approve-log/{log_id}" method="post" style="margin: 0; display: inline;">
                <button type="submit" style="background-color: #2ecc71; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer; font-size: 12px; margin-left: 5px;">
                    ✅ กดตรวจ
                </button>
            </form>
            """
        else:
            action_btn = ""

        rows_html += f"""
        <tr>
            <td style="padding: 10px; border: 1px solid #ddd;">{date}</td>
            <td style="padding: 10px; border: 1px solid #ddd;">{name} ({s_id})</td>
            <td style="padding: 10px; border: 1px solid #ddd;">{detail}</td>
            <td style="padding: 10px; border: 1px solid #ddd;">{problem or '-'}</td>
            <td style="padding: 10px; border: 1px solid #ddd; color: {status_color}; font-weight: bold;">
                {status} {action_btn}
            </td>
        </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>สมุดบันทึกการฝึกงาน - พณิชยการบางนา</title>
        <meta charset="utf-8">
    </head>
    <body style="font-family: Arial, sans-serif; margin: 40px; background-color: #f9f9f9;">
        <div style="max-width: 850px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1);">
            <h2 style="color: #2c3e50; text-align: center;">📘 ระบบบันทึกสมุดฝึกงาน พณิชยการบางนา</h2>
            <hr>
            
            <h3>📝 บันทึกการฝึกงานประจำวัน</h3>
            <form action="/submit-log" method="post" style="display: flex; flex-direction: column; gap: 10px;">
                <input type="text" name="student_name" placeholder="ชื่อ-นามสกุล นักศึกษา" required style="padding: 8px;">
                <input type="text" name="student_id" placeholder="รหัสนักศึกษา" required style="padding: 8px;">
                <input type="date" name="work_date" required style="padding: 8px;">
                <textarea name="work_detail" placeholder="รายละเอียดงานที่ได้รับมอบหมายในวันนี้..." rows="4" required style="padding: 8px;"></textarea>
                <textarea name="problem" placeholder="ปัญหาที่พบ / สิ่งที่ได้เรียนรู้ (ถ้ามี)..." rows="2" style="padding: 8px;"></textarea>
                <button type="submit" style="background-color: #3498db; color: white; border: none; padding: 10px; font-size: 16px; cursor: pointer; border-radius: 4px;">
                    📌 บันทึกและส่งให้อาจารย์ตรวจ
                </button>
            </form>

            <hr style="margin-top: 30px;">
            <h3>📋 ประวัติการบันทึกฝึกงาน</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background-color: #34495e; color: white;">
                        <th style="padding: 10px; border: 1px solid #ddd;">วันที่</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">นักศึกษา</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">งานที่ทำ</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">ปัญหา/สิ่งที่เรียนรู้</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">สถานะ</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else '<tr><td colspan="5" style="text-align:center; padding:10px;">ยังไม่มีข้อมูลการบันทึก</td></tr>'}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """

@app.post("/submit-log")
def submit_log(
    student_name: str = Form(...),
    student_id: str = Form(...),
    work_date: str = Form(...),
    work_detail: str = Form(...),
    problem: str = Form("")
):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO internship_logs (student_name, student_id, work_date, work_detail, problem)
        VALUES (?, ?, ?, ?, ?)
    """, (student_name, student_id, work_date, work_detail, problem))
    conn.commit()
    conn.close()

    message_text = (
        f"📬 [มีบันทึกฝึกงานใหม่!]\n"
        f"👤 นักศึกษา: {student_name} ({student_id})\n"
        f"📅 วันที่: {work_date}\n"
        f"📝 งานที่ทำ: {work_detail}\n"
        f"❓ ปัญหา/สิ่งที่เรียนรู้: {problem if problem else 'ไม่มี'}"
    )

    if DISCORD_WEBHOOK_URL and "http" in DISCORD_WEBHOOK_URL:
        try:
            requests.post(DISCORD_WEBHOOK_URL, json={"content": message_text})
        except Exception as e:
            print("Discord Webhook Error:", e)

    if LINE_CHANNEL_ACCESS_TOKEN and "วาง_" not in LINE_CHANNEL_ACCESS_TOKEN:
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}"
            }
            payload = {
                "to": LINE_USER_ID,
                "messages": [{"type": "text", "text": message_text}]
            }
            requests.post("https://api.line.me/v2/bot/message/push", headers=headers, json=payload)
        except Exception as e:
            print("LINE Messaging API Error:", e)

    return HTMLResponse(content="<script>alert('บันทึกสมุดฝึกงานเรียบร้อยแล้ว!'); window.location.href='/';</script>")

# API เพิ่มใหม่: สำหรับให้อาจารย์กดเปลี่ยนสถานะเป็น "ตรวจแล้ว"
@app.post("/approve-log/{log_id}")
def approve_log(log_id: int):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE internship_logs SET status = 'ตรวจแล้ว' WHERE id = ?", (log_id,))
    conn.commit()
    conn.close()
    return HTMLResponse(content="<script>alert('อนุมัติการตรวจเรียบร้อยแล้ว!'); window.location.href='/';</script>")