# RTS Bush commands
Архитектура: Domain Driven Design

## Авторизация
- [JWT](https://www.jwt.io/)
- Роли
	- `COMMANDS` 

### Интерфейс
```ts
interface UserEntity {
	id: string
	email: string
	is_active: boolean
	deactivation_after: string | null
	rank: UserRank
	created_at: string
	updated_at: string
	roles: UserRole[]
}
```

## Ошибки
1. Подключение через backend к canary (WebSocket)
2. Вывод ошибок в frontend 
	С группировкой ошибок по коду и сортировка по уровню (Err -> Warn -> Info)
	![[Pasted image 20260922142544.png]]

## Команды
Команды это пошаговые скрипты, либо просто скрипты.

формат конфига `.toml`

1. Определить где будет лежать конфиг `backend/config/commands` и где скрипты `backend/scripts/{}`
2. Формат конфига должен поддерживать исполнение ПОШАГОВО
	```toml
	[script-name]
	
	[step1]
	...
	
	[step2]
	...
	```
3. Сами команды вызывают `bash` скрипты в определённом конфигом порядке
4. При выполнении надо следить за прогрессом выполнения и отрисовывать его

### Схема работы
```
POST Command -> Pending... -> Result

WS /commands/status -> messages (by command_name) -> UI
```

### Конфиг
```toml
[commands.name] # /backend/scripts/name.sh
active = true

[commands.name1]
active = true
steps = [
	'step1.sh', # /backend/scripts/name1/step1.sh
	'step2.sh'
]
```

**Надо придумать способ прокидывания параметров в команду, либо шаг** (`litestar --app-dir bush`)
Параметрам можно задать тип данных, имя и каком параметром это станет.
```
app_dir = {
	param: '--app-dir',
	type: 'string' | 'number' | 'boolean'
}
```

### Запуск 
```python
async def _run(
command: tuple[str, ...],
cwd: Path | None = None,
env: dict[str, str] | None = None,
) -> None:
proc = await asyncio.create_subprocess_exec(
	*command,
	stdout=asyncio.subprocess.PIPE,
	stderr=asyncio.subprocess.PIPE,
	cwd=cwd,
	env=env,
)
	try:
	
		_, stderr = await asyncio.wait_for(proc.communicate(), timeout=COMMAND_TIMEOUT)
	
	except TimeoutError:
		proc.kill()
		await proc.wait()
		logger.warning(f"timeout: {' '.join(command)}")
		raise InternalServerException(detail=f"failure: {command[0]}: timeout") from None
	
	  
	
	if proc.returncode != 0:
		message = stderr.decode("utf-8", "replace").replace("\n", " ").rstrip()
		logger.warning(f"failure: {' '.join(command)}: {message}")
		raise InternalServerException(detail=f"failure: {command[0]}: {message}")
	
	  
	
	logger.info(f"success: {' '.join(command)}")
```

Прокидывание `env`:
```python
def _env(home: Path | None = None) -> dict[str, str]:
	"""Дополняет PATH юнита системными каталогами: packSensors зовёт cp через шелл."""
	
	env = {**os.environ, "PATH": f"{os.environ.get('PATH', '')}:{SYSTEM_PATH}".lstrip(":")}
	
	if home is not None:
		env["HOME"] = str(home)
	
	  
	
	return env
```