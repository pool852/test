#!/bin/bash

# Быстрый запуск бота на сервере

echo "🚀 Быстрый запуск Telegram бота"
echo "==============================="

# Переходим в папку бота
cd /root/bot

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Проверяем конфигурацию
echo "⚙️ Проверка конфигурации..."
if [ ! -f "config.py" ]; then
    echo "❌ Файл config.py не найден!"
    echo "📝 Скопируйте config.example.py в config.py и отредактируйте"
    exit 1
fi

if [ ! -f "service_account.json" ]; then
    echo "❌ Файл service_account.json не найден!"
    echo "📝 Замените service_account.example.json на ваш файл"
    exit 1
fi

# Запускаем бота
echo "🤖 Запуск бота..."
python bot.py
