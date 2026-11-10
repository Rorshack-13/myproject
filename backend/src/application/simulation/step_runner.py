from collections.abc import Sequence

from src.application.commands import StepFailed
from src.application.robot_service import RobotService, SimulationDisabled
from src.application.simulation.robot_simulation import RobotBusy

SIMULATED_SCRIPTS = frozenset(
    {
        "robot-move.sh",
        "robot-turn.sh",
        "robot-patrol/forward.sh",
        "robot-patrol/turn.sh",
        "robot-patrol/return.sh",
    }
)


class SimulationStepRunner:
    def __init__(self, robot: RobotService) -> None:
        self._robot = robot

    @staticmethod
    def supports(script: str) -> bool:
        return script in SIMULATED_SCRIPTS

    async def run(self, script: str, args: Sequence[str]) -> None:
        try:
            match script:
                case "robot-move.sh":
                    await self._robot.move(float(self._get_value(args, "--distance")))
                case "robot-turn.sh":
                    await self._robot.turn(float(self._get_value(args, "--angle")))
                case "robot-patrol/forward.sh" | "robot-patrol/return.sh":
                    await self._robot.move(2)
                case "robot-patrol/turn.sh":
                    await self._robot.turn(90)
                case _:
                    raise StepFailed(f"Скрипт не поддерживается симуляцией: {script}")
        except (ValueError, RobotBusy, SimulationDisabled) as e:
            raise StepFailed(str(e)) from e

    @staticmethod
    def _get_value(args: Sequence[str], flag: str) -> str:
        for arg in args:
            if arg.startswith(f"{flag}="):
                return arg.partition("=")[2]

        raise ValueError(f"Не найден аргумент {flag}")