"""运行 python -m scripts.seed_news，新增可重复执行的模拟数据。"""

from datetime import datetime, timedelta, timezone  # 当前时间、时间差，以及 UTC 时区，用于生成模拟时间字段。

from bson import ObjectId  # MongoDB 常用的文档 ID 类型；关联字段也使用这个类型。

from config.database import create_client, create_indexes, get_database_name  # 与 Web 应用共用连接配置和索引定义。


def demo_id(group: int, number: int) -> ObjectId:  # 按“数据分组 + 组内编号”构造固定的模拟 ID。
    # 固定 ID：重复运行能找到同一条数据，关联字段也保持一致。
    return ObjectId(f"{group:06x}{number:018x}")  # x 表示十六进制；分别补零到 6 位、18 位，合计 24 位合法 ObjectId 字符串。


def build_documents() -> dict[str, list[dict]]:  # 只在内存中组装数据；返回“集合名 → 文档列表”，这里不写数据库。
    now = datetime.now(timezone.utc).replace(microsecond=0)  # 取得 UTC 当前时间，去掉微秒，让示例时间便于查看。
    categories = [  # 每个元组依次是：分类中文名、英文标识、该分类下的四条新闻标题。
        ("科技", "technology", ["人工智能走进社区课堂", "本地开发者举办开源分享会", "智能设备体验活动开放报名", "校园机器人比赛完成初赛"]),  # 科技分类及模拟标题。
        ("社会", "society", ["社区志愿服务站开放", "街道新增便民服务窗口", "旧物交换活动吸引居民参与", "社区夜校开设新课程"]),  # 社会分类及模拟标题。
        ("财经", "finance", ["青年创业市集周末开集", "社区举办理性消费课堂", "小店尝试数字化经营", "大学生开展商业策划比赛"]),  # 财经分类及模拟标题。
        ("体育", "sports", ["城市业余足球联赛开赛", "社区运动场完成升级", "校园篮球队举办友谊赛", "周末健步走活动开始报名"]),  # 体育分类及模拟标题。
        ("娱乐", "entertainment", ["青年乐队举办公益演出", "社区剧场推出周末节目", "校园短片展映活动启动", "传统戏曲体验课走进学校"]),  # 娱乐分类及模拟标题。
        ("教育", "education", ["图书馆开设编程体验课", "校园读书节正式启动", "志愿者分享科学实验", "社区自习室延长开放时间"]),  # 教育分类及模拟标题。
        ("生活", "life", ["社区花园迎来新一轮种植", "周末烹饪课堂分享家常菜", "旧衣改造工坊开放体验", "居民交流居家收纳技巧"]),  # 生活分类及模拟标题。
        ("旅游", "travel", ["城市步行路线体验活动启动", "乡村文化体验日开放报名", "博物馆推出周末导览", "公园增设休息与指引设施"]),  # 旅游分类及模拟标题。
    ]
    result: dict[str, list[dict]] = {  # 类型注解表示键为字符串、值为字典列表。
        name: [] for name in (  # 字典推导式：先为下面六个集合各准备一个空列表。
            "news_categories", "news_users", "news_articles", "news_comments",  # 分类、用户、新闻和评论集合。
            "news_likes", "news_favorites",  # 点赞和收藏集合。
        )
    }
    for index, (name, slug, titles) in enumerate(categories, start=1):  # 从 1 开始编号，同时拆出每个分类的三个值。
        category_id = demo_id(0x100001, index)  # 0x 表示十六进制；100001 分组专门用于分类 ID。
        result["news_categories"].append({  # 把一个分类字典追加到分类文档列表。
            "_id": category_id, "name": name, "slug": slug,  # 保存分类 ID、中文名称和英文标识。
            "sort": index * 10, "is_active": True, "created_at": now,  # 排序值间隔 10 便于以后插入；默认启用并记录创建时间。
        })
        for offset, title in enumerate(titles):  # 遍历当前分类下四个标题，offset 默认从 0 开始。
            number = (index - 1) * 4 + offset + 1  # 计算跨分类的新闻编号，八个分类总计 1~32。
            result["news_articles"].append({  # 组装一篇已发布新闻；字典中的键就是将保存到 MongoDB 的字段名。
                "_id": demo_id(0x100003, number),  # 新闻使用 100003 分组，避免与其他集合的模拟 ID 混淆。
                "slug": f"demo-{slug}-{offset + 1}",  # f 字符串将分类和编号拼接成唯一英文标识。
                "title": f"【模拟新闻】{title}",  # 标题加上模拟标记，方便识别练习内容。
                "summary": f"这是一条用于练习{name}新闻列表、详情和搜索的虚构数据。",  # 列表页通常只显示摘要。
                "content": f"{title}。\n\n本条内容为教学模拟，不代表真实新闻事件。"  # 正文第一段；\n 表示换行。
                           "活动包含现场体验、交流分享等环节。"  # Python 会把相邻字符串字面量自动拼接。
                           "你可以修改标题、正文、分类和状态，练习新闻的增删改查。",  # 正文末尾，完整内容仍然是一个字符串。
                "category_id": category_id,  # 保存所属分类的 ObjectId，指向 news_categories._id。
                "author_id": demo_id(0x100002, (number - 1) % 3 + 1),  # % 为取余，让作者循环使用用户 1、2、3。
                "source": "练习编辑部（虚构）", "tags": [name, "模拟数据"],  # 来源是字符串，标签是字符串数组。
                "cover_url": None, "status": "published",  # 暂无封面，None 存为 null；published 表示已发布。
                "view_count": number * 37,  # 生成不同的模拟浏览量，后续可练习按热度排序。
                "published_at": now - timedelta(hours=number),  # 不同新闻相差一小时，方便练习按发布时间排序。
                "created_at": now - timedelta(days=3), "updated_at": now,  # 模拟三天前创建、当前时间更新。
            })
    # 停用分类和草稿用于练习过滤条件。
    result["news_categories"].append({  # 在八个启用分类之后添加一个停用分类。
        "_id": demo_id(0x100001, 9), "name": "往期专题", "slug": "archive",  # 第九个分类的固定 ID、中文名和英文名。
        "sort": 90, "is_active": False, "created_at": now,  # False 表示停用，当前分类列表接口不会返回它。
    })
    for number in (33, 34):  # 另外生成两条草稿，便于练习发布状态过滤。
        draft = dict(result["news_articles"][number - 33])  # 浅复制前两篇新闻的字典，作为草稿模板；不原地修改已发布新闻。
        draft.update({  # 用草稿自己的字段覆盖模板中的值；浅复制的嵌套对象未在这里修改。
            "_id": demo_id(0x100003, number), "slug": f"demo-draft-{number}",  # 使用新的 ID 和标识，避免唯一索引冲突。
            "title": f"【模拟草稿】待发布新闻 {number}",  # 设置草稿标题。
            "status": "draft", "published_at": None, "view_count": 0,  # 草稿未发布，没有发布时间，也没有浏览量。
        })
        result["news_articles"].append(draft)  # 将草稿加入新闻列表，总计 34 篇。

    for number, nickname in enumerate(["科技小编", "城市观察员", "生活记录员", "读者小林", "读者小周", "读者小陈"], start=1):  # 为六位虚构用户编号。
        result["news_users"].append({  # 只准备业务关联所需资料，不包含登录密码。
            "_id": demo_id(0x100002, number), "username": f"demo_user_{number}",  # 用户分组为 100002，用户名也按编号固定生成。
            "nickname": nickname, "role": "editor" if number <= 3 else "reader",  # 条件表达式：前三位编辑，其余为读者。
            "bio": "仅供接口练习的虚构用户", "is_active": True, "created_at": now,  # 简介、启用状态和创建时间。
        })
    for number in range(1, 25):  # range 不包含右边界，所以这里生成编号 1~24，共 24 条评论。
        result["news_comments"].append({  # 每条评论独立保存，适合分页查询和管理。
            "_id": demo_id(0x100004, number),  # 评论 ID 使用 100004 分组。
            "article_id": demo_id(0x100003, (number - 1) % 12 + 1),  # 循环关联前 12 篇已发布新闻。
            "user_id": demo_id(0x100002, (number - 1) % 3 + 4),  # 循环使用读者用户 4、5、6。
            "content": ["期待更多后续内容。", "这个主题很有意思。", "感谢整理分享。"][number % 3],  # 根据余数从三条示例评论中选择一条。
            "status": "visible" if number <= 22 else "hidden",  # 前 22 条可见，最后两条隐藏，便于练习评论筛选。
            "created_at": now - timedelta(minutes=number),  # 评论时间依次相差一分钟。
        })
    for name, group, count in (("news_likes", 0x100005, 18), ("news_favorites", 0x100006, 12)):  # 共用一套逻辑生成 18 条点赞和 12 条收藏。
        for number in range(1, count + 1):  # 右边界加一，让编号包含 count。
            result[name].append({  # name 决定当前写入内存中的点赞列表还是收藏列表。
                "_id": demo_id(group, number),  # 点赞和收藏各用自己的 ID 分组。
                "article_id": demo_id(0x100003, (number - 1) % 6 + 1),  # 循环关联前六篇新闻。
                "user_id": demo_id(0x100002, (number - 1) // 6 + 4),  # // 为整除：每六条更换一个读者，避免用户与新闻组合重复。
                "created_at": now - timedelta(minutes=number),  # 记录模拟点赞或收藏时间。
            })
    for documents in result.values():  # 遍历所有集合对应的文档列表。
        for document in documents:  # 再遍历各集合中的每一条文档。
            document["is_demo"] = True  # 统一加模拟数据标记，方便在数据库工具中识别。
    return result  # 返回全部组装好的数据，此时还没有执行数据库写入。


def seed() -> None:  # 初始化脚本的主流程：连接、建索引、逐条补充文档并输出结果。
    with create_client() as client:  # 脚本自己管理客户端，执行结束或出错时都会离开 with 关闭它。
        client.admin.command("ping")  # 先检查数据库连接；脚本是同步执行，所以这里无需 await。
        db = client[get_database_name()]  # 根据共用配置选择数据库。
        create_indexes(db)  # 写入前建立索引，让用户名、slug 和点赞/收藏组合受唯一约束保护。
        print(f"Database: {db.name}")  # 在终端显示实际使用的数据库名。
        for name, documents in build_documents().items():  # items() 每次给出一个集合名和该集合的全部模拟文档。
            inserted = 0  # 统计当前集合本次真正新增了多少条。
            for document in documents:  # 按顺序处理当前集合的每一条文档。
                fields = {key: value for key, value in document.items() if key != "_id"}  # 复制除 _id 外的字段；_id 由下面的查询条件提供。
                # 已有文档不修改；首次执行才插入，方便保留后续手动练习的修改。
                outcome = db[name].update_one(  # 按固定 ID 查找一条记录；存在时保留，缺失时补入。
                    {"_id": document["_id"]}, {"$setOnInsert": fields}, upsert=True  # upsert=True 允许不存在时插入；$setOnInsert 仅在插入时设置字段。
                )
                inserted += outcome.upserted_id is not None  # 新插入时有 upserted_id；布尔值 True 在加法中等于 1。
            print(f"{name}: inserted={inserted}, existing={len(documents) - inserted}")  # 输出新增数和已存在而跳过的数量。


if __name__ == "__main__":  # 直接运行或使用 python -m scripts.seed_news 时才执行；被其他模块导入时不执行。
    seed()  # 调用主流程，实际连接数据库并补充模拟数据。
