import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse
import uvicorn

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.database import engine, Base, SessionLocal
from backend.whatsapp.webhook import handle_incoming_message, get_last_mock_response
from backend.booking.manager import get_all_upcoming_appointments, get_services
from backend.reminders.scheduler import start_scheduler
from backend.config import settings

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield


app = FastAPI(title="SalonBot - WhatsApp Automation", lifespan=lifespan)


@app.get("/")
async def root():
    return {"status": "ok", "bot": "SalonBot", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/webhook/twilio")
async def twilio_webhook(
    From: str = Form(""),
    Body: str = Form(""),
):
    phone = From.replace("whatsapp:", "")
    message = Body.strip()
    if not phone or not message:
        raise HTTPException(status_code=400, detail="Missing phone or message")
    handle_incoming_message(phone, message)
    return {"status": "ok"}


@app.get("/webhook/twilio")
async def twilio_webhook_verify():
    return "Twilio Webhook Active"


@app.post("/webhook/mock")
async def mock_webhook(request: Request):
    data = await request.json()
    phone = data.get("phone", "+966500000000")
    message = data.get("message", "")
    handle_incoming_message(phone, message)
    return {"status": "ok"}


@app.get("/last-response")
async def last_response():
    return {"response": get_last_mock_response()}


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    db = SessionLocal()
    try:
        appointments = get_all_upcoming_appointments(db)
        services = get_services()

        html = f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SalonBot - لوحة التحكم</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; }}
        body {{ background: #f8f9fa; color: #1a1a2e; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 16px; margin-bottom: 30px; }}
        header h1 {{ font-size: 28px; margin-bottom: 8px; }}
        header p {{ opacity: 0.9; font-size: 14px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 30px; }}
        .stat-card {{ background: white; border-radius: 12px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
        .stat-card .number {{ font-size: 32px; font-weight: bold; color: #667eea; }}
        .stat-card .label {{ font-size: 14px; color: #666; margin-top: 4px; }}
        .card {{ background: white; border-radius: 12px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); margin-bottom: 20px; }}
        .card h2 {{ font-size: 18px; margin-bottom: 16px; color: #333; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ text-align: right; padding: 12px 8px; border-bottom: 1px solid #eee; font-size: 14px; }}
        th {{ color: #666; font-weight: 600; font-size: 12px; }}
        .status {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 500; }}
        .status.confirmed {{ background: #d4edda; color: #155724; }}
        .status.cancelled {{ background: #f8d7da; color: #721c24; }}
        .empty {{ text-align: center; padding: 40px; color: #999; }}
        .demo-section {{ background: #fff3cd; border: 1px solid #ffc107; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
        .demo-section h3 {{ color: #856404; margin-bottom: 12px; }}
        .demo-input {{ display: flex; gap: 8px; margin-top: 12px; }}
        .demo-input input {{ flex: 1; padding: 10px 16px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; }}
        .demo-input button {{ padding: 10px 24px; background: #667eea; color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 14px; }}
        .demo-input button:hover {{ background: #5a67d8; }}
        .chat-box {{ background: #f0f0f0; border-radius: 12px; padding: 16px; margin-top: 12px; max-height: 400px; overflow-y: auto; }}
        .chat-msg {{ margin-bottom: 12px; }}
        .chat-msg.user {{ text-align: left; }}
        .chat-msg.bot {{ text-align: right; }}
        .chat-msg .bubble {{ display: inline-block; padding: 10px 16px; border-radius: 16px; max-width: 80%; font-size: 14px; line-height: 1.5; }}
        .chat-msg.user .bubble {{ background: #667eea; color: white; border-bottom-left-radius: 4px; }}
        .chat-msg.bot .bubble {{ background: white; color: #333; border-bottom-right-radius: 4px; box-shadow: 0 1px 4px rgba(0,0,0,0.1); }}
        .chat-msg .meta {{ font-size: 11px; color: #999; margin: 4px 8px; }}
        .service-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 12px; }}
        .service-item {{ background: #f8f9fa; border-radius: 8px; padding: 12px 16px; }}
        .service-item .name {{ font-weight: 600; }}
        .service-item .price {{ color: #667eea; font-weight: 500; }}
        .service-item .duration {{ color: #666; font-size: 13px; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🤍 SalonBot — لوحة التحكم</h1>
            <p>نظام أتمتة الواتساب لـ {settings.salon_name}</p>
        </header>

        <div class="stats">
            <div class="stat-card">
                <div class="number">{len(appointments)}</div>
                <div class="label">إجمالي الحجوزات القادمة</div>
            </div>
            <div class="stat-card">
                <div class="number">{len([a for a in appointments if a.status == 'confirmed'])}</div>
                <div class="label">حجوزات مؤكدة</div>
            </div>
            <div class="stat-card">
                <div class="number">{len(services)}</div>
                <div class="label">خدمات متوفرة</div>
            </div>
            <div class="stat-card">
                <div class="number">{settings.salon_work_hours.split('-')[0]} – {settings.salon_work_hours.split('-')[1]}</div>
                <div class="label">أوقات العمل</div>
            </div>
        </div>

        <div class="demo-section">
            <h3>🧪 محاكاة الواتساب (تجربة مباشرة)</h3>
            <p style="color:#856404; font-size:14px;">اختبر البوت مباشرة من هنا</p>
            <div class="demo-input">
                <input type="text" id="msgInput" placeholder="اكتب رسالتك هنا..." onkeypress="if(event.key==='Enter') sendMsg()">
                <button onclick="sendMsg()">إرسال</button>
            </div>
            <div class="chat-box" id="chatBox">
                <div class="chat-msg bot">
                    <div class="bubble">أهلاً وسهلاً! أنا المساعد الذكي. كيف أقدر أساعدك؟ ✨</div>
                    <div class="meta">بوت</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>📋 الحجوزات القادمة</h2>
            {('''<table><thead><tr><th>العميل</th><th>الخدمة</th><th>التاريخ</th><th>الوقت</th><th>المدة</th><th>الحالة</th></tr></thead><tbody>''' +
              ''.join(
                  f"<tr><td>{a.customer_name or a.customer_phone}</td><td>{a.service_name}</td><td>{a.date}</td><td>{a.time}</td><td>{a.duration_minutes} د</td><td><span class='status {a.status}'>{'مؤكد' if a.status == 'confirmed' else 'ملغي'}</span></td></tr>"
                  for a in appointments
              ) + "</tbody></table>") if appointments else '<div class="empty">لا توجد حجوزات قادمة 📭</div>'}
        </div>

        <div class="card">
            <h2>💇 الخدمات والأسعار</h2>
            <div class="service-grid">
                {''.join(
                    f'<div class="service-item"><div class="name">{s["name"]}</div><div class="price">{s["price"]} ريال</div><div class="duration">⏱ {s["duration_minutes"]} دقيقة</div></div>'
                    for s in services
                )}
            </div>
        </div>
    </div>

    <script>
        async function sendMsg() {{
            const input = document.getElementById('msgInput');
            const msg = input.value.trim();
            if (!msg) return;
            const chatBox = document.getElementById('chatBox');
            chatBox.innerHTML += `<div class="chat-msg user"><div class="bubble">${{msg}}</div><div class="meta">أنت</div></div>`;
            input.value = '';
            chatBox.scrollTop = chatBox.scrollHeight;
            try {{
                const res = await fetch('/webhook/mock', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ phone: '+966500000000', message: msg }})
                }});
                setTimeout(async () => {{
                    const res2 = await fetch('/last-response');
                    const data2 = await res2.json();
                    chatBox.innerHTML += `<div class="chat-msg bot"><div class="bubble">${{data2.response}}</div><div class="meta">بوت</div></div>`;
                    chatBox.scrollTop = chatBox.scrollHeight;
                }}, 600);
            }} catch(e) {{
                chatBox.innerHTML += `<div class="chat-msg bot"><div class="bubble">⚠️ خطأ في الاتصال</div></div>`;
            }}
        }}
    </script>
</body>
</html>"""
        return HTMLResponse(content=html)
    finally:
        db.close()


@app.get("/api/appointments")
async def api_appointments():
    db = SessionLocal()
    try:
        appointments = get_all_upcoming_appointments(db)
        return [
            {
                "id": a.id,
                "customer": a.customer_name or a.customer_phone,
                "service": a.service_name,
                "date": a.date,
                "time": a.time,
                "status": a.status,
            }
            for a in appointments
        ]
    finally:
        db.close()


@app.get("/api/services")
async def api_services():
    return get_services()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port)
