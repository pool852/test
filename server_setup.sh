#!/bin/bash

# Скрипт для настройки бота на сервере

echo "🚀 Настройка Telegram бота на сервере"
echo "====================================="

# Обновляем систему
echo "📦 Обновление системы..."
apt update && apt upgrade -y

# Устанавливаем необходимые пакеты
echo "🔧 Установка необходимых пакетов..."
apt install -y python3 python3-pip python3-venv git nano curl

# Создаем папку для бота
echo "📁 Создание папки для бота..."
mkdir -p /root/bot
cd /root/bot

# Клонируем репозиторий (если есть)
echo "📥 Загрузка файлов бота..."
# git clone https://github.com/YOUR_USERNAME/telegram-margin-bot.git .

# Создаем виртуальное окружение
echo "🐍 Создание виртуального окружения..."
python3 -m venv venv

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Обновляем pip
echo "⬆️ Обновление pip..."
pip install --upgrade pip

# Устанавливаем зависимости
echo "📚 Установка зависимостей..."
pip install -r requirements.txt

# Создаем конфигурационные файлы
echo "⚙️ Создание конфигурационных файлов..."
if [ ! -f "config.py" ]; then
    cp config.example.py config.py
    echo "📝 Создан config.py - отредактируйте его с вашими данными"
fi

if [ ! -f "service_account.json" ]; then
    cp service_account.example.json service_account.json
    echo "📝 Создан service_account.json - замените на ваш файл"
fi

# Создаем systemd сервис
echo "🔧 Создание systemd сервиса..."
cat > /etc/systemd/system/telegram-bot.service << 'EOF'
[Unit]
Description=Telegram Margin Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/bot
Environment=PATH=/root/bot/venv/bin
ExecStart=/root/bot/venv/bin/python /root/bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Перезагружаем systemd
systemctl daemon-reload

echo ""
echo "✅ Настройка завершена!"
echo ""
echo "📋 Следующие шаги:"
echo "1. Отредактируйте config.py с вашими данными:"
echo "   nano /root/bot/config.py"
echo ""
echo "2. Замените service_account.json на ваш файл"
echo ""
echo "3. Запустите бота:"
echo "   systemctl start telegram-bot"
echo "   systemctl enable telegram-bot"
echo ""
echo "4. Проверьте статус:"
echo "   systemctl status telegram-bot"
echo ""
echo "5. Посмотрите логи:"
echo "   journalctl -u telegram-bot -f"
echo ""
echo "🚀 Бот готов к работе!"
