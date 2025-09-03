import json
import os
import asyncio
import aiofiles
import logging
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class UserDatabase:
    """Класс для работы с базой данных пользователей"""
    
    def __init__(self, db_file="users_data.json"):
        self.db_file = db_file
        self.users = {}
        self._load_users_sync()  # Загружаем синхронно при инициализации
    
    def _load_users_sync(self) -> Dict[str, Any]:
        """Синхронная загрузка данных пользователей из файла"""
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    self.users = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                self.users = {}
        else:
            self.users = {}
    
    async def _save_users_async(self):
        """Асинхронное сохранение данных пользователей в файл"""
        try:
            async with aiofiles.open(self.db_file, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(self.users, ensure_ascii=False, indent=2))
        except Exception as e:
            print(f"Ошибка сохранения: {e}")
    
    def _save_users_sync(self):
        """Синхронное сохранение данных пользователей в файл"""
        with open(self.db_file, 'w', encoding='utf-8') as f:
            json.dump(self.users, f, ensure_ascii=False, indent=2)
    
    def create_user(self, user_id: str, name: str, phone: str) -> None:
        """Создание нового пользователя"""
        self.users[user_id] = {
            "name": name,
            "phone": phone,
            "created_at": datetime.now().isoformat(),
            "calculations": [],
            "usage_count": 0  # Счетчик попыток
        }
        # Синхронное сохранение
        self._save_users_sync()
    
    def update_user_data(self, user_id: str, field: str, value: Any) -> None:
        """Обновление данных пользователя"""
        if user_id in self.users:
            self.users[user_id][field] = value
            # Синхронное сохранение
            self._save_users_sync()
    
    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Получение данных пользователя"""
        return self.users.get(user_id)
    
    def save_calculation(self, user_id: str, calculation_data: Dict[str, Any], result: str) -> None:
        """Сохранение результата расчета"""
        if user_id in self.users:
            calculation_record = {
                "timestamp": datetime.now().isoformat(),
                "data": calculation_data,
                "result": result
            }
            self.users[user_id]["calculations"].append(calculation_record)
            # Синхронное сохранение
            self._save_users_sync()
    
    def get_user_calculations(self, user_id: str) -> list:
        """Получение истории расчетов пользователя"""
        user = self.get_user(user_id)
        return user.get("calculations", []) if user else []
    
    def user_exists(self, user_id: str) -> bool:
        """Проверка существования пользователя"""
        return user_id in self.users
    
    def user_has_used_service(self, user_id: str) -> bool:
        """Проверка, использовал ли пользователь сервис (есть ли расчеты)"""
        if user_id not in self.users:
            return False
        return len(self.users[user_id].get("calculations", [])) > 0
    
    def get_user_usage_count(self, user_id: str) -> int:
        """Получение количества использований сервиса пользователем"""
        if user_id not in self.users:
            return 0
        return self.users[user_id].get("usage_count", 0)
    
    def can_user_use_service(self, user_id: str, max_attempts: int = 1) -> bool:
        """Проверка, может ли пользователь использовать сервис (только 1 попытка)"""
        usage_count = self.get_user_usage_count(user_id)
        return usage_count < max_attempts
    
    def update_user_calculation(self, user_id: str, calculation_data: Dict[str, Any], result: str) -> None:
        """Обновление расчета пользователя (только одна попытка)"""
        if user_id not in self.users:
            return
        
        # Увеличиваем счетчик попыток
        if "usage_count" not in self.users[user_id]:
            self.users[user_id]["usage_count"] = 0
        self.users[user_id]["usage_count"] += 1
        
        # Создаем расчет
        calculation_record = {
            "timestamp": datetime.now().isoformat(),
            "data": calculation_data,
            "result": result
        }
        
        # Добавляем расчет
        self.users[user_id]["calculations"].append(calculation_record)
        
        # Синхронное сохранение
        self._save_users_sync()
    
    def reset_user_usage(self, user_id: str) -> bool:
        """
        Сброс счетчика использования для пользователя (позволяет использовать сервис повторно)
        
        Args:
            user_id: ID пользователя для сброса
        
        Returns:
            True если пользователь найден и сброшен, False если пользователь не найден
        """
        if user_id not in self.users:
            return False
        
        # Сбрасываем счетчик использования
        self.users[user_id]["usage_count"] = 0
        
        # Очищаем историю расчетов (опционально)
        self.users[user_id]["calculations"] = []
        
        # Добавляем метку о сбросе
        self.users[user_id]["last_reset"] = datetime.now().isoformat()
        
        # Сохраняем изменения
        self._save_users_sync()
        
        logger.info(f"✅ Пользователь {user_id} сброшен - может использовать сервис повторно")
        return True
    
    def reset_user_by_phone(self, phone: str) -> bool:
        """
        Сброс пользователя по номеру телефона
        
        Args:
            phone: Номер телефона пользователя
        
        Returns:
            True если пользователь найден и сброшен, False если не найден
        """
        for user_id, user_data in self.users.items():
            if user_data.get("phone") == phone:
                return self.reset_user_usage(user_id)
        return False
    
    def get_user_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """
        Получение пользователя по номеру телефона
        
        Args:
            phone: Номер телефона
        
        Returns:
            Данные пользователя или None
        """
        for user_id, user_data in self.users.items():
            if user_data.get("phone") == phone:
                return {"user_id": user_id, **user_data}
        return None

    def migrate_existing_users(self) -> None:
        """Миграция существующих пользователей для добавления счетчика попыток"""
        for user_id, user_data in self.users.items():
            if "usage_count" not in user_data:
                # Устанавливаем счетчик на основе количества расчетов
                user_data["usage_count"] = len(user_data.get("calculations", []))
                # Добавляем номер попытки к существующим расчетам
                for i, calculation in enumerate(user_data.get("calculations", []), 1):
                    calculation["attempt_number"] = i
        
        # Сохраняем изменения
        self._save_users_sync()
        print("✅ Миграция пользователей завершена")