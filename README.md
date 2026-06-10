# SalonBot 🧖‍♀️ — WhatsApp Automation for Salons

> نظام أتمتة واتساب كامل للصالونات وعيادات التجميل — ردود ذكية، إدارة حجوزات، تذكيرات، وتقييمات بدون تدخل بشري.

---

## 🌐 Deployment

- **URL:** https://salon-bot-mujz.onrender.com
- **Dashboard:** https://salon-bot-mujz.onrender.com/dashboard
- **Health:** https://salon-bot-mujz.onrender.com/health
- **Repo:** https://github.com/youssifabouelatta2006-beep/salon-bot
- **Platform:** Render.com (Free Tier — sleeps after 15min idle)
- **Cold Start:** ~5-10s wake-up time on first request

---

## ✨ Features

| Feature | Status |
|---------|--------|
| 🤖 AI-powered replies (OpenAI + RAG) | ✅ |
| 📋 Service catalog (12 services) | ✅ |
| 🗓️ Booking flow (select service → date → time) | ✅ |
| ❌ Cancel appointment | ✅ |
| ✏️ Modify appointment (→ human transfer) | ✅ |
| ⏰ Auto reminders (24h & 2h before) | ✅ |
| ⭐ Feedback collection after visit | ✅ |
| 📊 Dashboard with live chat simulator | ✅ |
| 👤 Human transfer button | ✅ |
| 📅 Google Calendar integration | ⚡ Optional |

---

## 🚀 How to Run Locally

```bash
cd whatsapp-salon-bot
./run.sh
# Opens at http://localhost:8000/dashboard
```

---

## 📸 Video Demo Script

See `VIDEO_DEMO_SCRIPT.md` — 8 scenes covering:
1. Intro
2. Customer inquiry (services, prices)
3. New booking flow
4. Auto reminder
5. Post-visit feedback
6. Cancel/modify
7. Dashboard
8. Closing

---

## 🏗️ Architecture

```
whatsapp-salon-bot/
├── backend/
│   ├── main.py              # FastAPI server + Dashboard UI
│   ├── config.py            # Environment config (pydantic)
│   ├── database.py          # SQLite (auto-creates data/)
│   ├── models.py            # Customer, Appointment, Feedback
│   ├── ai/
│   │   ├── intent_classifier.py  # OpenAI + rule-based fallback
│   │   └── rag_engine.py         # Context-aware responses
│   ├── booking/
│   │   ├── manager.py            # CRUD appointments
│   │   └── calendar.py           # Google Calendar (optional)
│   ├── whatsapp/
│   │   ├── webhook.py            # Conversation state machine
│   │   └── messages.py           # Twilio WhatsApp sender
│   └── reminders/
│       └── scheduler.py          # APScheduler (24h/2h/feedback)
├── salon_data/
│   ├── services.json       # 12 services with prices & durations
│   ├── faq.json            # 10 common Q&As
│   └── business_info.json  # Salon name, hours, address
├── VIDEO_DEMO_SCRIPT.md    # Demo recording script
├── Procfile                # Render start command
├── runtime.txt             # Python 3.11
└── requirements.txt        # Dependencies
```

---

## 📱 Twilio WhatsApp Setup

1. Sign up at https://twilio.com (free — ~$5 credit)
2. Go to **Messaging → Try it out → Send a WhatsApp message**
3. Scan QR code to link your WhatsApp
4. Set webhook URL:
   - URL: `https://salon-bot-mujz.onrender.com/webhook/twilio`
   - Method: `POST`
5. Set Environment Variables on Render:
   - `TWILIO_ACCOUNT_SID` = your Twilio SID
   - `TWILIO_AUTH_TOKEN` = your Twilio auth token
   - `TWILIO_WHATSAPP_NUMBER` = `+14155238886`

---

## 💬 Conversation Flow (Arabic)

1. **Greeting** → Welcome menu with options
2. **"ايش الخدمات"** → Lists all services with prices
3. **"كم سعر الهايلايت"** → Price + duration for specific service
4. **"ابغى احجز"** → Booking flow: service → date → time → confirmation
5. **"الغي موعدي"** → Shows upcoming bookings → selects one to cancel
6. **"تقييم"** → Asks for rating (⭐👍😐👎) or text comment
7. **"موظف"** → Transfers to human agent

---

## 💰 Running Costs (Estimate)

| Item | Cost |
|------|------|
| Render Free Tier | $0/month |
| Twilio WhatsApp | ~$0.005–0.08/conversation |
| OpenAI API (optional) | ~$2–5/month (GPT-4o-mini) |
| **Total** | **~$2–10/month** |

---

## 🔑 Credentials Saved in .env

```env
TWILIO_ACCOUNT_SID=      # From twilio.com
TWILIO_AUTH_TOKEN=       # From twilio.com
TWILIO_WHATSAPP_NUMBER=+14155238886  # Twilio sandbox number
OPENAI_API_KEY=          # Optional — from platform.openai.com
```

---

## 🧪 Testing (Production)

Dashboard with live chat simulator:
```
https://salon-bot-mujz.onrender.com/dashboard
```

Or use curl:
```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"message":"السلام عليكم"}' \
  https://salon-bot-mujz.onrender.com/webhook/mock

# Then fetch response:
curl https://salon-bot-mujz.onrender.com/last-response
```

---

## 📝 Notes

- Without `OPENAI_API_KEY`, the bot uses a rule-based fallback (still fully functional)
- SQLite is stored in `data/salon_bot.db` (ephemeral on Render — resets on restart)
- For production persistence, switch to PostgreSQL (Render offers free 1GB DB)
