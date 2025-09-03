import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials
import json
import requests
import os

logger = logging.getLogger(__name__)

class GoogleSheetsIntegration:
    """Класс для интеграции с Google Sheets"""
    
    def __init__(self, api_key: str, spreadsheet_id: str, service_account_file: str = None):
        """
        Инициализация интеграции с Google Sheets
        
        Args:
            api_key: API ключ Google Sheets (для чтения)
            spreadsheet_id: ID таблицы Google Sheets
            service_account_file: Путь к JSON файлу сервис аккаунта (для записи)
        """
        self.api_key = api_key
        self.spreadsheet_id = spreadsheet_id
        self.service_account_file = service_account_file
        self.service = None
        self.write_service = None
        self._init_service()
    
    def _init_service(self):
        """Инициализация сервиса Google Sheets"""
        try:
            # Создаем сервис с API ключом (для чтения)
            self.service = build('sheets', 'v4', developerKey=self.api_key)
            logger.info("✅ Google Sheets сервис инициализирован (чтение)")
            
            # Если есть сервис аккаунт, создаем сервис для записи
            if self.service_account_file and os.path.exists(self.service_account_file):
                try:
                    credentials = Credentials.from_service_account_file(
                        self.service_account_file,
                        scopes=['https://www.googleapis.com/auth/spreadsheets']
                    )
                    self.write_service = build('sheets', 'v4', credentials=credentials)
                    logger.info("✅ Google Sheets сервис для записи инициализирован")
                except Exception as e:
                    logger.warning(f"⚠️ Не удалось инициализировать сервис для записи: {e}")
                    self.write_service = None
            else:
                logger.info("ℹ️ Сервис аккаунт не найден, запись будет в локальные файлы")
                
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Google Sheets: {e}")
            self.service = None
    
    def add_calculation_record(self, user_data: Dict[str, Any], calculation_result: str, user_id: int = None) -> bool:
        """
        Добавление записи о расчете в Google Таблицу
        
        Args:
            user_data: Данные пользователя
            calculation_result: Результат расчета маржи
            user_id: ID пользователя Telegram для создания ссылки
        
        Returns:
            True если успешно, False при ошибке
        """
        try:
            # Подготавливаем данные для записи
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Извлекаем данные из результата расчета
            margin_data = self._parse_calculation_result(calculation_result)
            
            # Создаем ссылку на Telegram пользователя
            telegram_link = f"https://t.me/user{user_id}" if user_id else ""
            
            # Формируем строку для добавления (только основные данные)
            row_data = [
                timestamp,  # Дата и время
                user_data.get('name', ''),  # Имя
                user_data.get('phone', ''),  # Телефон
                telegram_link  # Ссылка на Telegram
            ]
            
            # Пытаемся записать в Google Sheets через сервис аккаунт
            if self.write_service:
                try:
                    body = {
                        'values': [row_data]
                    }
                    
                    result = self.write_service.spreadsheets().values().append(
                        spreadsheetId=self.spreadsheet_id,
                        range='A:D',
                        valueInputOption='RAW',
                        insertDataOption='INSERT_ROWS',
                        body=body
                    ).execute()
                    
                    logger.info(f"✅ Запись о расчете добавлена в Google Sheets для пользователя {user_data.get('name', 'Неизвестно')}")
                    return True
                    
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка записи в Google Sheets: {e}")
                    # Fallback к локальному сохранению
            
            # Fallback: сохраняем в локальный файл (только основные данные)
            row_data_dict = {
                'timestamp': timestamp,
                'name': user_data.get('name', ''),
                'phone': user_data.get('phone', ''),
                'telegram_link': telegram_link
            }
            
            self._save_to_local_file(row_data_dict, 'calculation')
            logger.info(f"✅ Запись о расчете сохранена локально для пользователя {user_data.get('name', 'Неизвестно')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения записи о расчете: {e}")
            return False
    
    def add_contact_record(self, user_data: Dict[str, Any], interaction_type: str = "contact_received", user_id: int = None) -> bool:
        """
        Добавление записи о контакте в Google Таблицу
        
        Args:
            user_data: Данные пользователя
            interaction_type: Тип взаимодействия
            user_id: ID пользователя Telegram для создания ссылки
        
        Returns:
            True если успешно, False при ошибке
        """
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Создаем ссылку на Telegram пользователя
            telegram_link = f"https://t.me/user{user_id}" if user_id else ""
            
            # Формируем строку для добавления контакта (только основные данные)
            row_data = [
                timestamp,  # Дата и время
                user_data.get('name', ''),  # Имя
                user_data.get('phone', ''),  # Телефон
                telegram_link  # Ссылка на Telegram
            ]
            
            # Пытаемся записать в Google Sheets через сервис аккаунт
            if self.write_service:
                try:
                    body = {
                        'values': [row_data]
                    }
                    
                    result = self.write_service.spreadsheets().values().append(
                        spreadsheetId=self.spreadsheet_id,
                        range='A:D',
                        valueInputOption='RAW',
                        insertDataOption='INSERT_ROWS',
                        body=body
                    ).execute()
                    
                    logger.info(f"✅ Контакт добавлен в Google Sheets для пользователя {user_data.get('name', 'Неизвестно')}")
                    return True
                    
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка записи контакта в Google Sheets: {e}")
                    # Fallback к локальному сохранению
            
            # Fallback: сохраняем в локальный файл (только основные данные)
            row_data_dict = {
                'timestamp': timestamp,
                'name': user_data.get('name', ''),
                'phone': user_data.get('phone', ''),
                'telegram_link': telegram_link
            }
            
            self._save_to_local_file(row_data_dict, 'contact')
            logger.info(f"✅ Контакт сохранен локально для пользователя {user_data.get('name', 'Неизвестно')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения контакта: {e}")
            return False
    
    def _parse_calculation_result(self, result: str) -> Dict[str, Any]:
        """
        Парсинг результата расчета для извлечения данных
        
        Args:
            result: Текстовый результат расчета
        
        Returns:
            Словарь с извлеченными данными
        """
        margin_data = {
            'margin_rub': 0,
            'margin_percent': 0,
            'status': ''
        }
        
        try:
            # Парсинг результата в новом формате
            lines = result.split('\n')
            for line in lines:
                line = line.strip()
                
                # Парсим маржу в рублях (формат: "▫️ В рублях: 24,417 ₽")
                if 'В рублях:' in line and '₽' in line:
                    try:
                        # Извлекаем число из строки
                        import re
                        numbers = re.findall(r'[\d,]+', line)
                        if numbers:
                            margin_text = numbers[0].replace(',', '').replace(' ', '')
                            margin_data['margin_rub'] = float(margin_text)
                    except (ValueError, IndexError):
                        pass
                
                # Парсим маржу в процентах (формат: "▫️ В процентах: 48.0%")
                elif 'В процентах:' in line and '%' in line:
                    try:
                        import re
                        numbers = re.findall(r'[\d.]+', line)
                        if numbers:
                            margin_data['margin_percent'] = float(numbers[0])
                    except (ValueError, IndexError):
                        pass
                
                # Парсим статус (формат: "▫️ПОЛОЖИТЕЛЬНАЯ" или "▫️ОТРИЦАТЕЛЬНАЯ")
                elif 'ПОЛОЖИТЕЛЬНАЯ' in line:
                    margin_data['status'] = 'Положительная'
                elif 'ОТРИЦАТЕЛЬНАЯ' in line:
                    margin_data['status'] = 'Отрицательная'
        
        except Exception as e:
            logger.warning(f"⚠️ Ошибка парсинга результата: {e}")
        
        return margin_data
    
    def _save_to_local_file(self, data: Dict[str, Any], record_type: str):
        """
        Сохранение данных в локальный файл для последующего переноса в Google Sheets
        
        Args:
            data: Данные для сохранения
            record_type: Тип записи (calculation, contact)
        """
        try:
            filename = f"google_sheets_data_{record_type}.json"
            
            # Загружаем существующие данные
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                existing_data = []
            
            # Добавляем новую запись
            existing_data.append(data)
            
            # Сохраняем обновленные данные
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"📁 Данные сохранены в {filename}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения в локальный файл: {e}")
    
    def get_export_data(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Получение всех данных для экспорта в Google Sheets
        
        Returns:
            Словарь с данными для экспорта
        """
        export_data = {
            'calculations': [],
            'contacts': []
        }
        
        try:
            # Загружаем данные расчетов
            try:
                with open('google_sheets_data_calculation.json', 'r', encoding='utf-8') as f:
                    export_data['calculations'] = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                pass
            
            # Загружаем данные контактов
            try:
                with open('google_sheets_data_contact.json', 'r', encoding='utf-8') as f:
                    export_data['contacts'] = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                pass
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки данных для экспорта: {e}")
        
        return export_data
    
    def update_existing_user_record(self, user_data: Dict[str, Any], calculation_result: str, user_id: int = None) -> bool:
        """
        Обновление записи существующего пользователя в Google Таблице
        
        Args:
            user_data: Данные пользователя
            calculation_result: Результат расчета маржи
            user_id: ID пользователя Telegram для создания ссылки
        
        Returns:
            True если успешно, False при ошибке
        """
        try:
            # Подготавливаем данные для записи
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Извлекаем данные из результата расчета
            margin_data = self._parse_calculation_result(calculation_result)
            
            # Создаем ссылку на Telegram пользователя
            telegram_link = f"https://t.me/user{user_id}" if user_id else ""
            
            # Формируем строку для обновления (только основные данные)
            row_data = [
                timestamp,  # Дата и время
                user_data.get('name', ''),  # Имя
                user_data.get('phone', ''),  # Телефон
                telegram_link  # Ссылка на Telegram
            ]
            
            # Пытаемся найти и обновить существующую запись
            if self.write_service:
                try:
                    # Сначала ищем существующую запись по телефону
                    phone = user_data.get('phone', '')
                    if phone:
                        # Получаем все данные из таблицы
                        result = self.write_service.spreadsheets().values().get(
                            spreadsheetId=self.spreadsheet_id,
                            range='A:D'
                        ).execute()
                        
                        values = result.get('values', [])
                        row_to_update = None
                        
                        # Ищем строку с таким же телефоном (пропускаем заголовок)
                        for i, row in enumerate(values[1:], start=2):  # Пропускаем заголовок, начинаем с строки 2
                            if len(row) > 2 and row[2] == phone:  # Телефон в колонке C (индекс 2)
                                row_to_update = i
                                break
                        
                        if row_to_update:
                            # Обновляем существующую строку
                            body = {
                                'values': [row_data]
                            }
                            
                            self.write_service.spreadsheets().values().update(
                                spreadsheetId=self.spreadsheet_id,
                                range=f'A{row_to_update}:D{row_to_update}',
                                valueInputOption='RAW',
                                body=body
                            ).execute()
                            
                            logger.info(f"✅ Запись пользователя {user_data.get('name', 'Неизвестно')} обновлена в Google Sheets")
                            return True
                        else:
                            # Если не найдена, добавляем новую запись
                            body = {
                                'values': [row_data]
                            }
                            
                            self.write_service.spreadsheets().values().append(
                                spreadsheetId=self.spreadsheet_id,
                                range='A:D',
                                valueInputOption='RAW',
                                insertDataOption='INSERT_ROWS',
                                body=body
                            ).execute()
                            
                            logger.info(f"✅ Новая запись пользователя {user_data.get('name', 'Неизвестно')} добавлена в Google Sheets")
                            return True
                    
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка обновления записи в Google Sheets: {e}")
                    # Fallback к локальному сохранению
            
            # Fallback: сохраняем в локальный файл (только основные данные)
            row_data_dict = {
                'timestamp': timestamp,
                'name': user_data.get('name', ''),
                'phone': user_data.get('phone', ''),
                'telegram_link': telegram_link
            }
            
            self._save_to_local_file(row_data_dict, 'calculation')
            logger.info(f"✅ Запись пользователя {user_data.get('name', 'Неизвестно')} сохранена локально")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка обновления записи пользователя: {e}")
            return False

    def test_connection(self) -> bool:
        """
        Тестирование подключения к Google Sheets
        
        Returns:
            True если подключение успешно, False при ошибке
        """
        if not self.service:
            return False
        
        try:
            # Пытаемся получить информацию о таблице
            result = self.service.spreadsheets().get(
                spreadsheetId=self.spreadsheet_id
            ).execute()
            
            logger.info(f"✅ Подключение к Google Sheets успешно. Таблица: {result.get('properties', {}).get('title', 'Без названия')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Google Sheets: {e}")
            return False
    
    def setup_headers(self) -> bool:
        """
        Настройка заголовков в таблице
        
        Returns:
            True если успешно, False при ошибке
        """
        if not self.service:
            return False
        
        try:
            # Принудительно обновляем заголовки
            if self.write_service:
                try:
                    headers = [
                        'Дата и время', 'Имя', 'Телефон', 'Ссылка на Telegram'
                    ]
                    
                    body = {
                        'values': [headers]
                    }
                    
                    self.write_service.spreadsheets().values().update(
                        spreadsheetId=self.spreadsheet_id,
                        range='A1:D1',
                        valueInputOption='RAW',
                        body=body
                    ).execute()
                    
                    logger.info("✅ Заголовки обновлены в Google Таблице")
                    logger.info(f"📋 Новые заголовки: {', '.join(headers)}")
                    
                except Exception as e:
                    logger.warning(f"⚠️ Не удалось обновить заголовки: {e}")
                    return False
            else:
                logger.info("📝 Рекомендуемые заголовки:")
                headers = [
                    'Дата и время', 'Имя', 'Телефон', 'Ссылка на Telegram'
                ]
                logger.info(f"📋 {', '.join(headers)}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка настройки заголовков: {e}")
            return False
    
    def check_user_exists_in_sheets(self, phone: str) -> bool:
        """
        Проверка существования пользователя в Google Sheets по номеру телефона
        
        Args:
            phone: Номер телефона для поиска
        
        Returns:
            True если пользователь найден, False если не найден
        """
        if not self.write_service:
            logger.warning("⚠️ Нет доступа для чтения Google Sheets")
            return False
        
        try:
            # Получаем все данные из таблицы
            result = self.write_service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range='A:D'
            ).execute()
            
            values = result.get('values', [])
            if len(values) <= 1:  # Только заголовки или пустая таблица
                return False
            
            # Пропускаем заголовок и ищем по телефону (колонка C, индекс 2)
            for row in values[1:]:
                if len(row) > 2 and row[2] == phone:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Ошибка проверки пользователя в Google Sheets: {e}")
            return False
    
    def remove_user_from_sheets(self, phone: str) -> bool:
        """
        Удаление пользователя из Google Sheets по номеру телефона
        
        Args:
            phone: Номер телефона для удаления
        
        Returns:
            True если пользователь найден и удален, False если не найден
        """
        if not self.write_service:
            logger.warning("⚠️ Нет доступа для записи в Google Sheets")
            return False
        
        try:
            # Получаем все данные из таблицы
            result = self.write_service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range='A:D'
            ).execute()
            
            values = result.get('values', [])
            if len(values) <= 1:  # Только заголовки или пустая таблица
                return False
            
            # Ищем строку с таким же телефоном (пропускаем заголовок)
            row_to_delete = None
            for i, row in enumerate(values[1:], start=2):  # Пропускаем заголовок, начинаем с строки 2
                if len(row) > 2 and row[2] == phone:  # Телефон в колонке C (индекс 2)
                    row_to_delete = i
                    break
            
            if not row_to_delete:
                return False
            
            # Удаляем строку
            self.write_service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={
                    'requests': [{
                        'deleteDimension': {
                            'range': {
                                'sheetId': 0,
                                'dimension': 'ROWS',
                                'startIndex': row_to_delete - 1,
                                'endIndex': row_to_delete
                            }
                        }
                    }]
                }
            ).execute()
            
            logger.info(f"🗑️ Пользователь с номером {phone} удален из Google Sheets")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка удаления пользователя из Google Sheets: {e}")
            return False

    def clear_duplicates_and_keep_latest(self) -> bool:
        """
        Очистка дублей в Google Sheets - оставляем только последнюю запись для каждого телефона
        
        Returns:
            True если успешно, False при ошибке
        """
        if not self.write_service:
            logger.warning("⚠️ Нет доступа для записи в Google Sheets")
            return False
        
        try:
            # Получаем все данные из таблицы
            result = self.write_service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range='A:D'
            ).execute()
            
            values = result.get('values', [])
            if len(values) <= 1:  # Только заголовки или пустая таблица
                logger.info("ℹ️ Таблица пуста или содержит только заголовки")
                return True
            
            # Пропускаем заголовок
            data_rows = values[1:]
            
            # Группируем по телефону (колонка C, индекс 2)
            phone_groups = {}
            for i, row in enumerate(data_rows):
                if len(row) > 2:
                    phone = row[2]
                    if phone not in phone_groups:
                        phone_groups[phone] = []
                    phone_groups[phone].append((i + 2, row))  # +2 потому что пропустили заголовок и индексация с 0
            
            # Находим дубли для удаления
            rows_to_delete = []
            for phone, rows in phone_groups.items():
                if len(rows) > 1:
                    # Сортируем по времени (колонка A, индекс 0) - оставляем последнюю
                    rows.sort(key=lambda x: x[1][0], reverse=True)
                    # Удаляем все кроме последней записи
                    for row_num, _ in rows[1:]:
                        rows_to_delete.append(row_num)
            
            if not rows_to_delete:
                logger.info("ℹ️ Дублей не найдено")
                return True
            
            # Сортируем номера строк для удаления в обратном порядке
            rows_to_delete.sort(reverse=True)
            
            # Удаляем дубли (начиная с конца, чтобы номера строк не сбились)
            for row_num in rows_to_delete:
                try:
                    self.write_service.spreadsheets().batchUpdate(
                        spreadsheetId=self.spreadsheet_id,
                        body={
                            'requests': [{
                                'deleteDimension': {
                                    'range': {
                                        'sheetId': 0,
                                        'dimension': 'ROWS',
                                        'startIndex': row_num - 1,
                                        'endIndex': row_num
                                    }
                                }
                            }]
                        }
                    ).execute()
                    logger.info(f"🗑️ Удалена дублирующая строка {row_num}")
                except Exception as e:
                    logger.warning(f"⚠️ Не удалось удалить строку {row_num}: {e}")
            
            logger.info(f"✅ Очистка дублей завершена. Удалено {len(rows_to_delete)} строк")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка очистки дублей: {e}")
            return False
