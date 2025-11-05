import asyncio
import threading
import time
import hashlib
import binascii
from pytoniq import LiteClient
from pytoniq_core import Cell, Address
import config
from database_sync import db
from logger import logger


class LiteServerTracker:
    def __init__(self):
        self.client = None
        self.running = False
        self.last_processed_lt = None

    async def initialize(self):
        """Инициализация LiteClient для MAINNET"""
        try:
            import requests
            response = requests.get("https://ton.org/global.config.json")
            liteserver_config = response.json()

            self.client = LiteClient.from_config(liteserver_config)
            await self.client.connect()
            logger.info("Подключение к LiteServer MAINNET установлено")

            # Загружаем последний обработанный lt из БД через метод базы данных
            self.last_processed_lt = db.get_last_processed_lt()
            logger.info(f"Последний обработанный lt: {self.last_processed_lt}")

            return True
        except Exception as e:
            logger.error(f"Ошибка подключения к LiteServer: {e}")
            return False

    def decode_comment(self, message_cell: Cell) -> str:
        """Декодирование комментария из сообщения"""
        try:
            if not message_cell:
                return ""

            # Получаем BOC в виде байтов
            boc_bytes = message_cell.to_boc(False)
            hex_data = binascii.hexlify(boc_bytes).decode()

            # Ищем начало комментария после opcode
            opcode_end = hex_data.find("00000000")
            if opcode_end != -1:
                comment_start = opcode_end + 8  # Пропускаем "00000000"
                comment_hex = hex_data[comment_start:]

                try:
                    comment_bytes = bytes.fromhex(comment_hex)
                    comment = comment_bytes.decode('utf-8')
                    return comment
                except:
                    pass

            return ""

        except Exception as e:
            logger.error(f"Ошибка декодирования комментария: {e}")
            return ""

    def extract_user_id_from_comment(self, comment: str) -> int:
        """Извлечение user_id из комментария"""
        try:
            if comment and 'user_id:' in comment:
                parts = comment.split('user_id:')
                if len(parts) > 1:
                    user_id_str = parts[1].split()[0].split(';')[0]
                    return int(user_id_str)
            return None
        except Exception as e:
            logger.error(f"Ошибка извлечения user_id из комментария: {e}")
            return None

    def get_transaction_hash(self, transaction):
        """Генерация хэша транзакции"""
        try:
            # Используем lt + prev_trans_hash для уникального идентификатора
            prev_trans_hash_hex = binascii.hexlify(transaction.prev_trans_hash).decode()
            hash_data = f"{transaction.lt}_{prev_trans_hash_hex}"
            return hashlib.sha256(hash_data.encode()).hexdigest()
        except Exception as e:
            logger.error(f"Ошибка генерации хэша транзакции: {e}")
            return None

    async def check_transactions(self):
        """Проверка только НОВЫХ транзакций для MAINNET"""
        if not self.client:
            if not await self.initialize():
                return False

        try:
            your_wallet = Address(config.WALLET_ADDRESS)

            # Загружаем транзакции (50 последних)
            transactions = await self.client.get_transactions(your_wallet, count=50)

            if transactions is None or len(transactions) == 0:
                logger.info("Нет транзакций для обработки")
                return True

            new_transactions_found = False
            current_max_lt = self.last_processed_lt  # Начинаем с текущего значения

            logger.debug(f"Проверяем транзакции. Last LT: {self.last_processed_lt}")

            for transaction in transactions:
                # Пропускаем уже обработанные транзакции (если last_processed_lt не None)
                if self.last_processed_lt is not None and transaction.lt <= self.last_processed_lt:
                    # Достигли уже обработанных транзакций - выходим из цикла
                    logger.debug(f"Достигли обработанных транзакций (lt={transaction.lt} <= {self.last_processed_lt})")
                    break

                # Обрабатываем только новые транзакции
                tx_hash = self.get_transaction_hash(transaction)
                if not tx_hash:
                    continue

                # Дополнительная проверка через базу данных
                if db.is_transaction_processed(tx_hash):
                    continue

                logger.info(f"Обрабатываем новую транзакцию lt={transaction.lt}")

                # ОБРАБАТЫВАЕМ ИСХОДЯЩИЕ ТРАНЗАКЦИИ (ВЫВОД СРЕДСТВ)
                if hasattr(transaction, 'out_msgs') and transaction.out_msgs:
                    for out_msg in transaction.out_msgs:
                        if (hasattr(out_msg, 'info') and out_msg.info and
                                hasattr(out_msg.info, 'src') and
                                str(out_msg.info.src) == str(your_wallet)):

                            # Получаем сумму исходящей транзакции
                            amount = 0
                            if hasattr(out_msg.info, 'value') and out_msg.info.value:
                                value_obj = out_msg.info.value
                                if hasattr(value_obj, 'grams'):
                                    nano_amount = value_obj.grams
                                    if isinstance(nano_amount, int):
                                        amount = nano_amount / 1e9

                            logger.info(f"Исходящая транзакция (вывод): {amount:.6f} TON, lt: {transaction.lt}")

                            db.mark_transaction_processed(tx_hash)
                            new_transactions_found = True
                            continue

                # ОБРАБАТЫВАЕМ ВХОДЯЩИЕ ТРАНЗАКЦИИ (ПОПОЛНЕНИЯ)
                if hasattr(transaction, 'in_msg') and transaction.in_msg:
                    in_msg = transaction.in_msg

                    # Проверяем, что это входящая транзакция на наш кошелек
                    if (hasattr(in_msg, 'info') and in_msg.info and
                            hasattr(in_msg.info, 'dest') and
                            str(in_msg.info.dest) == str(your_wallet)):

                        # Правильное получение суммы из CurrencyCollection
                        amount = 0
                        if hasattr(in_msg.info, 'value') and in_msg.info.value:
                            value_obj = in_msg.info.value
                            if hasattr(value_obj, 'grams'):
                                nano_amount = value_obj.grams
                                if isinstance(nano_amount, int):
                                    amount = nano_amount / 1e9

                        logger.info(f"Входящая транзакция: {amount:.6f} TON, lt: {transaction.lt}")

                        # Пытаемся извлечь комментарий из body
                        comment = ""
                        user_id = None

                        if hasattr(in_msg, 'body') and in_msg.body:
                            comment = self.decode_comment(in_msg.body)
                            user_id = self.extract_user_id_from_comment(comment)

                            logger.debug(f"Комментарий: '{comment}'")
                            logger.debug(f"User ID: {user_id}")

                        if user_id and amount > 0:
                            self.update_user_balance(user_id, amount, tx_hash, comment)
                            new_transactions_found = True
                            db.mark_transaction_processed(tx_hash)

                        else:
                            if amount > 0:
                                logger.warning(f"Транзакция без user_id: '{comment}'")
                                db.mark_transaction_processed(tx_hash)
                            else:
                                logger.warning(f"Транзакция с нулевой суммой: {amount}")

                # Обновляем максимальный lt
                if current_max_lt is None or transaction.lt > current_max_lt:
                    current_max_lt = transaction.lt

            # Обновляем последний обработанный lt
            if current_max_lt is not None and current_max_lt != self.last_processed_lt:
                old_lt = self.last_processed_lt
                self.last_processed_lt = current_max_lt
                logger.info(f"Обновлен last_processed_lt: {old_lt} → {current_max_lt}")

            if not new_transactions_found:
                if self.last_processed_lt is None:
                    logger.info("Первый запуск: транзакции есть, но все уже обработаны в БД")
                    # Устанавливаем last_processed_lt на самую новую транзакцию
                    newest_transaction = transactions[0]  # Самая новая
                    self.last_processed_lt = newest_transaction.lt
                    logger.info(f"Установлен last_processed_lt: {self.last_processed_lt}")
                else:
                    logger.info("Новых транзакций не найдено")

            return True

        except Exception as e:
            logger.error(f"Ошибка при проверке транзакций: {e}")
            await self.client.close()
            self.client = None
            return False

    def update_user_balance(self, user_id: int, amount: float, tx_hash: str, comment: str):
        """Обновление баланса пользователя в базе данных"""
        try:
            # Проверяем существование пользователя
            user_data = db.get_user(user_id)
            if not user_data:
                logger.warning(f"Пользователь {user_id} не найден в базе, создаем...")
                db.add_user(user_id)
                db.update_user_balance(user_id, amount)
            else:
                db.update_user_balance(user_id, amount)

            # Проверяем, что транзакция еще не была добавлена
            if not db.is_transaction_exists(tx_hash):
                # Записываем транзакцию только если ее еще нет
                db.add_transaction(user_id, amount, tx_hash, comment, 'completed')

            logger.info(f"Баланс пользователя {user_id} увеличен на {amount:.6f} TON")

        except Exception as e:
            logger.error(f"Ошибка обновления баланса: {e}")
            db.connection.rollback()

    async def tracking_loop(self):
        """Основной цикл отслеживания для MAINNET"""
        while self.running:
            try:
                logger.debug(f"Проверяем новые транзакции MAINNET... {time.strftime('%H:%M:%S')}")
                success = await self.check_transactions()
                if not success:
                    logger.warning("Переинициализация клиента...")
                    await asyncio.sleep(5)
                    continue

                await asyncio.sleep(15)

            except Exception as e:
                logger.error(f"Ошибка в цикле отслеживания: {e}")
                await asyncio.sleep(30)

    def start(self):
        """Запуск отслеживания"""
        self.running = True

        def run_tracker():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            try:
                loop.run_until_complete(self.tracking_loop())
            except Exception as e:
                logger.error(f"Критическая ошибка трекера: {e}")
            finally:
                loop.close()

        thread = threading.Thread(target=run_tracker, daemon=True)
        thread.start()
        logger.info("Запущено отслеживание НОВЫХ транзакций MAINNET")


# Глобальный экземпляр трекера
liteserver_tracker = LiteServerTracker()