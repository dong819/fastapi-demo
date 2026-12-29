"""数据库读写层：使用原生 PyMongo，不使用 ORM/ODM。"""

from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.database import Database  # 仅用于说明 db 参数的类型，方便编辑器提示。


def list_categories(db: Database, skip: int, limit: int) -> tuple[list[dict], int]:  # 返回二元组：（本页文档列表，总条数）。
    # 只展示启用分类。{} 则表示不过滤，查询整个集合。
    query = {"is_active": True}  # 查询条件：is_active 字段必须为 True。
    total = db.news_categories.count_documents(query)  # 统计全部符合条件的分类，不受本页 skip/limit 影响。
    # _id 用作排序第二条件，保证 sort 相同时分页顺序稳定。
    cursor = (  # find 返回游标，可以继续添加排序和分页条件，遍历时取出结果。
        db.news_categories.find(query, {"name": 1, "slug": 1, "sort": 1})  # 投影中 1 表示返回该字段；_id 默认也返回。
        .sort([("sort", 1), ("_id", 1)])  # 先按 sort 升序，再按 _id 升序；1 为升序，-1 为降序。
        .skip(skip)  # 跳过前 skip 条，例如第二页每页 10 条时 skip=10。
        .limit(limit)  # 本次最多读取 limit 条，接口已经限制 limit 必须大于 0。
    )
    return list(cursor), total  # 遍历游标转换成字典列表；这里只返回数据，不处理 HTTP 响应。

# 新闻列表
def list_articles(db: Database, category_id: str, skip: int, limit: int) -> tuple[list[dict], int]:
    query = {"category_id": ObjectId(category_id), "status": "published"}
    total = db.news_articles.count_documents(query)
    cursor = (
        db.news_articles.find(query, {"is_demo": 0})
        .sort([('published_at', 1), ('updated_at', 1)])
        .skip(skip)
        .limit(limit)
    )

    return list(cursor), total

# 新闻详情
def detail_article(db: Database, article_id: str) -> dict | None:
    query = {"_id": ObjectId(article_id), "status": "published"}
    # find_one 直接返回一篇新闻的字典；没有匹配数据时返回 None。
    return db.news_articles.find_one(query, {"is_demo": 0})


# 新增新闻
def add_article(db: Database, article: dict) -> dict:
    now = datetime.now(timezone.utc)
    document = {
        **article,
        "category_id": ObjectId(article["category_id"]),
        "author_id": ObjectId(article["author_id"]),
        "view_count": 0,
        "created_at": now,
        "updated_at": now,
        "published_at": now if article["status"] == "published" else None,
    }
    if not db.news_categories.find_one({"_id": document["category_id"], "is_active": True}, {"_id": 1}):
        raise ValueError("分类不存在或已停用")
    if not db.news_users.find_one({"_id": document["author_id"], "is_active": True}, {"_id": 1}):
        raise ValueError("作者不存在或已停用")

    result = db.news_articles.insert_one(document)
    # 使用原请求里的字符串 ID 返回详情，草稿也无需再查一次数据库。
    return {**article, "id": str(result.inserted_id), "view_count": document["view_count"]}


# 修改新闻
def update_article(db: Database, article_id: str, article: dict) -> dict | None:
    query = {"_id": ObjectId(article_id)}
    now = datetime.now(timezone.utc)
    changes = {**article, "updated_at": now}

    # 只有从草稿转为发布时才设置新的发布时间。
    if "status" in article:
        current = db.news_articles.find_one(query, {"status": 1})
        if current is None:
            return None
        if article["status"] == "draft":
            changes["published_at"] = None
        elif current["status"] == "draft":
            changes["published_at"] = now

    # $set 只更新指定字段，AFTER 表示返回修改后的整篇新闻。
    return db.news_articles.find_one_and_update(
        query, {"$set": changes}, return_document=ReturnDocument.AFTER
    )
