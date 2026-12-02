# 1. 导入工具，类似 JavaScript 的 import。
from contextlib import asynccontextmanager

from bson import ObjectId
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError


# 2. 连接数据库。启动时执行 yield 前面的代码，退出时关闭连接。
# 这里的 async 写法用于 FastAPI 生命周期；下面的接口先用普通 def 学习。
@asynccontextmanager
async def lifespan(app: FastAPI):
    # with 离开时自动关闭客户端；5000 表示连接不可用时最多等待约 5 秒。
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=5000) as client:
        client.admin.command("ping")  # 实际检查数据库能否连接。
        # app.state 保存共享对象；依次选择 fastapi_demo 数据库、users 集合。
        app.state.users = client.fastapi_demo.users
        app.state.users.create_index("username", unique=True)
        app.state.users.create_index("email", unique=True)  # 保证用户名、邮箱不重复。
        yield  # 应用开始接收请求；退出时恢复执行，然后离开 with 释放连接。


app = FastAPI(lifespan=lifespan)


# 3. 用户模型：类似 TS interface，但还会在运行时校验 JSON 请求体。
# 创建和修改共用此模型；username、email 必填，其他字段有默认值。
class User(BaseModel):
    username: str = Field(min_length=2, max_length=30)
    email: EmailStr  # 自动检查邮箱格式。
    age: int | None = Field(default=None, ge=0, le=150)  # None 类似 JS 的 null。
    is_active: bool = True


# 4. 两个小工具，避免在每个接口中重复处理 ID。
def get_id(user_id: str):
    # URL 中的 ID 是字符串，数据库中的 _id 是 ObjectId，查询前需要转换。
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="用户 ID 格式错误")
    return ObjectId(user_id)


def format_user(user: dict):
    # pop 取出并删除 _id，再以字符串 id 返回，避免 ObjectId 无法转换成 JSON。
    user["id"] = str(user.pop("_id"))
    return user


# 唯一索引冲突返回 409；其余数据库异常返回 503。request、exc 由框架传入。
@app.exception_handler(DuplicateKeyError)
def duplicate_error(request: Request, exc: DuplicateKeyError):
    return JSONResponse(status_code=409, content={"detail": "用户名或邮箱已存在"})


@app.exception_handler(PyMongoError)
def database_error(request: Request, exc: PyMongoError):
    return JSONResponse(status_code=503, content={"detail": "数据库暂时不可用"})


# 5. 创建：POST /users，JSON 请求体会自动转换成 User 对象。
# 普通 def 配合 MongoClient 使用，无需写 await；FastAPI 在线程池中运行接口。
@app.post("/users", status_code=201)
def create_user(user: User, request: Request):
    data = user.model_dump()  # 转成 Python 字典，类似 JS 对象。
    result = request.app.state.users.insert_one(data)  # 写入数据库。
    data["_id"] = result.inserted_id  # 取得 MongoDB 自动生成的 ID。
    return format_user(data)  # 返回字典，FastAPI 自动转换成 JSON。


# 6. 查询列表：GET /users。空条件 {} 表示查询全部用户。
@app.get("/users")
def list_users(request: Request):
    users = request.app.state.users.find({})
    # 用普通 for 循环逐条转换 ID，再放进列表，类似 JS 的数组 map。
    result = []
    for user in users:
        result.append(format_user(user))
    return result


# 7. 查询详情：GET /users/用户ID。{user_id} 类似 Express 的 :user_id。
@app.get("/users/{user_id}")
def get_user(user_id: str, request: Request):
    user = request.app.state.users.find_one({"_id": get_id(user_id)})
    if user is None:  # None 表示没有查到，类似 JS 的 null。
        raise HTTPException(status_code=404, detail="用户不存在")
    return format_user(user)


# 8. 修改：PUT /users/用户ID，需要提交完整资料，而不是只提交一个字段。
@app.put("/users/{user_id}")
def update_user(user_id: str, user: User, request: Request):
    result = request.app.state.users.update_one(
        {"_id": get_id(user_id)},  # 第一个参数：找到哪个用户。
        {"$set": user.model_dump()},  # 第二个参数：把用户字段更新为请求中的值。
    )
    # matched_count 是找到的条数；即使新旧内容相同，只要找到了就算成功。
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"message": "修改成功"}


# 9. 删除：DELETE /users/用户ID。
@app.delete("/users/{user_id}")
def delete_user(user_id: str, request: Request):
    result = request.app.state.users.delete_one({"_id": get_id(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"message": "删除成功"}


# 10. 健康检查：GET /health，确认数据库连接正常。
@app.get("/health")
def health(request: Request):
    request.app.state.users.database.command("ping")
    return {"status": "ok"}


# 11. 直接运行本文件时启动服务器；被 import 时不会执行这里。
if __name__ == "__main__":
    import uvicorn

    # main:app 表示本文件中的 app；reload=True 表示改代码后自动重启。
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
