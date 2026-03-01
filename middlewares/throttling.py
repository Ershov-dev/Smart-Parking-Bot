import time
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import Message

class ThrottlingMiddleware(BaseMiddleware):
    """
    Простой антифлуд: 1 сообщение в 1 секунду от пользователя
    """
    def __init__(self, rate_limit: float = 1.0):
        self.rate_limit = rate_limit
        self.last_message: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        now = time.time()
        last = self.last_message.get(user_id, 0)

        if now - last < self.rate_limit:
            await event.answer("🚫 Слишком много сообщений! Подождите секунду.")
            return  # блокируем обработку

        self.last_message[user_id] = now
        return await handler(event, data)