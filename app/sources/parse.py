"""从自由文本中尽力解析结构化租房字段。"""
import re

# 户型：2室1厅 / 两室一厅 / 2房 / 一居 / 开间
_CN_NUM = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}


def parse_price(text: str) -> int | None:
    """月租，单位元。支持 3500、3.5k、3500元/月、3500/月。"""
    if not text:
        return None
    # x.xk / xk
    m = re.search(r"(\d+(?:\.\d+)?)\s*[kK千]", text)
    if m:
        return int(float(m.group(1)) * 1000)
    # 直接数字 + 元/月/块
    for m in re.finditer(r"(\d{3,6})\s*(?:元|块|/月|每月|月)", text):
        v = int(m.group(1))
        if 300 <= v <= 200000:
            return v
    # 范围 3000-4000 取低值
    m = re.search(r"(\d{3,6})\s*[-~到]\s*(\d{3,6})", text)
    if m:
        return int(m.group(1))
    return None


def parse_layout(text: str) -> tuple[str | None, int | None]:
    """返回 (户型字符串, 室数量)。"""
    if not text:
        return None, None
    m = re.search(r"([0-9一二两三四五六])\s*室\s*([0-9一二两三四五六])?\s*厅", text)
    if m:
        r = m.group(1)
        rooms = int(r) if r.isdigit() else _CN_NUM.get(r)
        return f"{m.group(0)}", rooms
    m = re.search(r"([0-9一二两三四五六])\s*[房居]", text)
    if m:
        r = m.group(1)
        rooms = int(r) if r.isdigit() else _CN_NUM.get(r)
        return f"{r}居", rooms
    if "开间" in text or "单间" in text:
        return "开间", 1
    return None, None


def parse_floor(text: str) -> int | None:
    m = re.search(r"(\d{1,3})\s*楼", text)
    if m:
        v = int(m.group(1))
        if 1 <= v <= 150:
            return v
    m = re.search(r"(\d{1,3})\s*/\s*\d{1,3}\s*层", text)
    if m:
        return int(m.group(1))
    return None


def parse_area(text: str) -> float | None:
    m = re.search(r"(\d{1,4}(?:\.\d+)?)\s*(?:平米|平方米|平|㎡|m²|m2)", text)
    if m:
        v = float(m.group(1))
        if 5 <= v <= 1000:
            return v
    return None


def guess_address(text: str, city: str) -> str | None:
    """尝试从文本里抽出可用于地理编码的地点（小区/路/地铁站/商圈）。

    做法：锚定后缀（如"花园/小区/路/地铁站"），向前取若干汉字作为名字，
    再用连接词（附近/旁边/位于…）截断，得到较干净的名称。
    """
    if not text:
        return None

    # 名字里不应包含的连接/方位词，出现则从其后截断
    stopwords = ["附近", "旁边", "对面", "位于", "紧邻", "靠近", "周边", "出口",
                 "号线", "地铁", "公交", "距", "离", "在", "旁", "近", "临"]

    def clean(prefix: str) -> str:
        for sw in stopwords:
            i = prefix.rfind(sw)
            if i != -1:
                prefix = prefix[i + len(sw):]
        return prefix

    # (后缀正则, 名字前缀最多取几个汉字)
    suffix_rules = [
        (r"地铁站", 6),
        (r"(?:小区|花园|公寓|大厦|苑|新村|家园|广场|府|湾)", 6),
        (r"(?:大道|路|街)", 6),
    ]
    for suffix, n in suffix_rules:
        m = re.search(rf"([\u4e00-\u9fa5]{{2,{n}}})({suffix})", text)
        if m:
            name = clean(m.group(1))
            if len(name) >= 2:
                return city + name + m.group(2)
    return None
