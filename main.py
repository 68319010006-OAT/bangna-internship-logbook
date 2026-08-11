import sqlite3
import requests
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Bangna Internship Logbook System")

# ตั้งค่า Discord Webhook สำหรับแจ้งเตือนอาจารย์
DISCORD_WEBHOOK_URL = "วาง_WEBHOOK_URL_ตรงนี้"

# 1. ฟังก์ชันสร้างฐานข้อมูล SQLite ถ้ายังไม่มี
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

# เรียกสร้าง DB ตั้งแต่เปิดเซิร์ฟเวอร์
init_db()

# 2. หน้าหลักสำหรับกรอกบันทึกและแสดงรายการ
@app.get("/", response_class=HTMLResponse)
def home():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, student_name, student_id, work_date, work_detail, problem, status FROM internship_logs ORDER BY id DESC")
    logs = cursor.fetchall()
    conn.close()

    # สร้างแถวของตารางข้อมูล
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

# 3. API บันทึกข้อมูลและยิงแจ้งเตือนเข้า Discord
@app.post("/submit-log")
def submit_log(
    student_name: str = Form(...),
    student_id: str = Form(...),
    work_date: str = Form(...),
    work_detail: str = Form(...),
    problem: str = Form("")
):
    # บันทึกลง SQLite
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO internship_logs (student_name, student_id, work_date, work_detail, problem)
        VALUES (?, ?, ?, ?, ?)
    """, (student_name, student_id, work_date, work_detail, problem))
    conn.commit()
    conn.close()

    # ยิงแจ้งเตือนเข้า Discord (ถ้ามี Webhook URL)
    if DISCORD_WEBHOOK_URL and "http" in DISCORD_WEBHOOK_URL:
        message = (
            f"📬 **[มีบันทึกฝึกงานใหม่!]**\n"
            f"👤 **นักศึกษา:** {student_name} ({student_id})\n"
            f"📅 **วันที่ฝึกงาน:** {work_date}\n"
            f"📝 **งานที่ทำ:** {work_detail}\n"
            f"❓ **ปัญหา/สิ่งที่ได้เรียนรู้:** {problem if problem else 'ไม่มี'}"
        )
        try:
            requests.post(DISCORD_WEBHOOK_URL, json={"content": message})
        except Exception as e:
            print("Webhook error:", e)

    return HTMLResponse(content="<script>alert('บันทึกสมุดฝึกงานเรียบร้อยแล้ว!'); window.location.href='/';</script>")