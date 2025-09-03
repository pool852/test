#!/usr/bin/env python3
"""
Оптимизированный Telegram бот для работы с 200+ пользователями
"""

import asyncio
import logging
import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, Optional
import aiofiles
# import aioredis  # Отключено для совместимости с Python 3.12
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, ConversationHandler, filters
)
from telegram.constants import ParseMode
from telegram.error import RetryAfter, TimedOut, NetworkError, Conflict

from config import BOT_TOKEN, States, QUESTIONS, SALARY_TYPE_BUTTONS, AMOMARKET_COMMANDS, GOOGLE_SHEETS_CONFIG, ADMIN_IDS
from calculator import MarginCalculator
from database import UserDatabase
from validators import DataValidator
from google_sheets_integration import GoogleSheetsIntegration

# Настройка логирования для высокой нагрузки
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot_high_load.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Глобальные переменные для оптимизации
user_sessions: Dict[int, Dict[str, Any]] = {}
session_locks: Dict[int, asyncio.Lock] = {}
redis_client = None
google_sheets = None

class HighLoadMarginBot:
    """Оптимизированный бот для высокой нагрузки"""
    
    def __init__(self):
        self.application = None
        self.db = UserDatabase()
        self.executor = ThreadPoolExecutor(max_workers=10)  # Оптимальное количество потоков
        self.rate_limit_cache = {}
        
    async def init_redis(self):
        """Инициализация Redis для кэширования (отключено)"""
        global redis_client
        redis_client = None
        logger.info("ℹ️ Redis отключен для совместимости с Python 3.12")
    

    
    async def init_google_sheets(self):
        """Инициализация Google Sheets"""
        global google_sheets
        if GOOGLE_SHEETS_CONFIG["enabled"]:
            try:
                google_sheets = GoogleSheetsIntegration(
                    api_key=GOOGLE_SHEETS_CONFIG["api_key"],
                    spreadsheet_id=GOOGLE_SHEETS_CONFIG["spreadsheet_id"],
                    service_account_file=GOOGLE_SHEETS_CONFIG.get("service_account_file")
                )
                
                # Тестируем подключение
                if google_sheets.test_connection():
                    logger.info("✅ Google Sheets интеграция инициализирована")
                    logger.info(f"📊 Таблица ID: {GOOGLE_SHEETS_CONFIG['spreadsheet_id']}")
                    logger.info(f"🔒 Автоматические записи: {'Включены' if GOOGLE_SHEETS_CONFIG.get('auto_create_records', False) else 'Отключены'}")
                    
                    # Настраиваем заголовки
                    google_sheets.setup_headers()
                else:
                    logger.error("❌ Не удалось подключиться к Google Sheets")
                    google_sheets = None
            except Exception as e:
                logger.error(f"❌ Ошибка инициализации Google Sheets: {e}")
                google_sheets = None
        else:
            logger.info("ℹ️ Google Sheets интеграция отключена")
    
    async def rate_limit_check(self, user_id: int) -> bool:
        """Упрощенная проверка rate limit для быстрой работы"""
        # Простая проверка без Redis для ускорения
        current_time = time.time()
        key = f"rate_limit:{user_id}"
        
        if key not in self.rate_limit_cache:
            self.rate_limit_cache[key] = []
        
        # Очищаем старые записи (старше 60 секунд)
        self.rate_limit_cache[key] = [
            timestamp for timestamp in self.rate_limit_cache[key] 
            if current_time - timestamp < 60
        ]
        
        # Проверяем количество запросов
        if len(self.rate_limit_cache[key]) >= 30:
            return False
        
        # Добавляем текущий запрос
        self.rate_limit_cache[key].append(current_time)
        return True
    
    def create_contact_keyboard(self):
        """Создание клавиатуры с кнопкой поделиться контактом"""
        keyboard = [
            [KeyboardButton("📱 Поделиться контактом", request_contact=True)]
        ]
        return ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    
    async def get_user_session(self, user_id: int) -> Dict[str, Any]:
        """Получение сессии пользователя с блокировкой"""
        if user_id not in session_locks:
            session_locks[user_id] = asyncio.Lock()
        
        async with session_locks[user_id]:
            if user_id not in user_sessions:
                user_sessions[user_id] = {
                    'state': None,
                    'data': {},
                    'last_activity': time.time()
                }
            return user_sessions[user_id]
    
    async def update_user_session(self, user_id: int, **kwargs):
        """Обновление сессии пользователя"""
        session = await self.get_user_session(user_id)
        
        # Если передается data, обновляем его правильно
        if 'data' in kwargs:
            session['data'].update(kwargs['data'])
        else:
            # Для других полей обновляем напрямую
            session.update(kwargs)
        
        session['last_activity'] = time.time()
    
    async def reset_user_session(self, user_id: int):
        """Сброс сессии пользователя"""
        if user_id in user_sessions:
            del user_sessions[user_id]
        if user_id in session_locks:
            del session_locks[user_id]
        logger.info(f"🔄 Сессия пользователя {user_id} сброшена")
    
    async def cleanup_inactive_sessions(self):
        """Очистка неактивных сессий"""
        current_time = time.time()
        inactive_timeout = 3600  # 1 час
        
        to_remove = []
        for user_id, session in user_sessions.items():
            if current_time - session['last_activity'] > inactive_timeout:
                to_remove.append(user_id)
        
        for user_id in to_remove:
            del user_sessions[user_id]
            if user_id in session_locks:
                del session_locks[user_id]
        
        if to_remove:
            logger.info(f"🧹 Очищено {len(to_remove)} неактивных сессий")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка команды /start - ВСЕГДА начинаем с начала"""
        user_id = update.effective_user.id
        
        # КАРДИНАЛЬНОЕ РЕШЕНИЕ: Полный сброс состояния при любой команде /start
        await self.reset_user_session(user_id)
        
        # Принудительно завершаем текущий ConversationHandler
        if context.user_data:
            context.user_data.clear()
        
        logger.info(f"🔄 КАРДИНАЛЬНЫЙ СБРОС: Пользователь {user_id} принудительно начал новый расчет")
        
        # Быстрая проверка rate limit
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text(
                "⚠️ Слишком много запросов. Попробуйте через минуту."
            )
            return ConversationHandler.END
        
        # Ограничение на повторное использование отключено
        # Пользователи могут использовать бота неограниченное количество раз
        logger.info(f"🔄 Пользователь {user_id} начал новый расчет")
        
        # Получаем имя пользователя из профиля Telegram
        user = update.effective_user
        first_name = user.first_name or "Пользователь"
        last_name = user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()
        
        # Очистка старых данных и сохранение имени
        await self.update_user_session(user_id, state=States.WAITING_PHONE, data={'name': full_name})
        
        # Создание пользователя в БД асинхронно
        asyncio.create_task(self._create_user_async(user_id, full_name))
        
        # Показываем клавиатуру с кнопкой поделиться контактом
        contact_keyboard = self.create_contact_keyboard()
        await update.message.reply_text(QUESTIONS["start"])
        await update.message.reply_text(QUESTIONS["phone"], reply_markup=contact_keyboard)
        
        # Логируем важное событие для AmoMarket (без видимого сообщения)
        logger.info(f"🧮 AmoMarket: Расчет маржи начат пользователем {user_id} - {full_name}")
        
        # Устанавливаем состояние пользователя для ConversationHandler
        await self.update_user_session(user_id, state=States.WAITING_PHONE)
        
        return States.WAITING_PHONE
    

    
    async def _create_user_async(self, user_id: int, name: str):
        """Асинхронное создание пользователя"""
        try:
            # Временные данные для создания пользователя
            temp_data = {
                'name': name,
                'phone': 'В процессе'
            }
            self.db.create_user(str(user_id), temp_data['name'], temp_data['phone'])
        except Exception as e:
            logger.error(f"Ошибка создания пользователя {user_id}: {e}")
    
    async def handle_phone(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка телефона"""
        user_id = update.effective_user.id
        phone = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Быстрая валидация без отдельного потока
        is_valid, message = DataValidator.validate_phone(phone)
        
        if not is_valid:
            await update.message.reply_text(
                f"❌ {message}\n\nПопробуйте еще раз или используйте кнопку 'Поделиться контактом':",
                reply_markup=self.create_contact_keyboard()
            )
            return States.WAITING_PHONE
        
        formatted_phone = DataValidator.format_phone(phone)
        await self.update_user_session(user_id, data={'phone': formatted_phone})
        
        # Ограничение на повторное использование отключено
        logger.info(f"📱 Пользователь {user_id} ввел телефон: {formatted_phone}")
        
        # Обновление БД асинхронно
        asyncio.create_task(self._update_user_async(user_id, 'phone', formatted_phone))
        
        # Логируем важное событие для AmoMarket (без видимого сообщения)
        logger.info(f"📱 AmoMarket: Контакт получен от пользователя {user_id} - {formatted_phone}")
        
        # Проверяем, есть ли уже имя в сессии
        session = await self.get_user_session(user_id)
        if not session.get('data', {}).get('name') or session['data']['name'] == 'Пользователь':
            # Если имени нет или оно дефолтное, просим ввести
            await update.message.reply_text("📝 Теперь введите, пожалуйста, ваше имя:")
            # Обновляем состояние в сессии
            await self.update_user_session(user_id, state=States.WAITING_NAME)
            return States.WAITING_NAME
        else:
            # Если имя есть, переходим к цене
            await update.message.reply_text(QUESTIONS["price"])
            # Обновляем состояние в сессии
            await self.update_user_session(user_id, state=States.WAITING_PRICE)
            return States.WAITING_PRICE
    
    async def handle_contact(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка поделиться контактом"""
        user_id = update.effective_user.id
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Получаем контакт из сообщения
        contact = update.message.contact
        
        if not contact or not contact.phone_number:
            await update.message.reply_text(
                "❌ Не удалось получить номер телефона. Попробуйте еще раз или введите номер вручную:",
                reply_markup=self.create_contact_keyboard()
            )
            return States.WAITING_PHONE
        
        # Форматируем номер телефона
        formatted_phone = DataValidator.format_phone(contact.phone_number)
        
        # Ограничение на повторное использование отключено
        logger.info(f"📱 Пользователь {user_id} поделился контактом: {formatted_phone}")
        
        # Получаем имя из контакта, если доступно
        contact_name = contact.first_name or ""
        if contact.last_name:
            contact_name = f"{contact.first_name} {contact.last_name}".strip()
        
        # Если имя из контакта доступно, обновляем его в сессии
        if contact_name:
            await self.update_user_session(user_id, data={'phone': formatted_phone, 'name': contact_name})
            # Обновляем имя в БД асинхронно
            asyncio.create_task(self._update_user_async(user_id, 'name', contact_name))
        else:
            await self.update_user_session(user_id, data={'phone': formatted_phone})
        
        # Обновление БД асинхронно
        asyncio.create_task(self._update_user_async(user_id, 'phone', formatted_phone))
        
        # Убираем клавиатуру
        await update.message.reply_text(
            f"✅ Спасибо! {formatted_phone}",
            reply_markup=ReplyKeyboardRemove()
        )
        
        # Логируем важное событие для AmoMarket (без видимого сообщения)
        logger.info(f"📱 AmoMarket: Контакт получен от пользователя {user_id} - {formatted_phone}")
        
        # Создаем автоматическую запись в Google Sheets при получении контакта
        if google_sheets and GOOGLE_SHEETS_CONFIG.get("auto_create_records", False):
            user_data_for_record = {
                'name': contact_name or session.get('data', {}).get('name', 'Пользователь'),
                'phone': formatted_phone
            }
            asyncio.create_task(self._create_google_sheets_record_async(user_data_for_record, "contact_received", user_id))
        
        # Проверяем, есть ли уже имя в сессии
        session = await self.get_user_session(user_id)
        if not session.get('data', {}).get('name') or session['data']['name'] == 'Пользователь':
            # Если имени нет или оно дефолтное, просим ввести
            await update.message.reply_text("📝 Теперь введите, пожалуйста, ваше имя:")
            # Обновляем состояние в сессии
            await self.update_user_session(user_id, state=States.WAITING_NAME)
            return States.WAITING_NAME
        else:
            # Если имя есть, переходим к цене
            await update.message.reply_text(QUESTIONS["price"])
            # Обновляем состояние в сессии
            await self.update_user_session(user_id, state=States.WAITING_PRICE)
            return States.WAITING_PRICE
    
    async def handle_name_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка ввода имени после телефона"""
        user_id = update.effective_user.id
        name = update.message.text.strip()
        
        # Проверка rate limit
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Быстрая валидация имени
        is_valid, message = DataValidator.validate_name(name)
        
        if not is_valid:
            await update.message.reply_text(f"❌ {message}\n\nПопробуйте еще раз:")
            return States.WAITING_NAME
        
        # Сохранение имени в сессии
        await self.update_user_session(user_id, data={'name': name})
        
        # Обновление имени в БД асинхронно
        asyncio.create_task(self._update_user_async(user_id, 'name', name))
        
        await update.message.reply_text(f"✅ Спасибо, {name}! Теперь переходим к расчету.")
        await update.message.reply_text(QUESTIONS["price"])
        # Обновляем состояние в сессии
        await self.update_user_session(user_id, state=States.WAITING_PRICE)
        return States.WAITING_PRICE
    
    async def _update_user_async(self, user_id: int, field: str, value: str):
        """Асинхронное обновление пользователя"""
        try:
            self.db.update_user_data(str(user_id), field, value)
        except Exception as e:
            logger.error(f"Ошибка обновления пользователя {user_id}: {e}")
    
    async def handle_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка цены"""
        user_id = update.effective_user.id
        price = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Быстрая валидация цены
        is_valid, message = DataValidator.validate_price(price)
        
        if not is_valid:
            await update.message.reply_text(f"❌ {message}\n\nПопробуйте еще раз:")
            return States.WAITING_PRICE
        
        price_value = float(price.replace(',', '.').replace(' ', ''))
        await self.update_user_session(user_id, data={'price': price_value})
        
        # Создаем клавиатуру для выбора типа зарплаты
        keyboard = ReplyKeyboardMarkup(SALARY_TYPE_BUTTONS, one_time_keyboard=True, resize_keyboard=True)
        await update.message.reply_text(QUESTIONS["salary_type"], reply_markup=keyboard)
        # Обновляем состояние в сессии
        await self.update_user_session(user_id, state=States.WAITING_SALARY_TYPE)
        return States.WAITING_SALARY_TYPE
    
    async def handle_salary_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка типа зарплаты"""
        user_id = update.effective_user.id
        choice = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Определяем тип зарплаты
        salary_type_map = {
            "1️⃣ Фиксированная сумма": "fixed",
            "2️⃣ Процент от цены": "percentage",
            "3️⃣ Процент за вычетом расходников": "percentage_minus_consumables"
        }
        
        salary_type = salary_type_map.get(choice)
        if not salary_type:
            await update.message.reply_text(
                "❌ Неверный выбор. Выберите один из вариантов:",
                reply_markup=ReplyKeyboardMarkup(SALARY_TYPE_BUTTONS, one_time_keyboard=True, resize_keyboard=True)
            )
            return States.WAITING_SALARY_TYPE
        
        await self.update_user_session(user_id, data={'salary_type': salary_type})
        
        salary_type_names = {
            "fixed": "Фиксированная сумма",
            "percentage": "Процент от цены",
            "percentage_minus_consumables": "Процент за вычетом расходников"
        }
        
        await update.message.reply_text(
            f"✅ Выбрано: {salary_type_names[salary_type]}",
            reply_markup=ReplyKeyboardRemove()
        )
        await update.message.reply_text(QUESTIONS["salary_value"])
        # Обновляем состояние в сессии
        await self.update_user_session(user_id, state=States.WAITING_SALARY_VALUE)
        return States.WAITING_SALARY_VALUE
    
    async def handle_salary_value(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка значения зарплаты"""
        user_id = update.effective_user.id
        value = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        session = await self.get_user_session(user_id)
        salary_type = session['data'].get('salary_type', 'fixed')
        
        # Быстрая валидация зарплаты
        is_valid, message = DataValidator.validate_salary_value(value, salary_type)
        
        if not is_valid:
            await update.message.reply_text(f"❌ {message}\n\nПопробуйте еще раз:")
            return States.WAITING_SALARY_VALUE
        
        salary_value = float(value.replace(',', '.').replace(' ', ''))
        await self.update_user_session(user_id, data={'salary_value': salary_value})
        
        await update.message.reply_text(QUESTIONS["implant_price"])
        # Обновляем состояние в сессии
        await self.update_user_session(user_id, state=States.WAITING_IMPLANT_PRICE)
        return States.WAITING_IMPLANT_PRICE
    
    async def handle_implant_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка цены имплантата"""
        user_id = update.effective_user.id
        price = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Быстрая валидация цены имплантата
        is_valid, message = DataValidator.validate_implant_price(price)
        
        if not is_valid:
            await update.message.reply_text(f"❌ {message}\n\nПопробуйте еще раз:")
            return States.WAITING_IMPLANT_PRICE
        
        implant_price = float(price.replace(',', '.').replace(' ', ''))
        await self.update_user_session(user_id, data={'implant_price': implant_price})
        
        await update.message.reply_text(QUESTIONS["acquiring"])
        # Обновляем состояние в сессии
        await self.update_user_session(user_id, state=States.WAITING_ACQUIRING)
        return States.WAITING_ACQUIRING
    
    async def handle_acquiring(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка процента эквайринга"""
        user_id = update.effective_user.id
        percent = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Быстрая валидация процента
        is_valid, message = DataValidator.validate_percentage(percent)
        
        if not is_valid:
            await update.message.reply_text(f"❌ {message}\n\nПопробуйте еще раз:")
            return States.WAITING_ACQUIRING
        
        acquiring_percent = float(percent.replace(',', '.').replace(' ', ''))
        await self.update_user_session(user_id, data={'acquiring_percent': acquiring_percent})
        
        await update.message.reply_text(QUESTIONS["discount"])
        # Обновляем состояние в сессии
        await self.update_user_session(user_id, state=States.WAITING_DISCOUNT)
        return States.WAITING_DISCOUNT
    
    async def handle_discount(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Обработка скидки и финальный расчет"""
        user_id = update.effective_user.id
        discount = update.message.text.strip()
        
        if not await self.rate_limit_check(user_id):
            await update.message.reply_text("⚠️ Слишком много запросов.")
            return ConversationHandler.END
        
        # Быстрая валидация процента скидки
        is_valid, message = DataValidator.validate_percentage(discount)
        
        if not is_valid:
            await update.message.reply_text(f"❌ {message}\n\nПопробуйте еще раз:")
            return States.WAITING_DISCOUNT
        
        discount_percent = float(discount.replace(',', '.').replace(' ', ''))
        session = await self.get_user_session(user_id)
        
        # Собираем все данные
        calculation_data = {
            **session['data'],
            'discount_percent': discount_percent
        }
        
        try:
            # Проверяем наличие всех необходимых данных
            required_fields = ['price', 'salary_type', 'salary_value', 'implant_price', 'acquiring_percent', 'discount_percent']
            missing_fields = [field for field in required_fields if field not in calculation_data]
            
            # Отладочная информация
            logger.info(f"Данные для расчета: {calculation_data}")
            logger.info(f"Требуемые поля: {required_fields}")
            logger.info(f"Отсутствующие поля: {missing_fields}")
            
            if missing_fields:
                logger.error(f"Отсутствуют поля: {missing_fields}")
                await update.message.reply_text(
                    f"❌ Ошибка: не все данные заполнены.\nОтсутствуют: {', '.join(missing_fields)}\nНачните заново с /start"
                )
                return ConversationHandler.END
            
            # Расчет в отдельном потоке с правильными параметрами
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor, 
                MarginCalculator.format_result,
                calculation_data['price'],
                calculation_data['discount_percent'],
                calculation_data['salary_type'],
                calculation_data['salary_value'],
                calculation_data['implant_price'],
                calculation_data['acquiring_percent']
            )
            
            # Сохранение результата асинхронно (с перезаписью)
            asyncio.create_task(self._save_calculation_async(user_id, calculation_data, result))
            
            # Google Sheets интеграция уже выполнена при получении контакта
            
            await update.message.reply_text(result, parse_mode=ParseMode.MARKDOWN)
            
            # Логируем важное событие для AmoMarket (без видимого сообщения)
            logger.info(f"✅ AmoMarket: Расчет маржи завершен пользователем {user_id}")
            
            # Ждем 3 секунды, затем отправляем сообщение с нормами маржи
            await asyncio.sleep(3)
            
            final_message = """📋Норма маржинальной прибыли для стоматологии: 50-55%

Именно такое значение позволяет клинике покупать рекламу, покрывать административные расходы и платить собственнику дивиденды. 

Чтобы клиника была прибыльная, эту норму надо заложить в стоимость всех услуг, а значит правильно просчитать прайс по каждой позиции 🦷

Именно это мы помогаем делать в сервисе Standfin. 

Хотите собрать прибыльный прайс для своей стоматологии? Оставляйте заявку на тестовый период на нашем сайте: https://clck.ru/3Nu3Mp ➡️"""
            
            await update.message.reply_text(final_message)
            
            # Очистка сессии
            await self.update_user_session(user_id, state=None, data={})
            
        except Exception as e:
            logger.error(f"Ошибка расчета для пользователя {user_id}: {e}")
            await update.message.reply_text(
                "❌ Произошла ошибка при расчете. Попробуйте еще раз с /start"
            )
        
        return ConversationHandler.END
    
    async def handle_any_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка любых текстовых сообщений на основе состояния пользователя"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        current_state = session.get('state')
        
        # Маршрутизируем сообщение в зависимости от состояния
        if current_state == States.WAITING_NAME:
            return await self.handle_name_input(update, context)
        elif current_state == States.WAITING_PHONE:
            return await self.handle_phone(update, context)
        elif current_state == States.WAITING_PRICE:
            return await self.handle_price(update, context)
        elif current_state == States.WAITING_SALARY_TYPE:
            return await self.handle_salary_type(update, context)
        elif current_state == States.WAITING_SALARY_VALUE:
            return await self.handle_salary_value(update, context)
        elif current_state == States.WAITING_IMPLANT_PRICE:
            return await self.handle_implant_price(update, context)
        elif current_state == States.WAITING_ACQUIRING:
            return await self.handle_acquiring(update, context)
        elif current_state == States.WAITING_DISCOUNT:
            return await self.handle_discount(update, context)
        else:
            # Если состояние неизвестно, предлагаем начать заново
            await update.message.reply_text("Для начала расчета используйте /start")
            return ConversationHandler.END
    
    async def _save_calculation_async(self, user_id: int, data: Dict[str, Any], result: str):
        """Асинхронное сохранение расчета (с перезаписью)"""
        try:
            # Используем новый метод для перезаписи
            self.db.update_user_calculation(str(user_id), data, result)
        except Exception as e:
            logger.error(f"Ошибка сохранения расчета для {user_id}: {e}")
    

    
    async def _create_google_sheets_record_async(self, data: Dict[str, Any], event_type: str, user_id: int = None):
        """Асинхронное создание записи в Google Sheets"""
        try:
            # Выполняем синхронный вызов в отдельном потоке
            loop = asyncio.get_event_loop()
            success = await loop.run_in_executor(
                self.executor, google_sheets.add_contact_record, data, event_type, user_id
            )
            if success:
                logger.info(f"✅ Запись создана в Google Sheets для пользователя {data.get('phone')}")
            else:
                logger.warning(f"⚠️ Ошибка создания записи в Google Sheets для пользователя {data.get('phone')}")
        except Exception as e:
            logger.error(f"Ошибка Google Sheets для записи: {e}")
    
    async def _create_google_sheets_calculation_async(self, data: Dict[str, Any], result: str, user_id: int):
        """Асинхронное создание записи о расчете в Google Sheets"""
        try:
            # Просто добавляем запись (только одна попытка)
            loop = asyncio.get_event_loop()
            success = await loop.run_in_executor(
                self.executor, google_sheets.add_calculation_record, data, result, user_id
            )
            if success:
                logger.info(f"✅ Запись пользователя {user_id} добавлена в Google Sheets")
            else:
                logger.warning(f"⚠️ Ошибка добавления записи пользователя {user_id} в Google Sheets")
        except Exception as e:
            logger.error(f"Ошибка Google Sheets для расчета пользователя {user_id}: {e}")
    

    
    async def interest_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда для показа интереса к AmoMarket"""
        user_id = update.effective_user.id
        
        # Отправляем сообщение о интересе (видимое для AmoMarket)
        await update.message.reply_text(AMOMARKET_COMMANDS["interest"])
        
        # Логируем для AmoMarket
        logger.info(f"🎯 Пользователь {user_id} проявил интерес к расчету маржи")
        
        # Если пользователь в процессе диалога, продолжаем
        session = await self.get_user_session(user_id)
        if session.get('state'):
            return session['state']
        else:
            await update.message.reply_text("Для начала расчета используйте /start")
            return ConversationHandler.END
    
    async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Отмена операции"""
        user_id = update.effective_user.id
        await self.reset_user_session(user_id)
        
        await update.message.reply_text(
            "❌ Операция отменена. Для начала используйте /start",
            reply_markup=ReplyKeyboardRemove()
        )
        return ConversationHandler.END
    
    def is_admin(self, user_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        return user_id in ADMIN_IDS
    
    async def can_user_use_service_with_sheets_check(self, user_id: int, phone: str = None) -> bool:
        """
        Проверка возможности использования сервиса с учетом Google Sheets
        
        Args:
            user_id: ID пользователя
            phone: Номер телефона (если известен)
        
        Returns:
            True если пользователь может использовать сервис
        """
        # Сначала проверяем локальную базу
        if not self.db.can_user_use_service(str(user_id), max_attempts=1):
            # Если пользователь уже использовал сервис локально, проверяем Google Sheets
            if phone and google_sheets:
                # Если пользователя нет в Google Sheets, значит его запись была удалена
                # и он может использовать сервис повторно
                if not google_sheets.check_user_exists_in_sheets(phone):
                    logger.info(f"🔄 Пользователь {user_id} ({phone}) не найден в Google Sheets - разрешаем повторное использование")
                    # Сбрасываем пользователя локально
                    self.db.reset_user_usage(str(user_id))
                    return True
            return False
        
        return True
    
    async def admin_reset_user_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда администратора для сброса пользователя"""
        user_id = update.effective_user.id
        
        # Проверяем права администратора
        if not self.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав для выполнения этой команды")
            return
        
        # Получаем аргументы команды
        if not context.args:
            await update.message.reply_text(
                "📋 Использование команды:\n"
                "/reset_user <номер_телефона>\n"
                "Пример: /reset_user +7 999 123-45-67"
            )
            return
        
        phone = " ".join(context.args)
        
        # Валидируем номер телефона
        is_valid, message = DataValidator.validate_phone(phone)
        if not is_valid:
            await update.message.reply_text(f"❌ {message}")
            return
        
        # Форматируем номер
        formatted_phone = DataValidator.format_phone(phone)
        
        # Ищем пользователя по номеру телефона
        user_data = self.db.get_user_by_phone(formatted_phone)
        if not user_data:
            await update.message.reply_text(f"❌ Пользователь с номером {formatted_phone} не найден")
            return
        
        # Сбрасываем пользователя
        success = self.db.reset_user_by_phone(formatted_phone)
        if success:
            await update.message.reply_text(
                f"✅ Пользователь {user_data.get('name', 'Неизвестно')} ({formatted_phone}) сброшен\n"
                f"🔄 Теперь он может использовать сервис повторно"
            )
            logger.info(f"🔧 Администратор {user_id} сбросил пользователя {formatted_phone}")
        else:
            await update.message.reply_text("❌ Ошибка при сбросе пользователя")
    
    async def admin_list_users_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда администратора для просмотра пользователей"""
        user_id = update.effective_user.id
        
        # Проверяем права администратора
        if not self.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав для выполнения этой команды")
            return
        
        # Получаем всех пользователей
        users = self.db.users
        
        if not users:
            await update.message.reply_text("📋 Пользователи не найдены")
            return
        
        # Формируем список пользователей
        user_list = "📋 **Список пользователей:**\n\n"
        
        for user_id_db, user_data in users.items():
            name = user_data.get('name', 'Неизвестно')
            phone = user_data.get('phone', 'Не указан')
            usage_count = user_data.get('usage_count', 0)
            calculations_count = len(user_data.get('calculations', []))
            
            user_list += f"👤 **{name}**\n"
            user_list += f"📱 {phone}\n"
            user_list += f"🔢 Использований: {usage_count}\n"
            user_list += f"📊 Расчетов: {calculations_count}\n"
            user_list += f"🆔 ID: {user_id_db}\n\n"
        
        # Разбиваем на части, если сообщение слишком длинное
        if len(user_list) > 4000:
            # Отправляем по частям
            parts = [user_list[i:i+4000] for i in range(0, len(user_list), 4000)]
            for part in parts:
                await update.message.reply_text(part, parse_mode=ParseMode.MARKDOWN)
        else:
            await update.message.reply_text(user_list, parse_mode=ParseMode.MARKDOWN)
    
    async def admin_help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Справка по административным командам"""
        user_id = update.effective_user.id
        
        # Проверяем права администратора
        if not self.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав для выполнения этой команды")
            return
        
        help_text = """🔧 **Административные команды:**

/reset_user <номер_телефона> - Сбросить пользователя для повторного использования
/remove_from_sheets <номер_телефона> - Удалить пользователя из Google Sheets
/list_users - Показать всех пользователей
/admin_help - Показать эту справку

**Примеры:**
/reset_user +7 999 123-45-67
/remove_from_sheets +7 999 123-45-67

**Примечание:** После сброса или удаления пользователь сможет использовать бота повторно."""
        
        await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)
    
    async def admin_remove_from_sheets_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда администратора для удаления пользователя из Google Sheets"""
        user_id = update.effective_user.id
        
        # Проверяем права администратора
        if not self.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав для выполнения этой команды")
            return
        
        # Получаем аргументы команды
        if not context.args:
            await update.message.reply_text(
                "📋 Использование команды:\n"
                "/remove_from_sheets <номер_телефона>\n"
                "Пример: /remove_from_sheets +7 999 123-45-67"
            )
            return
        
        phone = " ".join(context.args)
        
        # Валидируем номер телефона
        is_valid, message = DataValidator.validate_phone(phone)
        if not is_valid:
            await update.message.reply_text(f"❌ {message}")
            return
        
        # Форматируем номер
        formatted_phone = DataValidator.format_phone(phone)
        
        # Проверяем, есть ли пользователь в Google Sheets
        if not google_sheets:
            await update.message.reply_text("❌ Google Sheets интеграция недоступна")
            return
        
        # Удаляем пользователя из Google Sheets
        success = google_sheets.remove_user_from_sheets(formatted_phone)
        if success:
            await update.message.reply_text(
                f"✅ Пользователь с номером {formatted_phone} удален из Google Sheets\n"
                f"🔄 Теперь он может использовать сервис повторно"
            )
            logger.info(f"🔧 Администратор {user_id} удалил пользователя {formatted_phone} из Google Sheets")
        else:
            await update.message.reply_text(f"❌ Пользователь с номером {formatted_phone} не найден в Google Sheets")
    

    
    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработка ошибок"""
        logger.error(f"Ошибка: {context.error}")
        
        if isinstance(context.error, RetryAfter):
            logger.warning(f"Rate limit: {context.error.retry_after}")
        elif isinstance(context.error, TimedOut):
            logger.warning("Timeout error")
        elif isinstance(context.error, NetworkError):
            logger.warning("Network error")
        elif isinstance(context.error, Conflict):
            logger.error("❌ Обнаружен конфликт: запущено несколько экземпляров бота!")
            logger.error("🛑 Остановите все экземпляры и запустите только один")
            # Останавливаем бота при конфликте
            await self.application.stop()
            await self.application.shutdown()
            exit(1)
    
    def setup_handlers(self):
        """Настройка обработчиков"""
        conv_handler = ConversationHandler(
            entry_points=[],  # Пустые entry_points - все обрабатывается глобально
            states={
                States.WAITING_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_name_input)],
                States.WAITING_PHONE: [
                    MessageHandler(filters.CONTACT, self.handle_contact),
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_phone)
                ],
                States.WAITING_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_price)],
                States.WAITING_SALARY_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_salary_type)],
                States.WAITING_SALARY_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_salary_value)],
                States.WAITING_IMPLANT_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_implant_price)],
                States.WAITING_ACQUIRING: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_acquiring)],
                States.WAITING_DISCOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_discount)],
            },
            fallbacks=[CommandHandler('cancel', self.cancel_command)]
        )
        
        # КАРДИНАЛЬНОЕ РЕШЕНИЕ: Глобальные обработчики с высшим приоритетом
        # Эти обработчики будут перехватывать сообщения в любом состоянии
        self.application.add_handler(CommandHandler('start', self.start_command), group=1)
        self.application.add_handler(MessageHandler(filters.CONTACT, self.handle_contact), group=1)
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_any_text), group=1)
        
        # Добавляем команду для AmoMarket
        self.application.add_handler(CommandHandler('interest', self.interest_command))
        
        # Добавляем административные команды
        self.application.add_handler(CommandHandler('reset_user', self.admin_reset_user_command))
        self.application.add_handler(CommandHandler('remove_from_sheets', self.admin_remove_from_sheets_command))
        self.application.add_handler(CommandHandler('list_users', self.admin_list_users_command))
        self.application.add_handler(CommandHandler('admin_help', self.admin_help_command))
        
        # ConversationHandler с более низким приоритетом
        self.application.add_handler(conv_handler, group=2)
        self.application.add_error_handler(self.error_handler)
    
    async def periodic_cleanup(self):
        """Периодическая очистка неактивных сессий"""
        while True:
            await asyncio.sleep(300)  # Каждые 5 минут
            await self.cleanup_inactive_sessions()
    
    async def run(self):
        """Запуск бота"""
        logger.info("🚀 Запуск оптимизированного бота для высокой нагрузки...")
        
        # Инициализация
        await self.init_redis()  # Redis отключен, но метод остается для совместимости
        await self.init_google_sheets()
        
        # Создание приложения с оптимизированными настройками
        self.application = Application.builder().token(BOT_TOKEN).build()
        
        # Настройка обработчиков
        self.setup_handlers()
        
        # Запуск периодической очистки
        asyncio.create_task(self.periodic_cleanup())
        
        logger.info("✅ Бот готов к работе с высокой нагрузкой!")
        logger.info("📊 Ожидаемая производительность: 200+ одновременных пользователей")
        
        # Запуск бота
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        
        try:
            # Держим бота запущенным
            await asyncio.Event().wait()
        except KeyboardInterrupt:
            logger.info("🛑 Получен сигнал остановки...")
        finally:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()

async def main():
    """Главная функция"""
    bot = HighLoadMarginBot()
    await bot.run()

if __name__ == '__main__':
    asyncio.run(main())
