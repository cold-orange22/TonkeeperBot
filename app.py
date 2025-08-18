from flask import Flask, request, jsonify, send_from_directory
from code import bot, process_payment
import os

app = Flask(__name__, static_folder='static')

WEBAPP_HOST = os.getenv('WEBAPP_HOST', '0.0.0.0')
WEBAPP_PORT = int(os.getenv('PORT', 5000))


@app.route('/')
def serve_index():
    return send_from_directory('static', 'index.html')


@app.route('/process_payment', methods=['POST'])
def handle_payment():
    data = request.json
    user_id = data.get('user_id')
    amount = data.get('amount')

    if not user_id or not amount:
        return jsonify({'status': 'error', 'message': 'Missing parameters'}), 400

    # Запускаем асинхронную задачу для обработки платежа
    import asyncio
    asyncio.create_task(process_payment(user_id, amount))

    return jsonify({'status': 'success'})


if __name__ == '__main__':
    app.run(host=WEBAPP_HOST, port=WEBAPP_PORT)