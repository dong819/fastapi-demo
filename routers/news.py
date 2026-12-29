from typing import Annotated  # 给类型附加框架所需的信息，这里用来声明数据库依赖。

from bson import ObjectId
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path
)  # 路由分组、依赖注入、URL 查询参数校验。
from pymongo.errors import DuplicateKeyError
from pymongo.database import Database  # 表示当前使用的是 PyMongo 数据库对象。

from config.database import get_db  # 提供数据库对象的依赖函数，内部读取 app.state.db。
from crud.news import (
    list_categories,
    list_articles,
    detail_article,
    add_article,
    update_article
)  # 导入真正执行 MongoDB 查询的函数。
from schemas.news import (
    CategoryListData,
    CategoryListResponse,
    CategoryOut,
    ArticleListData,
    ArticleListResponse,
    Article,
    ArticleDetail,
    ArticleDetailResponse,
    ArticleAdd,
    ArticleAddResponse,
    ArticleUpdate,
    ArticleUpdateResponse
)  # 导入分页数据、完整响应和单条分类格式。

route = APIRouter(
    prefix="/api/news", tags=["news"]
)  # 所有本模块接口统一加此前缀，并在 Swagger 中归入 news 分组。


@route.get(
    "/categories", response_model=CategoryListResponse, summary="新闻分类列表"
)  # 注册 GET /api/news/categories；指定响应校验格式和文档标题。
def get_categories(  # 浏览器发出请求后由 FastAPI 调用；参数来源由下面的声明决定。
    db: Annotated[
        Database, Depends(get_db)
    ],  # 先调用 get_db，把返回的 Database 赋给 db，前端不用传它。
    skip: int = Query(
        default=0, ge=0, description="跳过条数"
    ),  # 从 URL 读取 skip；默认为 0，ge=0 表示必须 >=0。
    limit: int = Query(
        default=100, ge=1, le=100, description="本次最多返回条数"
    ),  # 从 URL 读取 limit；必须在 1~100 之间。
):
    """仅返回启用分类，按 sort 升序排列。参数不合法时 FastAPI 自动返回 422。"""
    # 使用同步 MongoClient，所以接口写普通 def，由 FastAPI 在线程池中运行。
    documents, total = list_categories(
        db, skip=skip, limit=limit
    )  # 调用 CRUD，并把二元组分别赋给文档列表和总数。
    # ObjectId 不能直接作为 JSON 返回，向前端统一输出字符串 id。
    items = [  # 列表推导式：把每个 MongoDB 字典转换成一个接口响应对象。
        CategoryOut(
            id=str(doc["_id"]), name=doc["name"], slug=doc["slug"], sort=doc["sort"]
        )  # _id 改名为 id 并转字符串，其余字段按名称取值。
        for doc in documents  # 遍历本页每一条文档；查询为空时最终 items=[]。
    ]
    return CategoryListResponse(  # 使用 schema 默认的 code 和 msg，框架会把整个对象序列化为 JSON。
        data=CategoryListData(
            items=items, total=total, skip=skip, limit=limit
        )  # 构造嵌套的 data，放入列表和分页信息。
    )


@route.get("/articles", response_model=ArticleListResponse, summary="新闻文章列表")
def get_articles(
    db: Annotated[Database, Depends(get_db)],
    category_id: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
):
    if not ObjectId.is_valid(category_id):
        raise HTTPException(status_code=422, detail="category_id 格式不正确")

    documents, total = list_articles(
        db, category_id=category_id, skip=skip, limit=limit
    )
    items = [
        Article(
            **{
                **doc,
                "id": str(doc["_id"]),
            }
        )
        for doc in documents
    ]
    return ArticleListResponse(
        data=ArticleListData(items=items, total=total, skip=skip, limit=limit)
    )


@route.get("/articles/{article_id}", response_model=ArticleDetailResponse, summary="新闻详情")
def get_articles_detail(
    db: Annotated[Database, Depends(get_db)],
    article_id: str = Path(...)
):
    if not ObjectId.is_valid(article_id):
        raise HTTPException(status_code=422, detail="article_id 格式不正确")

    document = detail_article(db, article_id=article_id)
    if document is None:
        raise HTTPException(status_code=404, detail="新闻不存在")

    return ArticleDetailResponse(data=to_article_detail(document))


def to_article_detail(document: dict) -> ArticleDetail:
    # 详情和修改接口都需要将 MongoDB 的 ObjectId 转成字符串。
    return ArticleDetail(**{
        **document,
        "id": str(document["_id"]),
        "category_id": str(document["category_id"]),
        "author_id": str(document["author_id"]),
    })


@route.post("/articles", response_model=ArticleAddResponse, status_code=201, summary="新增新闻")
def add_articles(
    db: Annotated[Database, Depends(get_db)],
    article: ArticleAdd,
):
    try:
        document = add_article(db, article.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail="新闻 slug 已存在") from exc

    return ArticleAddResponse(data=ArticleDetail(**document))


@route.put("/articles/{article_id}", response_model=ArticleUpdateResponse, summary="修改新闻")
def update_articles(
    db: Annotated[Database, Depends(get_db)],
    article_id: str,
    article: ArticleUpdate,
):
    if not ObjectId.is_valid(article_id):
        raise HTTPException(status_code=422, detail="article_id 格式不正确")

    # 只传递前端明确提交的字段，避免默认值覆盖原有数据。
    changes = article.model_dump(exclude_unset=True)
    try:
        document = update_article(db, article_id, changes)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail="新闻 slug 已存在") from exc

    if document is None:
        raise HTTPException(status_code=404, detail="新闻不存在")

    return ArticleUpdateResponse(data=to_article_detail(document))


# @route.delete("/articles/{article_id}", summary="删除新闻")
def delete_articles():
    pass
