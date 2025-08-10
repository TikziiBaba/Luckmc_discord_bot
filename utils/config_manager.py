import json
import os
import random
import string
from typing import Dict, Any


SUGGESTION_CONFIG_FILE = "suggestions_config.json"

def load_suggestion_config() -> Dict[str, Any]:
    """Öneri sistemi ayarlarını JSON dosyasından yükler."""
    if os.path.exists(SUGGESTION_CONFIG_FILE):
        with open(SUGGESTION_CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_suggestion_config(data: Dict[str, Any]):
    """Verilen öneri ayarlarını JSON dosyasına kaydeder."""
    with open(SUGGESTION_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)



COMPLAINT_CONFIG_FILE = "complaints_config.json"

def load_complaint_config() -> Dict[str, Any]:
    """Şikayet sistemi ayarlarını JSON dosyasından yükler."""
    if os.path.exists(COMPLAINT_CONFIG_FILE):
        with open(COMPLAINT_CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_complaint_config(data: Dict[str, Any]):
    """Verilen şikayet ayarlarını JSON dosyasına kaydeder."""
    with open(COMPLAINT_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)



STAFF_CONFIG_FILE = "staff_config.json"

def load_staff_config() -> Dict[str, Any]:
    """Yetkili alım sistemi ayarlarını JSON dosyasından yükler."""
    if os.path.exists(STAFF_CONFIG_FILE):
        with open(STAFF_CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_staff_config(data: Dict[str, Any]):
    """Verilen yetkili ayarlarını JSON dosyasına kaydeder."""
    with open(STAFF_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def generate_random_code(length: int = 8) -> str:
    """Belirtilen uzunlukta rastgele harf ve rakamlardan oluşan bir kod üretir."""
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))



APPLICATION_CONFIG_FILE = "application_config.json"

def load_application_config() -> dict:
    """Başvuru ticket sistemi ayarlarını JSON dosyasından yükler."""
    if os.path.exists(APPLICATION_CONFIG_FILE):
        with open(APPLICATION_CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_application_config(data: dict):
    """Verilen başvuru ayarlarını JSON dosyasına kaydeder."""
    with open(APPLICATION_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

WARNINGS_CONFIG_FILE = "warnings.json"

def load_warnings() -> dict:
    """Uyarı verilerini warnings.json dosyasından yükler."""
    if os.path.exists(WARNINGS_CONFIG_FILE):
        with open(WARNINGS_CONFIG_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {} 
    return {}

def save_warnings(data: dict):
    """Verilen uyarı verilerini warnings.json dosyasına kaydeder."""
    with open(WARNINGS_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

PROFILES_FILE = "profiles.json"

def load_profiles() -> dict:
    """Profil verilerini profiles.json dosyasından yükler."""
    if os.path.exists(PROFILES_FILE):
        with open(PROFILES_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_profiles(data: dict):
    """Verilen profil verilerini profiles.json dosyasına kaydeder."""
    with open(PROFILES_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)



EVENTS_FILE = "events.json"

def load_events() -> dict:
    """Etkinlik verilerini events.json dosyasından yükler."""
    if os.path.exists(EVENTS_FILE):
        with open(EVENTS_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_events(data: dict):
    """Verilen etkinlik verilerini events.json dosyasına kaydeder."""
    with open(EVENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


TEMP_VOICE_CONFIG_FILE = "temp_voice_config.json"

def load_temp_voice_config() -> dict:
    """Geçici ses odası ayarlarını JSON dosyasından yükler."""
    if os.path.exists(TEMP_VOICE_CONFIG_FILE):
        with open(TEMP_VOICE_CONFIG_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_temp_voice_config(data: dict):
    """Verilen geçici ses odası ayarlarını JSON dosyasına kaydeder."""
    with open(TEMP_VOICE_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)



CHAT_LOG_CONFIG_FILE = "chat_log_config.json"

def load_chat_log_config() -> dict:
    if os.path.exists(CHAT_LOG_CONFIG_FILE):
        with open(CHAT_LOG_CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_chat_log_config(data: dict):
    with open(CHAT_LOG_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)