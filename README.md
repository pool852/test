# Telegram Bot для расчета маржи

## 🚀 Быстрый запуск

```bash
# Настройка виртуального окружения (первый раз)
./setup_venv.sh

# Запуск бота
./run_bot.sh
```

## ⏹️ Остановка

`Ctrl+C` - завершение всех процессов

## 📋 Требования

- Python 3.9+
- Linux/macOS (для скриптов)

## 🔧 Ручная установка

```bash
# Создание виртуального окружения
python3 -m venv venv

# Активация
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Запуск
python bot.py

# Деактивация
deactivate
```

## 📊 Функции

- Расчет маржинальной прибыли для стоматологии
- Автоматическое сохранение данных в Google Sheets
- Валидация данных пользователей
- Поддержка высокой нагрузки (200+ пользователей)
- **🆕 Управление пользователями администратором**
- **🆕 Возможность повторного использования после удаления из Google Sheets**

## 🔑 Настройка

### 1. Клонирование репозитория
```bash
git clone https://github.com/YOUR_USERNAME/telegram-margin-bot.git
cd telegram-margin-bot
```

### 2. Настройка конфигурации
```bash
# Скопируйте пример конфигурации
cp config.example.py config.py
cp service_account.example.json service_account.json

# Отредактируйте config.py с вашими данными
nano config.py
```

### 3. Необходимые данные
- **Токен бота** (получите у [@BotFather](https://t.me/BotFather))
- **Google Sheets API ключ**
- **ID таблицы Google Sheets**
- **Сервис аккаунт Google** (JSON файл)

### 4. Настройка Google Sheets
1. Создайте таблицу в Google Sheets
2. Создайте сервис аккаунт в Google Cloud Console
3. Предоставьте доступ к таблице сервис аккаунту
4. Скачайте JSON файл с учетными данными

## 📁 Структура

- `bot.py` - основной файл бота
- `config.py` - конфигурация
- `calculator.py` - расчет маржи
- `database.py` - работа с данными
- `validators.py` - валидация
- `google_sheets_integration.py` - интеграция с Google Sheets
- `service_account.json` - учетные данные Google
- `requirements.txt` - зависимости
- `setup_venv.sh` - настройка виртуального окружения
- `run_bot.sh` - запуск бота
- `setup_admin.py` - настройка администраторов
- `ADMIN_GUIDE.md` - руководство администратора
- `venv/` - виртуальное окружение (создается автоматически)

## 🔧 Административные функции

### Настройка администратора
```bash
python setup_admin.py
```

### Команды администратора
- `/admin_help` - справка по командам
- `/list_users` - список пользователей
- `/reset_user <номер>` - сбросить пользователя
- `/remove_from_sheets <номер>` - удалить из Google Sheets

Подробнее в [ADMIN_GUIDE.md](ADMIN_GUIDE.md)
