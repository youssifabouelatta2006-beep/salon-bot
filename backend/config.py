from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_number: str = ""

    openai_api_key: str = ""

    google_credentials_path: str = ""

    salon_name: str = "Salon Glowy"
    salon_address: str = "شارع التحلية، الرياض"
    salon_phone: str = "+966500000000"
    salon_work_hours: str = "10:00-21:00"
    salon_work_days: str = "الإثنين-السبت"

    app_url: str = ""
    database_url: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
