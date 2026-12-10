"""工具箱：定义 calculator 和 clock，并登记到注册表。

cli.py 的 build_agent() 调 register_builtin_tools(registry)。
core.py 的 Agent.run() 通过 registry.call() 执行这里的函数。
函数返回的字符串会变成 Turn.observation，再由 planner.py 组织成答案。
"""

from datetime import date, timedelta

from .db import query
SNAPSHOT_DATE = "2026-12-01"

def _source(table):
    """给每条结果标记数据来源，方便回答时说明「快照非实时」。"""
    return table + "@" + SNAPSHOT_DATE + "（快照，非实时）"


def date_range(start, days):
    """根据开始日期和天数算结束日期。纯计算，不查数据库。"""
    first = date.fromisoformat(start)
    last = first + timedelta(days=max(1, int(days)) - 1)
    return {
        "found": True,
        "start": first.isoformat(),
        "end": last.isoformat(),
        "days": max(1, int(days)),
        "source": "datetime（本地计算）",
    }


def query_attractions(city=None, keyword=None, max_ticket=None):
    """按城市、关键词、票价上限查景点。"""
    if not city:
        return {"found": False, "data": [], "message": "请提供城市名",
                "source": _source("attractions")}
    sql = "SELECT city,name,ticket,hours,tags,area,duration FROM attractions WHERE city LIKE %s"
    params = ["%" + city + "%"]
    if keyword:
        sql += " AND (tags LIKE %s OR name LIKE %s)"
        params += ["%" + keyword + "%", "%" + keyword + "%"]
    if max_ticket is not None:
        sql += " AND ticket <= %s"
        params.append(int(max_ticket))
    rows = query(sql, tuple(params))
    return {"found": len(rows) > 0, "data": rows, "count": len(rows),
            "source": _source("attractions")}


def query_weather(city=None, start=None, end=None, days=None):
    """查天气快照，支持 start/end 或 start/days 两种写法。"""
    if not city:
        return {"found": False, "data": [], "message": "请提供城市名",
                "source": _source("weather")}
    if start and days and not end:
        end = date_range(start, days)["end"]
    # 快照从 2026-12-20 起，默认落在这个区间内
    start = start or "2026-12-20"
    end = end or start
    rows = query(
        "SELECT city,date,descr,temp FROM weather "
        "WHERE city LIKE %s AND date BETWEEN %s AND %s ORDER BY date",
        ("%" + city + "%", start, end),
    )
    return {"found": len(rows) > 0, "data": rows, "count": len(rows),
            "start": start, "end": end, "source": _source("weather")}


def query_route(origin=None, dest=None, mode="public"):
    """查交通路线。"""
    if not origin or not dest:
        return {"found": False, "data": [], "message": "请提供起点和终点",
                "source": _source("routes")}
    rows = query(
        "SELECT origin,dest,mode,duration,cost FROM routes "
        "WHERE origin LIKE %s AND dest LIKE %s AND mode = %s",
        ("%" + origin + "%", "%" + dest + "%", mode),
    )
    return {"found": len(rows) > 0, "data": rows, "origin": origin,
            "dest": dest, "mode": mode, "source": _source("routes")}


def query_flight(dep=None, arr=None, date_str=None):
    """查航班。查不到就 found=false，绝不编造航班号。"""
    if not dep or not arr:
        return {"found": False, "data": [], "message": "请提供出发地和目的地",
                "source": _source("flights")}
    sql = "SELECT dep,arr,date,no,price,airline FROM flights WHERE dep LIKE %s AND arr LIKE %s"
    params = ["%" + dep + "%", "%" + arr + "%"]
    if date_str:
        sql += " AND date = %s"
        params.append(date_str)
    rows = query(sql, tuple(params))
    return {"found": len(rows) > 0, "data": rows, "count": len(rows),
            "dep": dep, "arr": arr, "date": date_str, "source": _source("flights")}


def search_guide(city=None, keyword=None):
    """从攻略表检索文本。"""
    if not city:
        return {"found": False, "data": [], "message": "请提供城市名",
                "source": _source("guides")}
    sql = "SELECT city,title,content FROM guides WHERE city LIKE %s"
    params = ["%" + city + "%"]
    if keyword:
        sql += " AND (title LIKE %s OR content LIKE %s)"
        params += ["%" + keyword + "%", "%" + keyword + "%"]
    rows = query(sql, tuple(params))
    return {"found": len(rows) > 0, "data": rows, "count": len(rows),
            "source": _source("guides")}
def _interest_score(tags, interests):
    """算一个景点匹配了多少个兴趣词。"""
    score = 0
    for word in interests or []:
        if word and word in (tags or ""):
            score += 1
    return score


def validate_plan(plan, budget=None, max_per_day=3):
    """校验行程是否满足预算、每天景点数、时间窗约束。"""
    if budget is None:
        budget = plan.get("budget", 0)
    day_items = plan.get("days", [])
    checks = {
        "within_budget": plan.get("total", 0) <= budget,
        "per_day_count": all(len(d.get("spots", [])) <= max_per_day for d in day_items),
        "duration_window": all(d.get("day_hours", 0) <= 8 for d in day_items),
    }
    ok = True
    for v in checks.values():
        if not v:
            ok = False
    return {"ok": ok, "checks": checks, "budget": budget, "total": plan.get("total", 0)}


def plan_itinerary(city=None, days=3, budget=800, interests=None, people=1, max_per_day=3):
    """带约束行程规划：先按兴趣排序，再贪心分到每天，最后局部交换。

    约束：总预算、每天最多几个景点、每天游玩不超过 8 小时。
    景点全部来自 MySQL 的 attractions 表，排不满就如实返回，不编造。
    """
    days = max(1, min(int(days), 5))
    budget = max(0, int(budget))
    people = max(1, int(people))
    max_per_day = max(1, min(int(max_per_day), 4))
    if isinstance(interests, str):
        interests = [interests]

    pool = query_attractions(city=city)["data"]
    if not pool:
        return {"found": False, "days": [], "total": 0, "within_budget": False,
                "message": "景点库中没有 " + str(city) + " 的记录",
                "source": _source("attractions")}

    # 排序：兴趣匹配多的优先，其次门票低、时间短
    # 用 key 函数，避免 lambda 嵌套，学生更容易读
    def sort_key(s):
        return (-_interest_score(s["tags"], interests), int(s["ticket"]), float(s["duration"]))

    ranked = sorted(pool, key=sort_key)

    # 贪心分配：优先填还没有景点的日子，避免免费景点都挤在第一天
    buckets = []
    for i in range(days):
        buckets.append([])
    spent = 0
    for spot in ranked:
        target = None
        order = sorted(range(days), key=lambda i: (len(buckets[i]) > 0, i))
        for idx in order:
            bucket = buckets[idx]
            if len(bucket) >= max_per_day:
                continue
            hours = 0
            for s in bucket:
                hours += float(s["duration"])
            if hours + float(spot["duration"]) > 8:
                continue
            if spent + int(spot["ticket"]) * people > budget:
                continue
            target = idx
            break
        if target is None:
            continue
        buckets[target].append(spot)
        spent += int(spot["ticket"]) * people

    # 局部交换：后面一天的高分景点若能换到前面且不破坏约束，就交换
    for i in range(days - 1):
        for a in range(len(buckets[i])):
            for b in range(len(buckets[i + 1])):
                left = buckets[i][a]
                right = buckets[i + 1][b]
                if _interest_score(right["tags"], interests) <= _interest_score(left["tags"], interests):
                    continue
                hours = 0
                for s in buckets[i]:
                    hours += float(s["duration"])
                new_hours = hours - float(left["duration"]) + float(right["duration"])
                cost_change = int(right["ticket"]) - int(left["ticket"])
                if new_hours > 8 or spent + cost_change * people > budget:
                    continue
                buckets[i][a] = right
                buckets[i + 1][b] = left
                spent += cost_change * people

    # 有空的一天说明预算不足以排满，如实返回，不硬凑
    filled = 0
    for bucket in buckets:
        if bucket:
            filled += 1
    if filled < days:
        return {"found": False, "days": [], "total": spent, "within_budget": False,
                "message": "预算 " + str(budget) + " 元不足以安排 " + str(days) +
                           " 天完整行程（仅覆盖 " + str(filled) + " 天）",
                "source": _source("attractions")}

    # 整理成返回结构，并跑一遍校验
    plan_days = []
    for idx, bucket in enumerate(buckets):
        spots = []
        day_cost = 0
        day_hours = 0
        for s in bucket:
            spots.append({"name": s["name"], "ticket": int(s["ticket"]),
                          "hours": s["hours"], "tags": s["tags"],
                          "duration": float(s["duration"])})
            day_cost += int(s["ticket"])
            day_hours += float(s["duration"])
        plan_days.append({"day": idx + 1, "spots": spots,
                          "day_cost": day_cost * people, "day_hours": day_hours})

    total = 0
    for d in plan_days:
        total += d["day_cost"]
    result = {"found": True, "city": city, "days": plan_days, "total": total,
              "within_budget": total <= budget, "budget": budget, "people": people,
              "interests": interests or [], "source": _source("attractions")}
    result["validation"] = validate_plan(result, budget, max_per_day)
    return result

def register_builtin_tools(registry):
    """把 6 个查询工具登记进工具表。大脑只看这里的名字和说明。

    Day2 只有查询工具：5 个查 MySQL + 1 个算日期。
    行程规划工具放到 Day3 再登记。
    """
    registry.register("search_guide", search_guide,
                      "查旅游攻略；参数 city（城市）、keyword（可选关键词）")
    registry.register("query_attractions", query_attractions,
                      "查景点；参数 city、keyword（可选兴趣）、max_ticket（可选票价上限）")
    registry.register("query_route", query_route,
                      "查交通；参数 origin（起点）、dest（终点）、mode（public/taxi/walk）")
    registry.register("query_weather", query_weather,
                      "查天气；参数 city、start、end，或 city、days")
    registry.register("query_flight", query_flight,
                      "查航班；参数 dep（出发城市）、arr（到达城市）、date_str（可选日期）")
    registry.register("date_range", date_range,
                      "算旅行起止日期；参数 start（YYYY-MM-DD）、days（天数）")
    registry.register("plan_itinerary", plan_itinerary,
                      "规划带约束行程；参数 city、days、budget、interests、people")
    registry.register("validate_plan", validate_plan,
                      "校验行程；参数 plan（规划结果）、budget（可选）")
