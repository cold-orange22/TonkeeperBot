import mysql.connector
import config
from typing import Optional, Dict, Any, List
from mysql.connector import Error
from logger import logger  # Импортируем единый логгер


class SyncDatabase:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
        """Установка соединения с базой данных"""
        try:
            self.connection = mysql.connector.connect(
                host=config.MYSQL_HOST,
                port=config.MYSQL_PORT,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE
            )
            logger.info("Подключение к MySQL установлено")
            self.create_tables()
        except Error as e:
            logger.error(f"Ошибка подключения к MySQL: {e}")

    def create_tables(self):
        """Создание таблиц если они не существуют"""
        try:
            cursor = self.connection.cursor()

            # Таблица users
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    wallet VARCHAR(255) DEFAULT NULL,
                    address VARCHAR(255) DEFAULT NULL,
                    balance DECIMAL(18, 9) DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)

            # Таблица transactions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    amount DECIMAL(18, 9) NOT NULL,
                    tx_hash VARCHAR(255),
                    comment TEXT,
                    status VARCHAR(20) DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Таблица для отслеживания обработанных транзакций
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS processed_transactions (
                    tx_hash VARCHAR(255) PRIMARY KEY,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            self.connection.commit()
            logger.info("Таблицы users, transactions и processed_transactions созданы/проверены")

        except Error as e:
            logger.error(f"Ошибка создания таблиц: {e}")

    # ========== USERS TABLE METHODS ==========
    def add_user(self, user_id: int):
        """Добавление пользователя в базу данных"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT IGNORE INTO users (user_id, wallet, address, balance) VALUES (%s, %s, %s, %s)",
                (user_id, None, None, 0.0)
            )
            self.connection.commit()
            if cursor.rowcount > 0:
                logger.info(f"Пользователь {user_id} добавлен в базу данных")
            else:
                logger.info(f"Пользователь {user_id} уже существует в базе")
        except Error as e:
            logger.error(f"Ошибка добавления пользователя {user_id}: {e}")

    def update_wallet_info(self, user_id: int, wallet: str, address: str):
        """Обновление информации о кошельке пользователя"""
        try:
            cursor = self.connection.cursor()

            cursor.execute("SELECT user_id FROM users WHERE user_id = %s", (user_id,))
            user_exists = cursor.fetchone()

            if user_exists:
                cursor.execute(
                    "UPDATE users SET wallet = %s, address = %s WHERE user_id = %s",
                    (wallet, address, user_id)
                )
                if wallet is None and address is None:
                    logger.info(f"Кошелек пользователя {user_id} отключен, данные очищены")
                else:
                    logger.info(f"Кошелек пользователя {user_id} обновлен: {wallet} - {address}")
            else:
                if wallet is not None and address is not None:
                    cursor.execute(
                        "INSERT INTO users (user_id, wallet, address, balance) VALUES (%s, %s, %s, %s)",
                        (user_id, wallet, address, 0.0)
                    )
                    logger.info(f"Пользователь {user_id} создан с кошельком: {wallet} - {address}")
                else:
                    cursor.execute(
                        "INSERT INTO users (user_id, wallet, address, balance) VALUES (%s, %s, %s, %s)",
                        (user_id, None, None, 0.0)
                    )
                    logger.info(f"Пользователь {user_id} создан без кошелька")

            self.connection.commit()
        except Error as e:
            logger.error(f"Ошибка обновления кошелька пользователя {user_id}: {e}")

    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Получение информации о пользователе"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM users WHERE user_id = %s",
                (user_id,)
            )
            result = cursor.fetchone()
            return result
        except Error as e:
            logger.error(f"Ошибка получения пользователя {user_id}: {e}")
            return None

    def update_user_balance(self, user_id: int, amount: float):
        """Обновление баланса пользователя"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE users SET balance = balance + %s WHERE user_id = %s",
                (amount, user_id)
            )
            self.connection.commit()
            logger.info(f"Баланс пользователя {user_id} обновлен на {amount:.6f} TON")
            return True
        except Error as e:
            logger.error(f"Ошибка обновления баланса пользователя {user_id}: {e}")
            self.connection.rollback()
            return False

    def get_user_balance(self, user_id: int) -> Optional[float]:
        """Получение баланса пользователя"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT balance FROM users WHERE user_id = %s",
                (user_id,)
            )
            result = cursor.fetchone()
            return float(result['balance']) if result else None
        except Error as e:
            logger.error(f"Ошибка получения баланса пользователя {user_id}: {e}")
            return None

    # ========== TRANSACTIONS TABLE METHODS ==========
    def add_transaction(self, user_id: int, amount: float, tx_hash: str, comment: str, status: str = 'completed'):
        """Добавление транзакции в историю"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO transactions (user_id, amount, tx_hash, comment, status) VALUES (%s, %s, %s, %s, %s)",
                (user_id, amount, tx_hash, comment, status)
            )
            self.connection.commit()
            logger.info(f"Транзакция добавлена: user_id={user_id}, amount={amount}, hash={tx_hash}")
            return True
        except Error as e:
            logger.error(f"Ошибка добавления транзакции: {e}")
            self.connection.rollback()
            return False

    def get_user_transactions(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Получение истории транзакций пользователя"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT amount, tx_hash, comment, status, created_at 
                FROM transactions 
                WHERE user_id = %s 
                ORDER BY created_at DESC 
                LIMIT %s
            """, (user_id, limit))

            transactions = cursor.fetchall()
            return transactions
        except Error as e:
            logger.error(f"Ошибка получения истории транзакций пользователя {user_id}: {e}")
            return []

    def is_transaction_exists(self, tx_hash: str) -> bool:
        """Проверяет, существует ли транзакция с таким хэшем"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT id FROM transactions WHERE tx_hash = %s", (tx_hash,))
            return cursor.fetchone() is not None
        except Error as e:
            logger.error(f"Ошибка проверки существования транзакции: {e}")
            return False

    # ========== PROCESSED TRANSACTIONS TABLE METHODS ==========
    def is_transaction_processed(self, tx_hash: str) -> bool:
        """Проверяет, была ли транзакция уже обработана"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT tx_hash FROM processed_transactions WHERE tx_hash = %s", (tx_hash,))
            return cursor.fetchone() is not None
        except Error as e:
            logger.error(f"Ошибка проверки транзакции: {e}")
            return False

    def mark_transaction_processed(self, tx_hash: str):
        """Помечает транзакцию как обработанную"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO processed_transactions (tx_hash) VALUES (%s) ON DUPLICATE KEY UPDATE processed_at = CURRENT_TIMESTAMP",
                (tx_hash,)
            )
            self.connection.commit()
        except Error as e:
            logger.error(f"Ошибка отметки транзакции: {e}")

    def get_processed_transactions(self) -> set:
        """Возвращает множество всех обработанных транзакций"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT tx_hash FROM processed_transactions")
            return {row[0] for row in cursor.fetchall()}
        except Error as e:
            logger.error(f"Ошибка получения обработанных транзакций: {e}")
            return set()

    def get_last_processed_lt(self) -> Optional[int]:
        """Получаем последний обработанный lt из базы данных"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT MAX(lt) as last_lt FROM (
                    SELECT CAST(SUBSTRING_INDEX(tx_hash, '_', 1) AS UNSIGNED) as lt
                    FROM processed_transactions 
                    WHERE tx_hash LIKE '%_%'
                ) as temp
            """)
            result = cursor.fetchone()
            return result[0] if result and result[0] else None
        except Exception as e:
            logger.error(f"Ошибка получения последнего lt: {e}")
            return None

    def close(self):
        """Закрытие соединения с базой данных"""
        if self.connection:
            self.connection.close()
            logger.info("Соединение с MySQL закрыто")


# Глобальный экземпляр базы данных
db = SyncDatabase()