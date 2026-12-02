from fastapi import FastAPI, Path, Query, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/book/{id}")
async def get_book(id: int = Path(..., gt=0, lt=101)):
    return {"id": id, "title": f"这是第{id}本书"}


class User(BaseModel):
    username: str = Field(
        default="张三", min_length=2, max_length=10, description="长度要求2-10个字"
    )
    password: str = Field(min_length=3, max_length=20)


@app.post("/register")
async def register(user: User):
    return user


@app.get("/html", response_class=HTMLResponse)
async def get_html():
    return "<h1>一级标签</h1>"


# 中间件
@app.middleware("http")
async def middleware1(request, call_next):
    print("中间件")
    response = await call_next(request) 
    return response


# ------------------------------------------------------------------------
# 依赖注入
async def common_params(page: int = Query(0, ge=0), limit: int = Query(10, le=20)):
    return {"page": page, "limit": limit}

@app.get("/news/news_list")
async def get_new_list(commons = Depends(common_params)):
    return commons


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
