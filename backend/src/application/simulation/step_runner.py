from collections.abc import Sequence

from src.application.robot_service import RobotService


class SimulationStepRunner:
    def __init__(self, robot: RobotService) -> None:
        self._robot = robot

    async def run(self, script: str, args: Sequence[str]) -> None:
        if script == "robot-move.sh":
            distance = self._get_value(args, "--distance")
            await self._robot.move(float(distance))

        elif script == "robot-turn.sh":
            angle = self._get_value(args, "--angle")
            await self._robot.turn(float(angle))

        elif script.endswith("/forward.sh"):
            await self._robot.move(2)

        elif script.endswith("/turn.sh"):
            await self._robot.turn(90)

        elif script.endswith("/return.sh"):
            await self._robot.move(2)

        else:
            raise ValueError(f"Неизвестный скрипт симуляции: {script}")

    @staticmethod
    def _get_value(args: Sequence[str], flag: str) -> str:
        for arg in args:
            if arg.startswith(f"{flag}="):
                return arg.partition("=")[2]

        raise ValueError(f"Не найден аргумент {flag}")