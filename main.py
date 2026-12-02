# 应用入口：组装各个模块，不在这里编写具体的 MongoDB 查询。
from fastapi import FastAPI  # FastAPI 用来创建整个 Web 应用。
from fastapi import Request  # Request 表示当前 HTTP 请求，供异常处理函数接收。
from fastapi.responses import JSONResponse  # 手动指定响应的 HTTP 状态码和 JSON 内容。
from pymongo.errors import PyMongoError  # PyMongo 数据库异常的公共父类。
from fastapi.middleware.cors import CORSMiddleware

from config.database import lifespan  # 导入启动时连接数据库、关闭时释放连接的函数。
from routers import news  # 导入新闻路由模块，news.route 中注册了新闻接口。

app = FastAPI(title="头条新闻练习项目", lifespan=lifespan)  # 创建应用；title 显示在接口文档中。

app.include_router(news.route)  # 把新闻路由挂载到应用，否则这些接口不会对外提供服务。
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(PyMongoError)  # 注册全局处理函数，处理请求期间抛出的数据库异常。
def database_error(request: Request, exc: PyMongoError):  # 框架传入当前请求和异常对象，本例无需读取它们。
    return JSONResponse(status_code=503, content={"detail": "数据库暂时不可用"})  # 503 表示服务暂时不可用。

# 以下是可选启动示例，目前全部被注释，不参与执行；也可以用命令行启动 uvicorn。
# if __name__ == "__main__":  # 仅在直接运行 main.py 时进入，被 import 时不进入。
#     import uvicorn

#     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)  # 指定应用、监听地址、端口和开发热重载。
                            