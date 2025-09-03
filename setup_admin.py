#!/usr/bin/env python3
"""
Скрипт для настройки администраторов бота
"""

import json
import os

def get_admin_id():
    """Получение ID администратора от пользователя"""
    print("🔧 Настройка администраторов бота")
    print("=" * 40)
    print()
    print("Для получения вашего Telegram ID:")
    print("1. Напишите боту @userinfobot")
    print("2. Скопируйте ваш ID (число)")
    print()
    
    while True:
        try:
            admin_id = input("Введите ваш Telegram ID: ").strip()
            if admin_id.isdigit():
                return int(admin_id)
            else:
                print("❌ ID должен быть числом. Попробуйте еще раз.")
        except KeyboardInterrupt:
            print("\n❌ Отменено пользователем")
            return None

def update_config(admin_id):
    """Обновление конфигурации с ID администратора"""
    config_file = "config.py"
    
    if not os.path.exists(config_file):
        print(f"❌ Файл {config_file} не найден")
        return False
    
    # Читаем текущий файл
    with open(config_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Заменяем пустой список администраторов
    old_admin_line = "ADMIN_IDS = [\n    # Добавьте сюда ID администраторов\n    # Например: 123456789, 987654321\n]"
    new_admin_line = f"ADMIN_IDS = [\n    {admin_id}  # Администратор\n]"
    
    if old_admin_line in content:
        content = content.replace(old_admin_line, new_admin_line)
    else:
        # Если формат изменился, добавляем в конец
        content += f"\n# Добавлен администратор\nADMIN_IDS.append({admin_id})\n"
    
    # Записываем обновленный файл
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return True

def main():
    """Основная функция"""
    admin_id = get_admin_id()
    
    if admin_id is None:
        return
    
    print(f"\n✅ Получен ID администратора: {admin_id}")
    
    if update_config(admin_id):
        print("✅ Конфигурация обновлена")
        print()
        print("🔧 Теперь вы можете использовать административные команды:")
        print("/admin_help - Справка по командам")
        print("/list_users - Список пользователей")
        print("/reset_user <номер> - Сбросить пользователя")
        print("/remove_from_sheets <номер> - Удалить из Google Sheets")
        print()
        print("🚀 Перезапустите бота для применения изменений")
    else:
        print("❌ Ошибка обновления конфигурации")

if __name__ == "__main__":
    main()
