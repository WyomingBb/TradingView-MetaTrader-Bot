import httpx


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str):
        self.chat_id = chat_id
        self.url = f"https://api.telegram.org/bot{token}/sendMessage"

    async def send(self, text: str) -> None:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(self.url, json={"chat_id": self.chat_id, "text": text})
            response.raise_for_status()
