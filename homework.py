from fastapi import FastAPI, status, Request, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any, Literal
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from datetime import datetime, date

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z",
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z",
    },
]
app = FastAPI()


class BaseResponses(BaseModel):
    status_code: int
    message: str
    data: Optional[Any] | None = None
    error: Optional[str] | None = None
    timestamp: str
    path: str


class TaskCreateSchema(BaseModel):
    title: str = Field(min_length=3, max_length=100, description="Tiêu đề công việc")
    description: str = Field(min_length=1, description="Mô tả công việc")
    assignee: str = Field(description="Người được giao")
    priority: int = Field(ge=1, le=5, description="Mức độ ưu tiên từ 1 đến 5")
    status: str = Field(default="todo")

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Title phải có ít nhất 3 ký tự.")
        if len(value) > 100:
            raise ValueError("Title không được vượt quá 100 ký tự.")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("Description không được để trống.")
        return value

    @field_validator("assignee")
    @classmethod
    def validate_assignee(cls, value: str):
        value = " ".join(value.split())
        if not value:
            raise ValueError("Assignee không được để trống.")
        return value


class TaskStatusUpdateSchema(BaseModel):
    title: str = Field(min_length=3, max_length=100, description="Tiêu đề công việc")
    description: str = Field(min_length=1, description="Mô tả công việc")
    assignee: str = Field(description="Người được giao")
    priority: int = Field(ge=1, le=5, description="Mức độ ưu tiên từ 1 đến 5")
    status: str = Field(default="todo")

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Title phải có ít nhất 3 ký tự.")
        if len(value) > 100:
            raise ValueError("Title không được vượt quá 100 ký tự.")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("Description không được để trống.")
        return value

    @field_validator("assignee")
    @classmethod
    def validate_assignee(cls, value: str):
        value = " ".join(value.split())
        if not value:
            raise ValueError("Assignee không được để trống.")
        return value


def create_response(
    request: Request,
    status_code: int,
    message: str,
    data: Any | None = None,
    error: str | None = None,
):
    return BaseResponses(
        status_code=status_code,
        message=message,
        data=data,
        error=error,
        timestamp=datetime.now().isoformat(),
        path=request.url.path,
    )


@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    response = create_response(
        request=request,
        status_code=exc.status_code,
        message="Request Failed",
        error=exc.detail,
    )
    return JSONResponse(status_code=exc.status_code, content=response.model_dump())


@app.exception_handler(RequestValidationError)
def http_exception_handler(request, exc):
    response = create_response(
        request=request,
        status_code=422,
        message="Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        error="ERR-VAL-422: Validation error at Request Body fields constraint layout.",
    )  
    return JSONResponse(status_code=422, content=response.model_dump())


@app.exception_handler(Exception)
def http_exception_handler(request, exc):
    response = create_response(
        request=request, status_code=500, message="Error Server", error=str(exc)
    ) 
    return JSONResponse(status_code=500, content=response.model_dump())


@app.get("/tasks", response_model=BaseResponses, status_code=status.HTTP_200_OK)
def get_all_tasks(request: Request, status_input: Optional[str] = None):
    if not tasks_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Tasks is not Exist"
        )
    result = tasks_db
    if status_input:
        result = [task for task in result if task["status"] == status_input]
    return create_response(request, status.HTTP_200_OK, "Danh sách công việc", result)


@app.post("/tasks", response_model=BaseResponses, status_code=status.HTTP_201_CREATED)
def create_task(request: Request, task_in: TaskCreateSchema):
    task = next((task for task in tasks_db if task["title"] == task_in.title), None)
    if task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record.",
        )
    new_task = {
        "id": max((task["id"] for task in tasks_db), default=0) + 1,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": task_in.status,
        "created_at": datetime.now(),
    }
    tasks_db.append(new_task)
    return create_response(
        request, status.HTTP_201_CREATED, "Khởi tạo công việc mới thành công!", new_task
    )


@app.put(
    "/tasks/{task_id}", response_model=BaseResponses, status_code=status.HTTP_200_OK
)
def update_task_status(
    request: Request, task_id: int, status_in: TaskStatusUpdateSchema
):
    task = next((task for task in tasks_db if task["id"] == task_id), None)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ERR-TASK-03")
    if task["status"] == "done":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="ERR-TASK-04"
        )
    task["title"] = status_in.title
    task["description"] = status_in.description
    task["assignee"] = status_in.assignee
    task["priority"] = status_in.priority
    task["status"] = status_in.status
    return create_response(
        request, status.HTTP_200_OK, "Cập nhật tiến độ công việc thành công!", task
    )


def calculate_team_metrics():
    total_tasks = len(tasks_db)
    completed_tasks = 0
    for task in tasks_db:
        if task["status"] == "done":
            completed_tasks += 1

    if total_tasks == 0:
        completion_rate_percentage = 0
    else:
        completion_rate_percentage = (completed_tasks / total_tasks) * 100

    return total_tasks, completed_tasks, completion_rate_percentage


@app.get(
    "/tasks/analytics/dashboard",
    response_model=BaseResponses,
    status_code=status.HTTP_200_OK,
)
def get_dashboard_analytics(request: Request):
    total_tasks, completed_tasks, completion_rate_percentage = calculate_team_metrics()
    data = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate_percentage": completion_rate_percentage,
    }
    return create_response(
        request,
        status.HTTP_200_OK,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data,
    )
