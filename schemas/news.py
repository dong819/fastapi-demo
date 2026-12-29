"""接口的数据格式。Pydantic 负责校验/生成文档，不负责查询数据库。"""

from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field, field_validator  # BaseModel 定义数据结构；Field 配置字段说明、默认值和校验规则。


class CategoryOut(BaseModel):  # 一条分类的响应格式；不是数据库集合映射，也不会自动保存数据。
    id: str = Field(description="分类 ID，MongoDB ObjectId 转成的字符串")  # 必填字符串；description 用于接口文档。
    name: str  # 必填分类名称，例如“科技”；没有赋默认值，所以构造响应时必须提供。
    slug: str = Field(description="英文标识，如 technology")  # 必填英文标识；这里没有做唯一性校验，唯一性由索引保证。
    sort: int = Field(description="排序值，越小越靠前")  # 必填整数，用于展示分类顺序。


class CategoryListData(BaseModel):  # 响应 data 字段的结构：本页列表和分页信息。
    items: list[CategoryOut]  # 分类对象列表；没有数据时是空列表 []。
    total: int = Field(description="符合条件的总条数，不是本页条数")  # 用于前端计算总页数。
    skip: int  # 回传这次跳过了多少条，便于前端确认分页位置。
    limit: int  # 回传这次最多请求多少条，不代表实际返回条数。


class CategoryListResponse(BaseModel):  # 整个成功响应的最外层结构。
    code: int = 200  # JSON 中的业务状态码，默认 200；实际 HTTP 状态码由接口/响应对象决定。
    msg: str = "获取新闻分类成功"  # 默认提示文字，构造对象时可以省略。
    data: CategoryListData  # 必填的分页数据对象；Pydantic 会继续检查其中的字段。

# 新闻列表
class Article(BaseModel):
    id: str = Field(description="文章 ID")
    cover_url: str | None
    slug: str
    status: str
    summary: str
    title: str
    view_count: int

class ArticleListData(BaseModel):
    items: list[Article]
    total: int
    skip: int
    limit: int

class ArticleListResponse(BaseModel):
    code: int = 200
    msg: str = "获取新闻列表成功"
    data: ArticleListData

# 新闻详情
class ArticleDetail(Article):
    content: str
    category_id: str
    author_id: str
    source: str
    tags: list[str]

class ArticleDetailResponse(BaseModel):
    code: int = 200
    msg: str = "获取新闻详情成功"
    data: ArticleDetail


# 新增请求只接收前端可填写的字段，id 和浏览量由服务端生成。
class ArticleAdd(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1)
    slug: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    content: str = Field(min_length=1)
    category_id: str
    author_id: str
    source: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    cover_url: str | None = None
    status: Literal["draft", "published"] = "draft"

    @field_validator("category_id", "author_id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        if not ObjectId.is_valid(value):
            raise ValueError("必须是有效的 MongoDB ObjectId")
        return value


class ArticleAddResponse(BaseModel):
    code: int = 200
    msg: str = "新增新闻成功"
    data: ArticleDetail


# 修改新闻时保留原分类和作者。
class ArticleUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=1)
    slug: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    content: str = Field(min_length=1)
    source: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    cover_url: str | None = None
    status: Literal["draft", "published"] = "draft"


class ArticleUpdateResponse(BaseModel):
    code: int = 200
    msg: str = "修改新闻成功"
    data: ArticleDetail
