import os
import asyncio
import base64
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_limiter import Limiter
from asgiref.wsgi import WsgiToAsgi
from tonsdk.boc import Cell
from tonsdk.contract.wallet import Wallets, WalletVersionEnum
from tonsdk.utils import to_nano, bytes_to_b64str
import aiohttp
import config
from database_sync import db
from liteserver_tracker import liteserver_tracker as transaction_tracker
from logger import logger


app = Flask(__name__, static_folder='static')
CORS(app)
asgi_app = WsgiToAsgi(app)


def get_user_id():
    """Получает user_id из разных источников"""
    try:
        if request.method == 'POST' and request.is_json:
            data = request.get_json()
            return str(data.get('user_id', 'unknown'))

        user_id = request.args.get('user_id')
        if user_id:
            return str(user_id)

        # Для других случаев
        return 'unknown'

    except Exception as e:
        logger.error(f"Ошибка получения user_id: {e}")
        return 'unknown'


limiter = Limiter(
    app=app,
    key_func=get_user_id,  
)

try:
    mnemonics = config.WALLET_MNEMONIC.split()
    version = WalletVersionEnum.v4r2

    mnemonics, pub_k, priv_k, wallet = Wallets.from_mnemonics(
        mnemonics=mnemonics,
        version=version,
        workchain=0
    )

    wallet_address = wallet.address.to_string(True, True, True)
    logger.info(f"Кошелек инициализирован: {wallet_address}")

except Exception as e:
    logger.error(f"Ошибка инициализации кошелька: {e}")
    wallet = None
    wallet_address = None


@app.route('/tonconnect-manifest.json')
def serve_manifest():
    try:
        return send_from_directory('.', 'tonconnect-manifest.json', mimetype='application/json')
    except Exception as e:
        logger.error(f"Manifest not found: {e}")
        return jsonify({"error": "Manifest not found"}), 404


async def get_seqno(wallet_address: str):
    """Получение текущего seqno кошелька"""
    try:
        async with aiohttp.ClientSession() as session:
            url = f'https://toncenter.com/api/v3/wallet?address={wallet_address}'
            async with session.get(url) as resp:
                data = await resp.json()
                return 0 if data.get('status') == 'uninit' else data.get('seqno', 0)
    except Exception as e:
        logger.error(f"Error getting seqno: {e}")
        return 0


async def send_boc(boc: str):
    """Отправка BOC в сеть через TON Center API"""
    try:
        async with aiohttp.ClientSession() as session:
            url = 'https://toncenter.com/api/v3/message'
            async with session.post(url, json={"boc": boc}) as resp:
                if resp.status == 200:
                    logger.info("Транзакция успешно отправлена")
                    return True
                else:
                    logger.error(f"Ошибка отправки транзакции: {resp.status}")
                    return False
    except Exception as e:
        logger.error(f"Ошибка отправки BOC: {e}")
        return False


async def withdraw_ton(recipient_address: str, amount: float):
    """Функция вывода TON на указанный адрес"""
    try:
        if not wallet:
            raise Exception("Кошелек не инициализирован")

        seqno = await get_seqno(wallet_address)
        logger.info(f"Current seqno: {seqno}")

        # Конвертируем сумму в nanoTON
        amount_nano = to_nano(amount - 0.005, 'ton')

        # Создаем сообщение для перевода
        query = wallet.create_transfer_message(
            to_addr=recipient_address,
            amount=amount_nano,
            seqno=seqno,
            payload=None
        )

        # Конвертируем сообщение в BOC
        boc = bytes_to_b64str(query["message"].to_boc(False))
        logger.info("BOC generated successfully")

        success = await send_boc(boc)
        return success

    except Exception as e:
        logger.error(f"Ошибка при создании транзакции: {e}")
        return False


@app.route('/withdraw', methods=['POST'])
@limiter.limit("5 per minute")
def handle_withdraw():
    """Flask обработчик для вывода средств"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        amount = float(data.get('amount'))

        if not user_id or amount <= 0:
            logger.warning(f"Invalid user_id or amount: user_id={user_id}, amount={amount}")
            return jsonify({"status": "error", "message": "Invalid user_id or amount"}), 400

        user_data = db.get_user(int(user_id))
        if not user_data or not user_data['address']:
            logger.warning(f"User wallet not connected: user_id={user_id}")
            return jsonify({"status": "error", "message": "User wallet not connected"}), 400

        recipient_address = user_data['address']

        if user_data['balance'] < amount:
            logger.warning(f"Insufficient balance: user_id={user_id}, balance={user_data['balance']}, amount={amount}")
            return jsonify({"status": "error", "message": "Insufficient balance"}), 400

        if amount < config.MIN_WITHDRAWAL_AMOUNT:
            logger.warning(f"Min withdrawal amount not met: user_id={user_id}, amount={amount}")
            return jsonify({
                "status": "error",
                "message": f"Минимальная сумма вывода: {config.MIN_WITHDRAWAL_AMOUNT} TON"
            }), 400

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        success = loop.run_until_complete(withdraw_ton(recipient_address, amount))
        loop.close()

        if success:
            # Обновляем баланс пользователя
            db.update_user_balance(int(user_id), -amount)

            # Добавляем запись в историю транзакций
            db.add_transaction(int(user_id), -amount, 'withdrawal_success', 'Вывод средств', 'completed')

            logger.info(f"Withdrawal successful: user_id={user_id}, amount={amount}")
            return jsonify({
                "status": "success",
                "message": f"Withdrawal of {amount} TON initiated"
            })
        else:
            logger.error(f"Failed to send transaction: user_id={user_id}, amount={amount}")
            return jsonify({"status": "error", "message": "Failed to send transaction"}), 500

    except Exception as e:
        logger.error(f"Ошибка обработки вывода: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/generate-payload')
def generate_payload():
    """Генерация payload с комментарием для транзакции"""
    try:
        user_id = request.args.get('user_id')
        amount = request.args.get('amount')

        if not user_id:
            logger.warning("User ID required for payload generation")
            return jsonify({"status": "error", "message": "User ID required"}), 400

        # Создаем комментарий с user_id
        comment = f"user_id:{user_id}"
        if amount:
            comment = f"user_id:{user_id};amount:{amount}"

        cell = Cell()
        cell.bits.write_uint(0, 32)  # opcode для комментария
        cell.bits.write_string(comment)  # текст комментария

        # Конвертируем в BOC и затем в base64
        boc_bytes = cell.to_boc(False)
        payload_b64 = base64.b64encode(boc_bytes).decode('utf-8')

        logger.info(f"Сгенерирован payload для user_id: {user_id}")
        logger.debug(f"BOC: {payload_b64}")

        return jsonify({
            "status": "success",
            "payload": payload_b64,
            "comment": comment,
            "user_id": user_id
        })

    except Exception as e:
        logger.error(f"Ошибка генерации payload: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get-config')
def get_config():
    """Получение конфигурации для WebApp"""
    try:
        return jsonify({
            "status": "success",
            "wallet_address": config.WALLET_ADDRESS,
            "min_withdrawal_amount": config.MIN_WITHDRAWAL_AMOUNT
        })
    except Exception as e:
        logger.error(f"Ошибка получения конфигурации: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/')
def serve_webapp():
    return send_from_directory('static', 'index.html')


@app.route('/ton-status')
def ton_status():
    user_id = request.args.get('user_id')
    logger.info(f"Запрос статуса TON подключения для пользователя: {user_id}")

    if not user_id:
        logger.warning("User ID required for ton-status")
        return jsonify({"status": "error", "message": "User ID required"}), 400

    try:
        user_data = db.get_user(int(user_id))
        if user_data:
            connected = user_data['address'] is not None
            logger.debug(f"User status: user_id={user_id}, connected={connected}")
            return jsonify({
                "status": "success",
                "connected": connected,
                "address": user_data['address'],
                "wallet": user_data['wallet']
            })
        else:
            logger.debug(f"User not found: user_id={user_id}")
            return jsonify({
                "status": "success",
                "connected": False,
                "address": None,
                "wallet": None
            })
    except Exception as e:
        logger.error(f"Ошибка в ton-status: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/force-disconnect', methods=['POST'])
def force_disconnect():
    try:
        data = request.get_json()
        user_id = data.get('user_id')

        if not user_id:
            logger.warning("User ID required for force-disconnect")
            return jsonify({"status": "error", "message": "User ID required"}), 400

        user_id_int = int(user_id)
        db.update_wallet_info(user_id_int, None, None)

        logger.info(f"Принудительное отключение для пользователя {user_id}")
        return jsonify({"status": "success", "message": "Force disconnected"})

    except Exception as e:
        logger.error(f"Ошибка принудительного отключения: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/save-wallet', methods=['POST'])
def save_wallet():
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        wallet_name = data.get('wallet_name')
        address = data.get('address')

        if not user_id or not address:
            logger.warning(f"Missing required fields: user_id={user_id}, address={address}")
            return jsonify({"status": "error", "message": "Missing required fields"}), 400

        logger.info(f"Сохранение кошелька: user_id={user_id}, wallet={wallet_name}, address={address}")
        db.update_wallet_info(int(user_id), wallet_name, address)

        return jsonify({"status": "success", "message": "Wallet saved"})

    except Exception as e:
        logger.error(f"Ошибка сохранения кошелька: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/handle-callback')
def handle_callback():
    try:
        logger.info("Обработка callback от TON Connect")
        logger.debug(f"Параметры: {dict(request.args)}")

        user_id = request.args.get('user_id')
        wallet_name = request.args.get('wallet_name')
        address = request.args.get('address')

        if user_id and address:
            logger.info(f"Получены данные: user_id={user_id}, wallet={wallet_name}, address={address}")
            db.update_wallet_info(int(user_id), wallet_name or 'Unknown', address)
            return jsonify({"status": "success", "message": "Callback processed"})
        else:
            logger.warning("Missing data in callback")
            return jsonify({"status": "error", "message": "Missing data"}), 400

    except Exception as e:
        logger.error(f"Ошибка обработки callback: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get-balance')
def get_balance():
    """Автоматическое получение баланса пользователя"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            logger.warning("User ID required for get-balance")
            return jsonify({"status": "error", "message": "User ID required"}), 400

        user_data = db.get_user(int(user_id))
        if user_data:
            logger.debug(f"Balance retrieved: user_id={user_id}, balance={user_data['balance']}")
            return jsonify({
                "status": "success",
                "balance": float(user_data['balance']),
                "address": user_data['address']
            })
        else:
            logger.warning(f"User not found: user_id={user_id}")
            return jsonify({"status": "error", "message": "User not found"}), 404

    except Exception as e:
        logger.error(f"Ошибка получения баланса: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get-balance-manual')
@limiter.limit("5 per minute")
def get_balance_manual():
    """Получение баланса пользователя по кнопке"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            logger.warning("User ID required for get-balance-manual")
            return jsonify({"status": "error", "message": "User ID required"}), 400

        user_data = db.get_user(int(user_id))
        if user_data:
            logger.debug(f"Manual balance retrieved: user_id={user_id}, balance={user_data['balance']}")
            return jsonify({
                "status": "success",
                "balance": float(user_data['balance']),
                "address": user_data['address']
            })
        else:
            logger.warning(f"User not found for manual balance: user_id={user_id}")
            return jsonify({"status": "error", "message": "User not found"}), 404

    except Exception as e:
        logger.error(f"Ошибка получения баланса (manual): {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/transaction-history')
def transaction_history():
    """Получение истории транзакций"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            logger.warning("User ID required for transaction-history")
            return jsonify({"status": "error", "message": "User ID required"}), 400

        transactions = db.get_user_transactions(int(user_id), 50)
        logger.debug(f"Transaction history retrieved: user_id={user_id}, count={len(transactions)}")

        return jsonify({
            "status": "success",
            "transactions": transactions
        })

    except Exception as e:
        logger.error(f"Ошибка получения истории транзакций: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/icon.png')
def serve_icon():
    try:
        return send_from_directory('.', 'icon.png', mimetype='image/png')
    except Exception as e:
        logger.error(f"Icon not found: {e}")
        return "Icon not found", 404


@app.route('/terms')
def terms():
    return "Terms of Service"


@app.route('/privacy')
def privacy():
    return "Privacy Policy"


def initialize_app(app):
    with app.app_context():
        os.makedirs('storage', exist_ok=True)
        logger.info("Приложение инициализировано")

        # Запускаем трекер транзакций
        transaction_tracker.start()
        logger.info("Трекер транзакций MAINNET запущен")



if __name__ == '__main__':
    import uvicorn
    initialize_app(app)
    logger.info("Запускаем сервер на порту 5000...")
    uvicorn.run(asgi_app, host="0.0.0.0", port=5000)