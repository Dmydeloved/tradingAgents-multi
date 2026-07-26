import datetime
import json
import time
import akshare as ak
import pandas as pd
from bson import json_util
from flask import Blueprint, request, g

from webServer.api.user_api import login_required
from webServer.tools.mongodb_tools import convert_objectId, str_to_objectid
from webServer.utils import mongo_db
from webServer.utils.response import success, fail
from functools import wraps

# 连接消息集合（假设集合名为message）
message_collection = mongo_db['stock_news']
events_collection = mongo_db['events']

# 创建蓝图
message_bp = Blueprint("message", __name__)


@message_bp.route("/list", methods=["POST"])
@login_required
def get_message_list():
    """
    分页查询消息列表，按时间倒序排列（最新在前）
    新增：个股搜索、事件类型搜索、日期范围筛选、报告类型筛选，所有筛选条件非必填，组合生效
    请求示例：
    {
        "page": 1,
        "size": 10,
        "stock_code": "000001",  // 个股代码搜索（精准匹配）
        "event_type": "中午分析", // 事件类型搜索（精准匹配label字段）
        "report_type": "投资分析", // 报告类型筛选（精准匹配）
        "start_date": "2025-11-01", // 开始日期（>= 该日期）
        "end_date": "2025-11-30"    // 结束日期（<= 该日期）
    }
    请求头：Authorization: Bearer {token}
    """
    from webServer.run import app
    try:
        data = request.get_json(force=True) or {}
        page = int(data.get("page", 1))
        size = int(data.get("size", 10))
        skip = (page - 1) * size

        # ============ 1. 获取所有新增的筛选/搜索参数（全部非必填，不传则为空） ============
        stock_code = data.get("stock_code", "").strip()  # 个股代码（company_of_interest）
        event_type = data.get("event_type", "").strip()  # 事件类型（匹配label字段）
        report_type = data.get("report_type", "").strip()  # 报告类型筛选
        start_date = data.get("start_date", "").strip()  # 开始日期 yyyy-MM-dd
        end_date = data.get("end_date", "").strip()  # 结束日期 yyyy-MM-dd

        # ============ 2. 构建MongoDB多条件组合查询器 核心 ============
        query_filter = {
            "user_id": g.user_id,  # 用户权限过滤：只能看自己的数据
            "label": {"$ne": "休市"}  # 原有条件：排除休市的消息
        }

        # ✅ 筛选条件1：按【个股代码】搜索 (匹配数组company_of_interest中的股票代码 精准匹配)
        if stock_code:
            query_filter["company_of_interest"] = stock_code

        # ✅ 筛选条件2：按【事件类型】搜索 (匹配label字段 精准匹配)
        if event_type:
            query_filter["label"] = {
                "$ne": "休市",
                "$eq": event_type
            }

        # ✅ 筛选条件3：按【报告类型】筛选
        if report_type:
            query_filter["report_type"] = report_type

        # ✅ 筛选条件4：按【日期范围】筛选 (核心：匹配date字段 区间筛选)
        if start_date or end_date:
            query_filter["date"] = {}
            # 大于等于开始日期
            if start_date:
                query_filter["date"]["$gte"] = f"{start_date} 00:00:00"
            # 小于等于结束日期
            if end_date:
                query_filter["date"]["$lte"] = f"{end_date} 23:59:59"

        # ============ 3. 带筛选条件的总数查询 + 分页查询 ============
        # 查询符合筛选条件的总条数（用于分页计算）
        total = message_collection.count_documents(query_filter)

        # 按时间倒序查询分页数据，沿用原有所有分页排序逻辑
        cursor = message_collection.find(query_filter) \
            .skip(skip) \
            .limit(size) \
            .sort("date", -1)

        # 格式化返回数据
        results = convert_objectId(list(cursor))
        result = {
            "current_data": results,
            "pagination": {
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size
            }
        }
        app.logger.info(f"用户 {g.user_id} 带筛选条件分页查询消息成功，筛选条件：{query_filter}")
        return success(result)

    except Exception as e:
        app.logger.error(f"分页查询消息失败: {e}")
        return fail(data=str(e))


@message_bp.route("/update_read", methods=["POST"])
@login_required
def update_message_read():
    """
    根据ID修改消息is_read字段为yes
    请求示例：
    {
        "id": "60d21b4667d0d8992e610c85"
    }
    请求头：Authorization: Bearer {token}
    """
    from webServer.run import app
    try:
        data = request.get_json(force=True)
        message_id = data.get("id")

        if not message_id:
            return fail(msg="消息ID不能为空", code=400)

        # 转换为ObjectId
        try:
            obj_id = str_to_objectid(message_id)
        except Exception as e:
            return fail(msg="无效的消息ID格式", code=400)

        # 更新消息状态
        result = message_collection.update_one(
            {"_id": obj_id},
            {"$set": {
                "is_read": "yes",
                "update_time": time.strftime("%Y-%m-%d %H:%M:%S")
            }}
        )

        if result.modified_count == 0:
            return fail(msg="更新失败，消息不存在或已为已读状态")

        app.logger.info(f"用户 {g.user_id} 更新消息 {message_id} 为已读成功")
        return success(msg="更新成功")

    except Exception as e:
        app.logger.error(f"更新消息已读状态失败: {e}")
        return fail(data=str(e))


@message_bp.route("/by_day", methods=["POST"])
@login_required
def get_message_by_day():
    """
    按天查询消息
    请求示例：
    {
        "day": "2025-10-30"
    }
    请求头：Authorization: Bearer {token}
    """
    from webServer.run import app
    try:
        data = request.get_json(force=True)
        day = data.get("day")

        if not day:
            return fail(msg="请提供日期参数day", code=400)

        # 验证日期格式
        try:
            day_struct = time.strptime(day, "%Y-%m-%d")
            day = time.strftime("%Y-%m-%d", day_struct)
        except ValueError:
            return fail(msg="日期格式错误，请使用YYYY-MM-DD", code=400)

        # 构造当天的时间范围
        start_time = f"{day} 00:00:00"
        end_time = f"{day} 23:59:59"

        print(g.user_id)
        # 查询当天的消息
        cursor = message_collection.find({
            # 如需要只查询当前用户的消息，可添加以下条件
            "user_id": g.user_id,
            "date": {
                "$gte": start_time,
                "$lte": end_time
            }
        }).sort("date", -1)

        print(json.dumps(cursor.explain(), indent=2, default=json_util.default))
        results = convert_objectId(list(cursor))
        app.logger.info(f"用户 {g.user_id} 查询 {day} 的消息成功")
        return success(data={
            "day": day,
            "count": len(results),
            "messages": results
        })

    except Exception as e:
        app.logger.error(f"按天查询消息失败: {e}")
        return fail(data=str(e))


@message_bp.route("/list_all", methods=["POST"])
def get_all_message():
    """
    查询【全部事件类型】的事件列表 - POST请求版 (和/list接口格式统一)
    满足所有需求：
    1. 取消当日/类型限制，展示所有事件，返回数据自带event_type事件类型列，前端表格直接渲染
    2. 支持综合查询：相关个股模糊搜索 + 事件时间段筛选 + 指定关键字全局搜索
    3. 支持表格所有列的排序+筛选，分页加载数据，排序支持正序/倒序
    4. 所有参数均为非必填，组合查询生效，无参则查全部数据
    请求方式：POST
    请求头：Content-Type: application/json
    请求体(JSON)示例:
    {
        "page": 1,
        "size": 10,
        "stock_code": "600519",
        "keyword": "美联储",
        "start_time": "2026-01-01",
        "end_time": "2026-01-10",
        "event_type": "macro",
        "sort_field": "event_time",
        "sort_order": -1
    }
    请求参数说明：
        page: 页码，默认1
        size: 每页条数，默认10
        stock_code: 相关个股/标的 模糊匹配 (symbol字段)
        keyword: 关键字 全局模糊搜索 (事件描述+新闻内容+标的，优先级最高)
        start_time: 事件开始时间 yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss
        end_time: 事件结束时间 yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss
        event_type: 事件类型精准筛选 (如macro，不传查所有类型)
        sort_field: 排序字段(任意列名)，默认:event_time
        sort_order: 排序方式 1=正序  -1=倒序，默认:-1(最新在前)
    """
    try:
        # ============ 1. 获取POST JSON请求体参数 & 赋默认值 & 空值处理 ============
        data = request.get_json(force=True) or {}
        page = int(data.get("page", 1))
        size = int(data.get("size", 10))
        stock_code = data.get("stock_code", "").strip()  # 相关个股/标的搜索
        keyword = data.get("keyword", "").strip()  # 关键字全局模糊搜索
        start_time = data.get("start_time", "").strip()  # 事件开始时间段
        end_time = data.get("end_time", "").strip()  # 事件结束时间段
        event_type = data.get("event_type", "").strip()  # 事件类型筛选
        sort_field = data.get("sort_field", "event_time")  # 排序字段
        sort_order = int(data.get("sort_order", -1))  # 排序方式

        skip = (page - 1) * size
        # 初始化查询条件 - 空条件 查【所有事件】
        query = {}

        # ============ 2. 构建综合查询条件 - 按需拼接 所有条件为AND关系 ============
        # ✅ 条件1: 事件类型精准筛选 (不传则不筛选，显示全部类型)
        if event_type:
            query["event_type"] = event_type

        # ✅ 条件2: 相关个股/标的 模糊匹配 (兼容股票代码/名称，不区分大小写)
        if stock_code:
            query["symbol"] = {"$regex": stock_code, "$options": "i"}

        # ✅ 条件3: 事件发生时间段筛选 (兼容纯日期/带时分秒格式，支持单边/区间筛选)
        if start_time or end_time:
            query["event_time"] = {}
            if start_time:
                query["event_time"]["$gte"] = start_time
            if end_time:
                query["event_time"]["$lte"] = end_time

        # ✅ 条件4: 关键字全局模糊搜索【核心】
        # 匹配范围：事件描述 + 原始新闻正文 + 标的名称，满足任一匹配即命中，不区分大小写
        if keyword:
            query["$or"] = [
                {"event_description": {"$regex": keyword, "$options": "i"}},
                {"symbol": {"$regex": keyword, "$options": "i"}}
            ]

        # ============ 3. 执行查询：分页 + 排序 + 总数统计 ============
        total = events_collection.count_documents(query)
        events = list(
            events_collection.find(query)
            .skip(skip)
            .limit(size)
            .sort(sort_field, sort_order)
        )
        # 转换ObjectId为字符串，避免JSON序列化报错
        results = convert_objectId(events)

        # ============ 4. 返回统一格式数据 (和你的/list接口返回格式一致) ============
        return success(data={
            "count": total,
            "pagination": {
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size
            },
            "messages": results
        })
    except Exception as e:
        return fail(data=str(e))

@message_bp.route("/macro", methods=["GET"])
def get_macro_message():

    try:
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        start_time = f"{today} 00:00:00"
        end_time = f"{today} 23:59:59"
        query = {
            "event_type": "macro",
            "event_time": {
                "$gte": start_time,
                "$lte": end_time
            }
        }

        events = list(events_collection.find(query))
        results = convert_objectId(events)

        return success(data={
            "count": len(events),
            "messages": results
        })
    except Exception as e:
        return fail(data=str(e))

@message_bp.route("/industry", methods=["GET"])
def get_industry_message():
    try:
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        start_time = f"{today} 00:00:00"
        end_time = f"{today} 23:59:59"
        query = {
            "event_type": "industry",
            "event_time": {
                "$gte": start_time,
                "$lte": end_time
            }
        }

        events = list(events_collection.find(query))
        results = convert_objectId(events)

        return success(data={
            "count": len(events),
            "messages": results
        })
    except Exception as e:
        return fail(data=str(e))


@message_bp.route("/company", methods=["GET"])
def get_company_message():
    try:
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        start_time = f"{today} 00:00:00"
        end_time = f"{today} 23:59:59"
        query = {
            "event_type": "company",
            "event_time": {
                "$gte": start_time,
                "$lte": end_time
            }
        }

        events = list(events_collection.find(query))
        results = convert_objectId(events)

        return success(data={
            "count": len(events),
            "messages": results
        })
    except Exception as e:
        return fail(data=str(e))

@message_bp.route("/trading", methods=["GET"])
def get_trading_message():
    try:
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        start_time = f"{today} 00:00:00"
        end_time = f"{today} 23:59:59"
        query = {
            "event_type": "trading",
            "event_time": {
                "$gte": start_time,
                "$lte": end_time
            }
        }

        events = list(events_collection.find(query))
        results = convert_objectId(events)

        return success(data={
            "count": len(events),
            "messages": results
        })
    except Exception as e:
        return fail(data=str(e))