export default async (req, res) => {
    // Разрешаем только POST-запросы
    if (req.method !== 'POST') {
        return res.status(405).json({ error: 'Method Not Allowed' });
    }

    try {
        // Получаем данные из тела запроса
        const { user_id, amount, ngrok_url = "https://5ac9bb26f97d.ngrok-free.app" } = req.body;

        // Валидация данных
        if (!user_id || !amount || isNaN(amount) {
            return res.status(400).json({ error: 'Invalid user_id or amount' });
        }

        // Отправляем запрос на ваш локальный сервер через ngrok
        const response = await fetch(`${ngrok_url}/create_invoice`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Verify': 'YOUR_SECRET_KEY'  // Замените на свой секретный ключ
            },
            body: JSON.stringify({
                user_id,
                amount: parseInt(amount)
            })
        });

        // Проверяем ответ от локального сервера
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();

        // Возвращаем результат клиенту
        return res.status(200).json(data);

    } catch (error) {
        console.error('Proxy error:', error);
        return res.status(500).json({
            error: 'Internal Server Error',
            details: error.message
        });
    }
}