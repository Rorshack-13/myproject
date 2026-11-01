import asyncio
import logging
from collections import OrderedDict
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from src.domain.commands import Command, CommandRun

logger = logging.getLogger(__name__)


class CommandNotFound(Exception):
    pass


class CommandBusy(Exception):
    pass


class StepFailed(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason: str = reason


class StepRunner(Protocol):
    async def run(self, script: str, args: Sequence[str]) -> None: ...


class CommandRegistry:
    def __init__(self, commands: dict[str, Command]) -> None:
        self._commands: dict[str, Command] = commands

    def get(self, name: str) -> Command | None:
        command: Command | None = self._commands.get(name)
        return command if command is not None and command.active else None

    def active(self) -> list[Command]:
        return [c for c in self._commands.values() if c.active]


class RunHub:
    def __init__(self, keep: int = 100) -> None:
        self._keep: int = keep
        self._runs: OrderedDict[UUID, CommandRun] = OrderedDict()
        self._subscribers: set[asyncio.Queue[CommandRun]] = set()

    def register(self, run: CommandRun) -> None:
        self._runs[run.id] = run
        for run_id in list(self._runs):
            if len(self._runs) <= self._keep:
                break
            if not self._runs[run_id].is_active:
                del self._runs[run_id]

    def active_for(self, name: str) -> bool:
        return any(r.command_name == name and r.is_active for r in self._runs.values())

    def publish(self, run: CommandRun) -> None:
        for queue in self._subscribers:
            try:
                queue.put_nowait(run)
            except asyncio.QueueFull:
                logger.warning("Очередь подписчика переполнена")

    def snapshot(self, command: str | None = None) -> list[CommandRun]:
        return [r for r in self._runs.values() if command is None or r.command_name == command]

    def subscribe(self) -> asyncio.Queue[CommandRun]:
        queue: asyncio.Queue[CommandRun] = asyncio.Queue(maxsize=1000)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[CommandRun]) -> None:
        self._subscribers.discard(queue)


class RunCommandUseCase:
    def __init__(self, registry: CommandRegistry, runner: StepRunner, hub: RunHub) -> None:
        self._registry: CommandRegistry = registry
        self._runner: StepRunner = runner
        self._hub: RunHub = hub
        self._tasks: set[asyncio.Task[None]] = set()
        self._slots: asyncio.Semaphore = asyncio.Semaphore(3)

    def start(self, name: str, values: dict[str, object], user_id: UUID) -> CommandRun:
        # Здесь нет await: проверка занятости и регистрация запуска идут без прерываний,
        # поэтому двойной клик не запустит команду дважды.
        command = self._registry.get(name)
        if command is None:
            raise CommandNotFound()
        args = command.build_args(values)
        if self._hub.active_for(name):
            raise CommandBusy()

        run = CommandRun.create(command, user_id, datetime.now(UTC))
        self._hub.register(run)
        logger.info("run %s: command=%s user=%s args=%s", run.id, name, user_id, args)

        task = asyncio.create_task(self._execute(run, command, args))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return run

    async def _execute(self, run: CommandRun, command: Command, args: list[str]) -> None:
        async with self._slots:
            await self._execute_locked(run, command, args)

    async def _execute_locked(self, run: CommandRun, command: Command, args: list[str]) -> None:
        run.start()
        self._hub.publish(run)
        try:
            for index, script in enumerate(command.scripts):
                run.step_started(index)
                self._hub.publish(run)
                try:
                    await self._runner.run(script, args)
                except StepFailed as e:
                    logger.warning("run %s: шаг %s: %s", run.id, script, e.reason)
                    run.fail(e.reason, datetime.now(UTC))
                    return
                run.step_succeeded(index)
                self._hub.publish(run)
            run.finish(datetime.now(UTC))
        except asyncio.CancelledError:
            run.fail("Сервер остановлен", datetime.now(UTC))
            raise
        except Exception:
            logger.exception("run %s: непредвиденная ошибка", run.id)
            run.fail("Внутренняя ошибка", datetime.now(UTC))
        finally:
            self._hub.publish(run)

    async def shutdown(self) -> None:
        tasks = list(self._tasks)

        for task in tasks:
            _ = task.cancel()

        _ = await asyncio.gather(*tasks, return_exceptions=True)