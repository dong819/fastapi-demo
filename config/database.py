"""连接、连接生命周期、索引，以及数据库依赖。"""

import os  # 读取环境变量，方便在不同环境使用不同的数据库配置。
from contextlib import asynccontextmanager  # 把含 yield 的异步函数变为异步上下文管理器。

from fastapi import FastAPI, Request  # FastAPI 是应用类型；Request 用来获取当前请求所属的应用。
from pymongo import ASCENDING, DESCENDING, MongoClient  # 升序常量、降序常量，以及同步 MongoDB 客户端。
from pymongo.database import Database  # 数据库对象的类型注解，不是 ORM 模型。
from starlette.concurrency import run_in_threadpool  # 把同步阻塞操作交给线程池执行。


def create_client() -> MongoClient:  # -> 表示返回值类型；创建一个带连接池的客户端。
    # 默认沿用 main_demo2.py 的本地数据库，也可通过环境变量覆盖。
    return MongoClient(  # 客户端创建后通常在首次操作时才真正建立连接，后面用 ping 检查。
        os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017"),  # 优先读取环境变量；没有就连接本机 27017。
        serverSelectionTimeoutMS=5000,  # 选择可用服务器的等待上限为 5000 毫秒。
        tz_aware=True,  # 读取 MongoDB 日期时返回带时区信息的 datetime。
    )


def get_database_name() -> str:  # 返回要使用的数据库名称，连接地址和数据库名分别配置。
    return os.getenv("MONGODB_DB", "fastapi_demo")  # 未设置环境变量时沿用 fastapi_demo。


def create_indexes(db: Database) -> None:  # 接收数据库对象；只创建索引，不返回业务数据。
    # 相同定义的索引已存在时不会重复创建；唯一索引由数据库保证字段值不重复。
    db.news_categories.create_index("slug", unique=True)  # 分类英文标识唯一，例如 technology 不能重复。
    db.news_categories.create_index([("is_active", ASCENDING), ("sort", ASCENDING)])  # 辅助按启用状态筛选和排序。
    db.news_users.create_index("username", unique=True)  # 新闻用户的用户名唯一。
    db.news_articles.create_index("slug", unique=True)  # 新闻英文标识唯一。
    db.news_articles.create_index(  # 多个字段放在同一个索引中，称为复合索引。
        [("category_id", ASCENDING), ("status", ASCENDING), ("published_at", DESCENDING)]  # 按分类、状态筛选后按发布时间倒序。
    )
    db.news_comments.create_index([("article_id", ASCENDING), ("created_at", DESCENDING)])  # 查询某篇新闻的最新评论。
    for name in ("news_likes", "news_favorites"):  # 点赞和收藏都需要限制同一用户对同一新闻只能有一条记录。
        db[name].create_index([("user_id", ASCENDING), ("article_id", ASCENDING)], unique=True)  # db[name] 用变量选择集合。


@asynccontextmanager  # 让 FastAPI 可以通过异步上下文管理协议调用下面的启动/关闭流程。
async def lifespan(app: FastAPI):  # FastAPI 在应用启动和关闭时使用它，不是一个 HTTP 接口。
    with create_client() as client:  # 进入时获取客户端；退出 with 时自动调用 close() 释放连接。
        await run_in_threadpool(client.admin.command, "ping")  # 在线程池执行 ping；失败则应用启动失败。
        db = client[get_database_name()]  # 按名称取得数据库句柄，单纯选择数据库不会写入文档。
        await run_in_threadpool(create_indexes, db)  # 在线程池为数据库创建索引，等待完成再继续。
        app.state.db = db  # 把数据库句柄挂到应用上，供后续每个请求复用同一客户端的连接池。
        yield  # 启动准备结束，应用开始服务；关闭时恢复执行，离开 with 并释放客户端。


def get_db(request: Request) -> Database:  # 依赖函数：Request 由框架注入，不是前端提交的参数。
    """Depends(get_db) 取得启动时创建的数据库，无需每个请求重新连接。"""
    return request.app.state.db  # 读取 lifespan 保存的数据库对象，交给声明 Depends(get_db) 的接口。
