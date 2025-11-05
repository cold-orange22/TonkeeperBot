# StarsBot

StarsBot — это комплексное решение для отслеживания и обработки транзакций TON, совмещающее веб-приложение на Flask и Telegram-бота на aiogram. Проект предназначен для интеграции с TON Connect, автоматического пополнения и вывода средств, а также синхронизации с MySQL-базой данных.

## Возможности

- Веб-приложение (WebApp) для взаимодействия пользователей с кошельком TON.
- Telegram-бот, открывающий WebApp и регистрирующий пользователей.
- Отслеживание входящих/исходящих транзакций TON через LiteServer.
- Генерация payload для TON Connect и проверка статуса подключения кошелька.
- Работа с MySQL: хранение пользователей, транзакций и отметок обработанных операций.
- Логирование ключевых событий и ограничение API-запросов.

## Технологии

- Python 3.11+
- Flask + ASGI (uvicorn)
- aiogram
- MySQL
- pytoniq / tonsdk
- TON Connect

## Подготовка окружения

1. Клонируйте репозиторий и перейдите в каталог проекта.
2. Создайте виртуальное окружение и активируйте его:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
4. Скопируйте `.env.example` (если есть) или создайте `.env`, прописав переменные:
   ```env
   BOT_TOKEN=
   WEB_SERVER=
   MANIFEST_URL=
   YOUR_WALLET_ADDRESS=
   YOUR_WALLET_MNEMONIC=
   MYSQL_HOST=
   MYSQL_PORT=
   MYSQL_USER=
   MYSQL_PASSWORD=
   MYSQL_DATABASE=
   ```

## Запуск сервисов

### Веб-приложение

```bash
python app.py
```

Приложение запускается через uvicorn и доступно по адресу `http://localhost:5000/`.

### Telegram-бот

```bash
python code_bot.py
```

Bot использует токен из `.env`, регистрирует пользователей и предоставляет ссылку на WebApp.

## Дополнительно

- Файл `tonconnect-manifest.json` содержит параметры интеграции TON Connect.
- Изображение `icon.png` используется manifest/WebApp.
- Логи сохраняются в каталоге `logs/`.
- Конфигурация LiteServer задаётся в `config.py`.

## Лицензия

Проект распространяется на условиях выбранной вами лицензии. При необходимости добавьте файл `LICENSE`.
