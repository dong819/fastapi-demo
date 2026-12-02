# FastAPI + MongoDB 新闻练习项目

这里使用原生 PyMongo，不使用 ORM 或 ODM。MongoDB 的集合类似 MySQL 的表，文档类似一行记录，但文档可以包含数组、嵌套对象；集合不是由 Python 类自动创建的。

## 当前进度

- 主入口是 `main.py`，新闻分类列表已实现。
- `GET /api/news/articles` 及对应 CRUD 仍在编写中，暂不能作为可用接口调用。
- `main_demo.py` 和 `main_demo2.py` 保留早期独立练习代码，不是当前新闻模块的入口。

## 文件分别写什么

```text
main.py                  创建 FastAPI、注册路由和全局异常处理
config/database.py       MongoClient 连接、生命周期、索引、get_db 依赖
routers/news.py          接口地址、参数校验、调用 CRUD、组装响应
crud/news.py             原生 MongoDB 查询和写入，不处理 HTTP 请求
schemas/news.py          Pydantic 请求/响应格式，校验数据、生成 Swagger 文档
scripts/seed_news.py     独立运行的模拟数据初始化脚本
requirements.txt         Python 依赖及版本范围
.env.example             环境变量参考，不含真实凭证
.gitignore               排除虚拟环境、缓存及本地配置
```

目录划分是为了分清职责，不是 ORM 专用的要求。`models` 不必为了凑目录写类；以后如果引入 ODM，才可能在这里放集合映射。Pydantic 的 `BaseModel` 也不是 ORM：它不会自动连接、创建集合或保存数据。

当前接口很简单，直接 `router → crud` 即可。以后发布新闻需要同时做权限判断、状态流转、通知等业务，再增加 `services/news.py`，写成 `router → service → crud`。不要把所有业务堆在数据库连接文件里。

## 安装与启动

需要 Python 3.10 或更新版本，以及已启动且可连接的 MongoDB。默认连接本机 `27017` 端口。

macOS / Linux，在项目根目录运行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.seed_news
python -m uvicorn main:app --reload
```

Windows PowerShell，在项目根目录运行（直接使用虚拟环境的 Python，无需激活）：

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.seed_news
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

`seed_news` 会向所配置的数据库写入模拟数据，并创建索引；仅在用于练习的数据库运行。

打开 http://127.0.0.1:8000/docs，找到“新闻分类列表”，点击 Try it out → Execute。

直接请求：

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/news/categories?skip=0&limit=2' | ConvertTo-Json -Depth 6
```

示例结果：

```json
{
  "code": 200,
  "msg": "获取新闻分类成功",
  "data": {
    "items": [
      {"id": "100001000000000000000001", "name": "科技", "slug": "technology", "sort": 10},
      {"id": "100001000000000000000002", "name": "社会", "slug": "society", "sort": 20}
    ],
    "total": 8,
    "skip": 0,
    "limit": 2
  }
}
```

`skip` 是跳过多少条，不是页码；第 2 页每页 2 条就是 `skip=2&limit=2`。`total` 是全部启用分类数量。`skip=100` 返回空列表，`total` 仍为 8。`skip=-1`、`limit=0`、`limit=101`、非整数参数会返回 HTTP 422。数据库查询失败返回 HTTP 503；启动时连不上数据库则启动失败。成功响应中的 `code` 是 JSON 字段，实际 HTTP 状态码也为 200；错误采用 FastAPI 默认的 `detail` 结构。

## 一个接口完整经过哪些文件

1. `main.py` 启动：`lifespan` 创建一个 MongoClient（自带连接池），检查连接，创建索引，把数据库放到 `app.state.db`；关闭应用时释放连接。
2. `main.py` 通过 `include_router(news.route)` 挂载接口。路由前缀 `/api/news` 加上 `/categories` 就是完整地址。
3. `routers/news.py` 的 `get_categories` 接收并校验 `skip/limit`。`Depends(get_db)` 让 FastAPI 自动传入数据库对象，不是前端传数据库参数。
4. `crud/news.py` 用 `db.news_categories` 选择集合，`find` 过滤启用数据，`sort` 排序，`skip/limit` 分页，`count_documents` 查总数。这里没有 SQL，也没有 ORM session。
5. 路由将数据库的 `_id: ObjectId` 转为接口中的 `id: str`，按 `schemas/news.py` 中的响应结构返回。这样不会遇到 ObjectId 无法 JSON 序列化的问题，也不会把额外数据库字段都暴露给前端。

使用同步 `MongoClient`，所以路由和 CRUD 都用普通 `def`。FastAPI 会在线程池执行同步路由；不要仅仅把函数改成 `async def` 就在其中直接调用同步数据库操作。若以后改用异步驱动，需要一起改查询方式。

## 已准备的数据与关联

默认地址 `mongodb://127.0.0.1:27017`，数据库 `fastapi_demo`，沿用原先演示代码的配置。新闻模块用独立的 `news_*` 集合。

| 集合 | 初始数量 | 主要字段和用途 |
| --- | ---: | --- |
| news_categories | 9 | name、slug、sort、is_active；8 个启用分类，1 个停用分类 |
| news_users | 6 | username、nickname、role；3 位编辑、3 位读者，无登录密码，仅练习业务关联 |
| news_articles | 34 | title、summary、content、category_id、author_id、tags、status、view_count、published_at；32 条已发布、2 条草稿 |
| news_comments | 24 | article_id、user_id、content、status；22 条可见、2 条隐藏 |
| news_likes | 18 | user_id、article_id，用户与新闻组合唯一 |
| news_favorites | 12 | user_id、article_id，用户与新闻组合唯一 |

所有新闻都明确标记为虚构模拟内容。全部模拟文档带 `is_demo: true`，时间字段是 UTC 日期；`cover_url` 暂为 null。正文是字符串，tags 是字符串数组。

关联字段在 MongoDB 内部存为 ObjectId：`news_articles.category_id → news_categories._id`，`author_id → news_users._id`；评论、点赞、收藏的 `article_id/user_id` 指向新闻和用户。MongoDB 不会像外键那样自动检查这些引用；以后新增、删除时需要自己检查关联或明确清理策略。查询关联详情可以分别查询，也可以学习 `$lookup`。

原有 `users` 集合不参与新闻模块，原有用户资料保留。未设置额外点赞/评论计数缓存，练习时可以通过各集合 `count_documents` 取得数量。

初始化脚本使用固定 ID 和 `$setOnInsert + upsert`，可以重复执行：只补缺失文档，保留已存在文档及你手动练习的修改。应用启动只连接和创建索引，不会自动写模拟数据。索引相当于约束/查询辅助，不是 ORM 的建表操作。

如果要切换数据库，在运行上述命令之前设置环境变量（程序不会自动读取 `.env` 文件）：

macOS / Linux：

```bash
export MONGODB_URI='mongodb://localhost:27017'
export MONGODB_DB='fastapi_demo'
```

Windows PowerShell：

```powershell
$env:MONGODB_URI = 'mongodb://127.0.0.1:27017'
$env:MONGODB_DB = 'fastapi_demo'
```

`.env.example` 提供变量名和本地示例值；单纯复制成 `.env` 不会生效，当前需要在终端设置变量。如果使用带凭证的连接地址，应仅保存在本地配置中，不提交到 GitHub。

## 上传 GitHub

在 GitHub 创建一个空仓库，首次推送时不要勾选自动生成 README、`.gitignore` 或 License。在本项目根目录执行：

```bash
git init -b main
git add .
git status --short
git diff --cached --stat
```

确认待提交文件中不包含 `.venv/`、`.env`、缓存或真实凭证后，再执行：

```bash
git commit -m "Initial commit"
```

使用 GitHub 仓库页面提供的真实地址替换下方占位地址，然后推送：

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

需要预先配置 Git 提交身份和 GitHub 的推送认证。上传的源码不包含本机 MongoDB 的数据；其他人可用初始化脚本生成练习数据。Git 不跟踪空目录，当前不必为 `models/`、`utils/` 创建占位文件。

`LICENSE` 可在确定开源授权方式后添加；当前未指定许可证。

## 接着练习

建议依次实现：新闻列表（按分类、发布状态筛选和分页）→ 新闻详情（字符串 ID 校验并转成 ObjectId）→ 创建新闻（schemas 定义请求体，crud 使用 insert_one）→ 修改/删除新闻 → 评论列表 → 点赞/取消点赞、收藏/取消收藏。可对照当前三个分层文件来加代码。

参考：[FastAPI 同步/异步说明](https://fastapi.tiangolo.com/async/)、[MongoDB $setOnInsert](https://www.mongodb.com/docs/manual/reference/operator/update/setoninsert/)。
