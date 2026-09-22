from litestar import Litestar, get, post
from litestar.config.cors import CORSConfig
from litestar.exceptions import NotFoundException
from msgspec import Struct

from src.config import settings


class TaskIn(Struct):
    title: str


class Task(Struct):
    id: int
    title: str
    done: bool


tasks: list[Task] = [
    Task(id=1, title="Настроить backend", done=True),
    Task(id=2, title="Настроить frontend", done=False),
]
next_id = 3


@get("/")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings["app"]["name"]}


@get("/tasks")
async def list_tasks() -> list[Task]:
    return tasks


@post("/tasks")
async def create_task(data: TaskIn) -> Task:
    global next_id
    task = Task(id=next_id, title=data.title, done=False)
    tasks.append(task)
    next_id += 1
    return task


@get("/tasks/{task_id:int}")
async def get_task(task_id: int) -> Task:
    for task in tasks:
        if task.id == task_id:
            return task
    raise NotFoundException(detail=f"������ � id={task_id} �� �������")


cors_config = CORSConfig(allow_origins=settings["cors"]["allowed_origins"])

app = Litestar(
    route_handlers=[health, list_tasks, create_task, get_task],
    cors_config=cors_config,
    debug=settings["app"]["debug"],
)