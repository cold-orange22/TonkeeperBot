export default async (req, res) => {
    try {
        const response = await fetch('https://https://tonkeeper-bot.vercel.app/create_invoice', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(req.body)
        });
        const data = await response.json();
        res.status(response.status).json(data);
    } catch (error) {
        res.status(500).json({ error: "Ошибка соединения" });
    }
}