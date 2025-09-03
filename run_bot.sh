#!/bin/bash

# Скрипт для запуска бота в виртуальном окружении

echo "🚀 Запуск Telegram бота"
echo "======================"

# Проверяем наличие виртуального окружения
if [ ! -d "venv" ]; then
    echo "❌ Виртуальное окружение не найдено"
    echo "📦 Запустите сначала: ./setup_venv.sh"
    exit 1
fi

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Проверяем наличие файла бота
if [ ! -f "bot.py" ]; then
    echo "❌ Файл bot.py не найден"
    exit 1
fi

# Проверяем наличие конфигурации
if [ ! -f "config.py" ]; then
    echo "❌ Файл config.py не найден"
    exit 1
fi

# Проверяем наличие сервис аккаунта
if [ ! -f "service_account.json" ]; then
    echo "⚠️ Файл service_account.json не найден"
    echo "📝 Убедитесь, что файл с учетными данными Google находится в папке проекта"
fi

echo "✅ Все проверки пройдены"
echo "🤖 Запуск бота..."
echo ""
echo "💡 Для остановки нажмите Ctrl+C"
echo ""

# Запускаем бота
python bot.py
