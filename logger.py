import logging
import os


def setup_logging():
    """Настройка единого логгера для всего проекта"""

    os.makedirs('logs', exist_ok=True)

    # Формат логов
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Основной логгер
    logger = logging.getLogger('ton_wallet')
    logger.setLevel(logging.INFO)

    # Файловый обработчик
    file_handler = logging.FileHandler(
        'logs/app.log',
        encoding='utf-8',
        mode='a'
    )
    file_handler.setFormatter(formatter)

    # Консольный обработчик
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Добавляем обработчики
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# Создаем глобальный логгер
logger = setup_logging()