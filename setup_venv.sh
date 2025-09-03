#!/bin/bash

# Скрипт для настройки виртуального окружения

echo "🐍 Настройка виртуального окружения для Telegram бота"
echo "=================================================="

# Проверяем наличие Python3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден. Установите Python 3.9+"
    exit 1
fi

echo "✅ Python3 найден: $(python3 --version)"

# Создаем виртуальное окружение
echo "📦 Создание виртуального окружения..."
python3 -m venv venv

if [ $? -eq 0 ]; then
    echo "✅ Виртуальное окружение создано"
else
    echo "❌ Ошибка создания виртуального окружения"
    exit 1
fi

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Обновляем pip
echo "⬆️ Обновление pip..."
pip install --upgrade pip

# Устанавливаем зависимости
echo "📚 Установка зависимостей..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ Зависимости установлены успешно"
else
    echo "❌ Ошибка установки зависимостей"
    exit 1
fi

echo ""
echo "🎉 Настройка завершена!"
echo ""
echo "📋 Для запуска бота:"
echo "   1. Активируйте окружение: source venv/bin/activate"
echo "   2. Запустите бота: python bot.py"
echo "   3. Для остановки: Ctrl+C"
echo "   4. Деактивация: deactivate"
echo ""
echo "🚀 Или используйте: ./run_bot.sh"
