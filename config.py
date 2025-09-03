import os
from dotenv import load_dotenv

load_dotenv()

# Токен бота
BOT_TOKEN = "8200341661:AAGHDRAgiuuZn326CezlBU3US6SsRlQHl2g"

# Настройки Google Sheets (заменили AmoCRM)
GOOGLE_SHEETS_CONFIG = {
    "enabled": True,  # Включить интеграцию
    "api_key": "AIzaSyDox5fdlVRh_tuwDrBEz4f0R-HnpqTWkb0",  # API ключ Google Sheets
    "spreadsheet_id": "1XLKAsk7VlxWd7vJiaLPYXCoUyhwobu5ohtgPtcBgaA0",  # ID таблицы
    "service_account_file": "service_account.json",  # Путь к JSON файлу сервис аккаунта
    "auto_create_records": True,  # Автоматически создавать записи
    "source": "Telegram Bot"  # Источник данных
}



# Состояния для FSM (Finite State Machine)
class States:
    WAITING_NAME = "waiting_name"
    WAITING_PHONE = "waiting_phone"
    WAITING_PRICE = "waiting_price"
    WAITING_SALARY_TYPE = "waiting_salary_type"
    WAITING_SALARY_VALUE = "waiting_salary_value"
    WAITING_IMPLANT_PRICE = "waiting_implant_price"
    WAITING_ACQUIRING = "waiting_acquiring"
    WAITING_DISCOUNT = "waiting_discount"

# Вопросы бота
QUESTIONS = {
    "start": "Привет! Это чат-бот Standfin от Павла Глизница 👋🏻\n\n🦷 Тут вы можете просчитать маржинальную прибыль по имплантации в вашей клинике!",
    "phone": "Чтобы начать, поделитесь пожалуйста своими контактами ☺️👇🏼",
    "price": "💰Супер! Теперь напишите цену единичной имплантации у вас в клинике (хирургический этап)",
    "salary_type": "👨🏻‍⚕️Выберите формулу зарплаты врача:\n\n1️⃣ Фиксированная сумма\n2️⃣ Процент от цены\n3️⃣ Процент за вычетом расходников",
    "salary_value": "💼 Введите значение зарплаты врача:",
    "implant_price": "🦷 По какой цене покупаете имплантат?",
    "acquiring": "💳 Сколько процентов отдаете за эквайринг?",
    "discount": "🎯 Делаете ли скидки?\n\n➡️Если да, напишите процент?\n➡️ Если нет, напишите «0»"
}

# Кнопки для выбора типа зарплаты
SALARY_TYPE_BUTTONS = [
    ["1️⃣ Фиксированная сумма", "2️⃣ Процент от цены"],
    ["3️⃣ Процент за вычетом расходников"]
]

# Кнопка для поделиться контактом
SHARE_CONTACT_BUTTON = [["📱 Поделиться контактом"]]

# Команды для AmoMarket оптимизации
AMOMARKET_COMMANDS = {
    "interest": "🎯 Пользователь проявил интерес к расчету маржи!",
    "contact_received": "📱 Контакт получен - создаем заявку!",
    "calculation_started": "🧮 Расчет маржи начат!",
    "calculation_completed": "✅ Расчет маржи завершен!"
}

# ID администраторов бота (добавьте свои Telegram ID)
ADMIN_IDS = [
    # Добавьте сюда ID администраторов
    # Например: 123456789, 987654321
]
