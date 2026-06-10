import json
import os
from openai import OpenAI
from backend.config import settings


def _get_client():
    if settings.openai_api_key:
        return OpenAI(api_key=settings.openai_api_key)
    return None

SALON_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "salon_data")


def _load_json(filename: str) -> dict | list:
    path = os.path.join(SALON_DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _format_services() -> str:
    services = _load_json("services.json")
    lines = []
    for s in services:
        if s.get("available", True):
            lines.append(f"- {s['name']}: {s['price']} {s['currency']} ({s['duration_minutes']} دقيقة)")
    return "\n".join(lines)


def _format_business_info() -> str:
    info = _load_json("business_info.json")
    hours = "\n".join(f"  {day}: {time}" for day, time in info["work_hours"].items())
    return f"""اسم الصالون: {info['salon_name']}
العنوان: {info['address']}
الهاتف: {info['phone']}
أوقات العمل:
{hours}
طرق الدفع: {', '.join(info['payment_methods'])}"""


def _format_faq() -> str:
    faq = _load_json("faq.json")
    lines = []
    for item in faq:
        lines.append(f"س: {item['question']}\nج: {item['answer']}")
    return "\n---\n".join(lines)


def build_system_context() -> str:
    return f"""أنت مساعد ذكي لصالون تجميل. اسمك {settings.salon_name}.
تتحدث بالعامية السعودية (خليط من الفصحى والعامية).
ردودك قصيرة، طبيعية، ودية مع استخدام الإيموجي المناسب.

معلومات الصالون:
{_format_business_info()}

الخدمات والأسعار:
{_format_services()}

الأسئلة الشائعة:
{_format_faq()}

القواعد:
1. إذا سأل عن الخدمات، اعرض قائمة الخدمات بالأسعار والمدة
2. إذا سأل عن سعر خدمة معينة، اذكر السعر والمدة
3. إذا طلب حجز، ابدأ عملية الحجز خطوة بخطوة
4. إذا طلب إلغاء، اطلب تأكيد الإلغاء
5. إذا طلب تعديل، اسأل عن التعديل المطلوب
6. حافظ على هوية الصالون: أنيق، محترف، دافئ
7. لا تخرج عن سياق الصالون
8. كن مختصراً ولكن ودي
9. استخدم الضمير المؤنث (أنتِ، عليكِ) لأن العميلات نساء"""


def generate_response(message: str, conversation_state: dict | None = None) -> str:
    client = _get_client()
    if not client:
        return _fallback_response(message)

    system = build_system_context()

    messages = [{"role": "system", "content": system}]

    if conversation_state and conversation_state.get("history"):
        for h in conversation_state["history"][-6:]:
            messages.append(h)

    messages.append({"role": "user", "content": message})

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=300,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return _fallback_response(message)


def _fallback_response(message: str) -> str:
    msg = message.strip().lower()

    services_text = _format_services()

    if "سعر" in msg or "كم" in msg:
        for s in _load_json("services.json"):
            if s["name"] in message:
                return f"💰 سعر {s['name']}: {s['price']} {s['currency']}\nالمدة: {s['duration_minutes']} دقيقة\n{'-' if not s.get('requires_deposit') else 'يحتاج عربون: ' + str(s.get('deposit_amount', 0)) + ' ريال'}"
        return f"الأسعار حسب الخدمة:\n{services_text}\n\nأكتب لي اسم الخدمة عشان أعطيك السعر بالضبط ✨"

    if "خدمات" in msg or "ايش عندكم" in msg or "وش عندكم" in msg:
        return f"الخدمات المتوفرة:\n{services_text}\n\nأكتب اسم الخدمة اللي تهمك عشان التفاصيل 💫"

    if "دوام" in msg or "وقت" in msg or "متى" in msg:
        info = _load_json("business_info.json")
        hours = "\n".join(f"  {day}: {time}" for day, time in info["work_hours"].items())
        return f"أوقات العمل:\n{hours}\n\nالجمعة إجازة 🎉"

    if "موقع" in msg or "عنوان" in msg or "فين" in msg:
        info = _load_json("business_info.json")
        return f"📍 موقعنا: {info['address']}\nمواقف متوفرة أمام الصالون 🚗"

    if "حجز" in msg or "ابغى" in msg or "موعد" in msg:
        return "حلو! خلينا نبدأ الحجز خطوة بخطوة ✨\n\nأولاً: أي خدمة تبغين؟\n" + services_text

    if "إلغاء" in msg or "الغاء" in msg:
        return "لتأكيد إلغاء الموعد، أرسلي لي رقم الحجز أو اسم الخدمة وتاريخ الموعد ✖️"

    return "مرحباً بك في صالون glowy 💫\nأقدر أساعدك في:\n• استفسار عن الخدمات والأسعار\n• حجز موعد جديد\n• إلغاء أو تعديل موعد\n• تقييم الخدمة\n\nوش تبغى تسأل؟"
