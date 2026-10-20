import asyncio
import random
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from src.domain.errors import ErrorLevel, RobotError

SAMPLES = [
    ("1.0.B1.2", ErrorLevel.ERR, "Navigation", "Потеряна локализация на карте"),
    ("1.0.B1.5", ErrorLevel.WARN, "Navigation", "Отклонение от маршрута больше 0.3 м"),
    ("4.1.10.0", ErrorLevel.ERR, "Lidar", "Нет данных от переднего лидара"),
    ("4.1.10.3", ErrorLevel.WARN, "Lidar", "Загрязнение окна сенсора"),
    ("8.2.05.1", ErrorLevel.WARN, "Battery", "Температура батареи 52 °C"),
    ("8.2.05.9", ErrorLevel.INFO, "Battery", "Начата зарядка"),
    ("9.0.01.0", ErrorLevel.INFO, "Network", "Соединение с сервером восстановлено"),
    ("9.0.01.4", ErrorLevel.WARN, "Network", "Потеря пакетов 12%"),
    ("6.3.22.0", ErrorLevel.ERR, "Gripper", "Захват не раскрылся за 5 секунд"),
    ("6.3.22.6", ErrorLevel.INFO, "Gripper", "Калибровка захвата завершена"),
]


class FakeCanaryGateway:
    async def send(self, error: RobotError) -> None:
        return None

    async def listen(self) -> AsyncIterator[RobotError]:
        while True:
            await asyncio.sleep(2)
            code, level, system, message = random.choice(SAMPLES)
            yield RobotError(
                robot_id=str(random.randint(1, 3)),
                code=code,
                level=level,
                message=message,
                occurred_at=datetime.now(UTC),
                system=system,
            )