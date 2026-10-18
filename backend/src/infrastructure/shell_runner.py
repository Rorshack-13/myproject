import asyncio
import logging
import os
import signal
from collections.abc import Sequence
from pathlib import Path

from src.application.commands import StepFailed

logger = logging.getLogger(__name__)

ENV_KEYS = ("PATH", "HOME", "LANG", "TZ", "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE")


def _env() -> dict[str, str]:
    return {key: os.environ[key] for key in ENV_KEYS if key in os.environ}


def _kill(proc: asyncio.subprocess.Process) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except ProcessLookupError:
        pass


async def _read_limited(
    stream: asyncio.StreamReader,
    limit: int = 65536,
) -> bytes:
    data = bytearray()

    while chunk := await stream.read(4096):
        remaining = limit - len(data)
        if remaining > 0:
            data.extend(chunk[:remaining])

    return bytes(data)


class ShellRunner:
    def __init__(self, scripts_dir: Path, timeout: float, bash_path: str = "bash") -> None:
        self._scripts_dir = scripts_dir.resolve()
        self._timeout = timeout
        self._bash = bash_path

    async def run(self, script: str, args: Sequence[str]) -> None:
        path = (self._scripts_dir / script).resolve()
        if not path.is_relative_to(self._scripts_dir) or not path.is_file():
            raise StepFailed("РЎРєСЂРёРїС‚ РЅРµ РЅР°Р№РґРµРЅ")

        command = (self._bash, path.relative_to(self._scripts_dir).as_posix(), *args)

        try:
            proc = await asyncio.create_subprocess_exec(
                *command,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
                cwd=self._scripts_dir,
                env=_env(),
                start_new_session=(os.name == "posix"),
            )
        except FileNotFoundError:
            logger.error("bash РЅРµ РЅР°Р№РґРµРЅ РІ PATH")
            raise StepFailed("bash РЅРµ РЅР°Р№РґРµРЅ") from None

        assert proc.stderr is not None
        stderr_task = asyncio.create_task(_read_limited(proc.stderr))

        try:
            await asyncio.wait_for(proc.wait(), timeout=self._timeout)
        except TimeoutError:
            _kill(proc)
            await proc.wait()
            stderr_task.cancel()
            await asyncio.gather(stderr_task, return_exceptions=True)
            logger.warning("timeout: %s", script)
            raise StepFailed("РџСЂРµРІРµСЂРµРЅРѕ РІСЂРµРјСЏ РІС‹РїРѕР»РЅРµРЅРёСЏ") from None
        except asyncio.CancelledError:
            _kill(proc)
            await proc.wait()
            stderr_task.cancel()
            await asyncio.gather(stderr_task, return_exceptions=True)
            raise

        try:
            stderr = await asyncio.wait_for(stderr_task, timeout=5)
        except TimeoutError:
            stderr_task.cancel()
            await asyncio.gather(stderr_task, return_exceptions=True)
            stderr = b""

        if proc.returncode != 0:
            message = stderr.decode("utf-8", "replace").replace("\n", " ").rstrip()
            logger.warning("failure: %s (РєРѕРґ %s): %s", script, proc.returncode, message)
            raise StepFailed(f"РЁР°Рі Р·Р°РІРµСЂС€РёР»СЃСЏ СЃ РєРѕРґРѕРј {proc.returncode}")

        logger.info("success: %s", script)
