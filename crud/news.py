"""数据库读写层：使用原生 PyMongo，不使用 ORM/ODM。"""

from bson import ObjectId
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

def list_articles(db: Database, category_id: str, skip: int, limit: int) -> tuple[list[dict], int]:
    query = {"category_id": ObjectId(category_id)}
    total = db.news_articles.count_documents(query)
    cursor = (
        db.news_articles.find(query, {"is_demo": 0})
        .sort([('published_at', 1), ('updated_at', 1)])
        .skip(skip)
        .limit(limit)
    )

    return list(cursor), total

def detail_article(db: Database, article_id: str) -> dict | None:
    query = {"_id": ObjectId(article_id), "status": "published"}
    # find_one 直接返回一篇新闻的字典；没有匹配数据时返回 None。
    return db.news_articles.find_one(query, {"is_demo": 0})
