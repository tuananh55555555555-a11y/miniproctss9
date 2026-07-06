from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal
from datetime import datetime, timezone

app = FastAPI(title="Team Task Manager API")

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

def current_time():
    return datetime.now(timezone.utc).isoformat()

def response_data(status_code, message, data, error, path):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": current_time(),
        "path": path
    }

class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)

    @field_validator("assignee")
    def validate_assignee(cls, value):
        value = value.strip()
        if value == "":
            raise ValueError("Assignee không được để trống")
        return value


class TaskStatusUpdateSchema(BaseModel):
    status: Literal["todo", "in_progress", "done"]

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=response_data(
            422,
            "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            None,
            "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            request.url.path
        )
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):

    if exc.status_code == 400:
        message = "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!"
        error = exc.detail

    elif exc.status_code == 404:
        message = "Lỗi: Không tìm thấy công việc!"
        error = exc.detail

    else:
        message = "Có lỗi xảy ra!"
        error = exc.detail

    return JSONResponse(
        status_code=exc.status_code,
        content=response_data(
            exc.status_code,
            message,
            None,
            error,
            request.url.path
        )
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=response_data(
            500,
            "Lỗi hệ thống!",
            None,
            "ERR-500: Internal Server Error.",
            request.url.path
        )
    )

def calculate_team_metrics():

    total_tasks = len(tasks_db)

    completed_tasks = 0

    for task in tasks_db:
        if task["status"] == "done":
            completed_tasks += 1

    if total_tasks == 0:
        completion_rate = 0
    else:
        completion_rate = completed_tasks / total_tasks * 100

    return (
        total_tasks,
        completed_tasks,
        completion_rate
    )

@app.get("/tasks")
def get_all_tasks(status: Optional[str] = Query(default=None)):

    data = tasks_db

    if status is not None:
        data = [task for task in tasks_db if task["status"] == status]

    return response_data(
        200,
        "Lấy danh sách công việc thành công!",
        data,
        None,
        "/tasks"
    )


@app.post("/tasks", status_code=201)
def create_task(task_in: TaskCreateSchema):

    for task in tasks_db:
        if task["title"] == task_in.title:
            raise HTTPException(
                status_code=400,
                detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
            )

    if len(tasks_db) == 0:
        new_id = 1
    else:
        new_id = max(task["id"] for task in tasks_db) + 1

    new_task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": current_time()
    }

    tasks_db.append(new_task)

    return response_data(
        201,
        "Khởi tạo công việc mới thành công!",
        new_task,
        None,
        "/tasks"
    )


@app.put("/tasks/{task_id}")
def update_task_status(task_id: int, status_in: TaskStatusUpdateSchema):

    for task in tasks_db:

        if task["id"] == task_id:

            if task["status"] == "done":
                raise HTTPException(
                    status_code=400,
                    detail="ERR-TASK-04: Task already completed. Cannot rollback status."
                )

            task["status"] = status_in.status

            return response_data(
                200,
                "Cập nhật tiến độ công việc thành công!",
                task,
                None,
                f"/tasks/{task_id}"
            )

    raise HTTPException(
        status_code=404,
        detail="ERR-TASK-03: Task not found."
    )


@app.get("/tasks/analytics/dashboard")
def get_dashboard_analytics():

    total_tasks, completed_tasks, completion_rate = calculate_team_metrics()

    data = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate_percentage": completion_rate
    }

    return response_data(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data,
        None,
        "/tasks/analytics/dashboard"
    )