import re
from typing import Tuple

class DataValidator:
    """Класс для валидации введенных данных"""
    
    @staticmethod
    def validate_name(name: str) -> Tuple[bool, str]:
        """Валидация имени"""
        if not name or len(name.strip()) < 2:
            return False, "❌ Имя должно содержать минимум 2 символа"
        
        if len(name.strip()) > 50:
            return False, "❌ Имя слишком длинное (максимум 50 символов)"
        
        # Проверка на наличие только букв, пробелов и дефисов
        if not re.match(r'^[а-яёА-ЯЁa-zA-Z\s\-]+$', name.strip()):
            return False, "❌ Имя может содержать только буквы, пробелы и дефисы"
        
        return True, "✅ Имя корректно"
    
    @staticmethod
    def validate_phone(phone: str) -> Tuple[bool, str]:
        """Валидация номера телефона"""
        # Удаляем все пробелы, скобки и дефисы
        clean_phone = re.sub(r'[\s\(\)\-]', '', phone)
        
        # Проверяем российский номер телефона
        if re.match(r'^(\+7|8|7)?[0-9]{10}$', clean_phone):
            return True, "✅ Номер телефона корректный"
        
        return False, "❌ Введите корректный российский номер телефона (например: +7 999 123-45-67)"
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """Валидация email"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if re.match(email_pattern, email.strip()):
            return True, "✅ Email корректный"
        
        return False, "❌ Введите корректный email адрес"
    
    @staticmethod
    def validate_price(price: str) -> Tuple[bool, str]:
        """Валидация цены"""
        try:
            # Заменяем запятую на точку для корректной обработки float
            price_value = float(price.replace(',', '.').replace(' ', ''))
            if price_value <= 0:
                return False, "❌ Цена должна быть больше нуля"
            if price_value > 150000000:
                return False, "❌ Цена слишком высокая (максимум 150,000,000 ₽)"
            return True, "✅ Цена корректная"
        except ValueError:
            return False, "❌ Введите корректную цену (например: 50000 или 50000,5)"
    
    @staticmethod
    def validate_percentage(value: str) -> Tuple[bool, str]:
        """Валидация процентного значения"""
        try:
            # Заменяем запятую на точку для корректной обработки float
            percent_value = float(value.replace(',', '.').replace(' ', ''))
            if percent_value < 0 or percent_value > 100:
                return False, "❌ Процент должен быть от 0 до 100"
            return True, "✅ Процент корректный"
        except ValueError:
            return False, "❌ Введите корректный процент (например: 15,5 или 15.5)"
    
    @staticmethod
    def validate_salary_value(value: str, salary_type: str) -> Tuple[bool, str]:
        """Валидация значения зарплаты в зависимости от типа"""
        try:
            # Заменяем запятую на точку для корректной обработки float
            salary_value = float(value.replace(',', '.').replace(' ', ''))
            
            if salary_type == "fixed":
                if salary_value <= 0:
                    return False, "❌ Зарплата должна быть больше нуля"
                if salary_value > 150000000:
                    return False, "❌ Зарплата слишком высокая (максимум 150,000,000 ₽)"
            else:  # percentage или percentage_minus_consumables
                if salary_value < 0 or salary_value > 100:
                    return False, "❌ Процент зарплаты должен быть от 0 до 100"
            
            return True, "✅ Значение зарплаты корректное"
        except ValueError:
            return False, "❌ Введите корректное значение зарплаты (например: 50000 или 25,5)"
    
    @staticmethod
    def validate_implant_price(price: str) -> Tuple[bool, str]:
        """Валидация цены имплантата"""
        try:
            # Заменяем запятую на точку для корректной обработки float
            price_value = float(price.replace(',', '.').replace(' ', ''))
            if price_value <= 0:
                return False, "❌ Цена имплантата должна быть больше нуля"
            if price_value > 150000000:
                return False, "❌ Цена имплантата слишком высокая (максимум 150,000,000 ₽)"
            return True, "✅ Цена имплантата корректная"
        except ValueError:
            return False, "❌ Введите корректную цену имплантата (например: 15000 или 15000,5)"
    
    @staticmethod
    def format_phone(phone: str) -> str:
        """Форматирование номера телефона"""
        clean_phone = re.sub(r'[\s\(\)\-]', '', phone)
        
        # Если номер начинается с 8, заменяем на +7
        if clean_phone.startswith('8'):
            clean_phone = '7' + clean_phone[1:]
        
        # Если номер начинается с 7, добавляем +
        if clean_phone.startswith('7'):
            clean_phone = '+' + clean_phone
        
        # Форматируем номер
        if len(clean_phone) == 12 and clean_phone.startswith('+7'):
            return f"{clean_phone[:2]} {clean_phone[2:5]} {clean_phone[5:8]}-{clean_phone[8:10]}-{clean_phone[10:]}"
        
        return clean_phone
