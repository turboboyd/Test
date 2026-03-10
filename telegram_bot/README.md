# Telegram Bot для отчётов сотрудников

## Описание

Telegram-бот для автоматизации сбора отчётов от сотрудников с интеграцией Google Drive и Google Sheets.

## Функциональность

### Для сотрудников:
- Создание отчётов с фото (до 10 шт.) и текстовым описанием
- Выбор объекта из списка
- Автоматическое сохранение в Google Drive

### Для администраторов:
- Управление объектами (добавление, удаление, просмотр списка)
- Управление сотрудниками (добавление, удаление, просмотр списка)
- Команда `/stats` для просмотра статистики за день

### Автоматические уведомления:
- Напоминания сотрудникам о необходимости отправить отчёт (за 1 час до конца рабочего дня)
- Уведомления администраторам о сотрудниках без отчётов (после окончания рабочего дня)
- Еженедельный опрос по субботам в 16:30

## Установка

### 1. Клонирование и установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка переменных окружения

Создайте файл `.env` на основе `.env.example`:

```env
BOT_TOKEN=ваш_telegram_bot_token
GOOGLE_DRIVE_ROOT_FOLDER_ID=ID_папки_на_google_drive
GOOGLE_CREDENTIALS_FILE=credentials.json
DATABASE_URL=postgresql://user:password@localhost:5432/reports_bot
ADMIN_TELEGRAM_ID=123456789
ADMIN_FULL_NAME=Иван Петров
TIMEZONE=Europe/Berlin
```

### 3. Настройка Google Cloud

1. Создайте проект в Google Cloud Console
2. Включите Google Drive API и Google Sheets API
3. Создайте Service Account
4. Скачайте JSON-ключ и сохраните как `credentials.json`
5. Предоставьте Service Account доступ к папке Google Drive (Editor)

### 4. Настройка PostgreSQL

```sql
CREATE DATABASE reports_bot;
```

### 5. Запуск бота

```bash
python main.py
```

## Структура проекта

```
telegram_bot/
├── main.py                 # Главный файл запуска
├── config.py               # Конфигурация из .env
├── requirements.txt        # Зависимости Python
├── .env.example            # Пример файла окружения
├── credentials.json        # Google Cloud ключ (не в репозитории)
│
├── database/
│   ├── __init__.py
│   ├── connection.py       # Подключение к БД
│   ├── models.py           # Модели SQLAlchemy
│   └── repositories.py     # Репозитории для работы с БД
│
├── handlers/
│   ├── __init__.py
│   ├── employee.py         # Обработчики для сотрудников
│   ├── admin.py            # Обработчики для админов
│   ├── survey.py           # Еженедельный опрос
│   └── stats.py            # Команда /stats
│
├── keyboards/
│   ├── __init__.py
│   └── inline.py           # Inline-клавиатуры
│
├── services/
│   ├── __init__.py
│   └── google_drive.py     # Интеграция с Google Drive/Sheets
│
└── utils/
    ├── __init__.py
    └── scheduler.py        # Планировщик уведомлений
```

## Структура Google Drive

```
Главная папка/
├── Объект 1/
│   ├── Фото отчёт/
│   │   └── ДД.ММ.ГГГГ/
│   │       └── Фамилия Имя/
│   │           └── ЧЧ-ММ_1.jpg
│   └── Excel отчёт/
│       └── ДД.ММ.ГГГГ.xlsx
├── Объект 2/
│   └── ...
```

## Рабочее время

- Понедельник-Пятница: 09:00-18:00
- Суббота: 09:00-17:00
- Воскресенье: выходной

## Команды бота

- `/start` - Начало работы с ботом
- `/stats` - Статистика за день (только для админов)

## Требования

- Python 3.9+
- PostgreSQL 12+
- Google Cloud аккаунт с Service Account
