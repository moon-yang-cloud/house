"""豆瓣租房小组抓取。

说明：
- 豆瓣有反爬，未登录时小组讨论列表可能返回 403。可在 .env 里配置 DOUBAN_COOKIE
  （登录后从浏览器复制的 Cookie）以提高成功率。
- 不同城市对应不同小组ID，见 CITY_GROUPS。这些ID可能变动，可自行核实修改。
"""
import os
import re
import time
import httpx
from bs4 import BeautifulSoup

from .base import BaseSource, RawListing
from . import parse
from ..config import settings

# 城市 -> 豆瓣租房小组ID（可在 .env 用 DOUBAN_GROUPS 覆盖，格式 城市:ID,城市:ID）
CITY_GROUPS = {
    "上海": "279962",
    "北京": "262626",
    "广州": "wzwts",
    "深圳": "106955",
    "杭州": "145826",
    "成都": "chengdu",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Referer": "https://www.douban.com/",
}


def _groups() -> dict:
    g = dict(CITY_GROUPS)
    env = os.getenv("DOUBAN_GROUPS", "")
    for pair in env.split(","):
        if ":" in pair:
            k, v = pair.split(":", 1)
            g[k.strip()] = v.strip()
    return g


class DoubanSource(BaseSource):
    name = "douban"
    display_name = "豆瓣租房小组"

    def fetch(self, city: str, max_items: int = 50) -> list[RawListing]:
        gid = _groups().get(city)
        if not gid:
            return []

        cookie = os.getenv("DOUBAN_COOKIE", "")
        headers = dict(HEADERS)
        if cookie:
            headers["Cookie"] = cookie

        results: list[RawListing] = []
        start = 0
        page_size = 25
        with httpx.Client(headers=headers, timeout=15, follow_redirects=True) as client:
            while len(results) < max_items:
                url = f"https://www.douban.com/group/{gid}/discussion?start={start}"
                try:
                    r = client.get(url)
                    if r.status_code != 200:
                        break
                    rows = self._parse_list(r.text)
                    if not rows:
                        break
                    results.extend(rows)
                except Exception:
                    break
                start += page_size
                time.sleep(settings.crawl_delay)
                if start > 200:
                    break
        return results[:max_items]

    def _parse_list(self, html: str) -> list[RawListing]:
        soup = BeautifulSoup(html, "lxml")
        out: list[RawListing] = []
        for a in soup.select("table.olt tr td.title a"):
            title = a.get("title") or a.get_text(strip=True)
            href = a.get("href", "")
            if not title or not href:
                continue
            m = re.search(r"/topic/(\d+)/", href)
            sid = m.group(1) if m else href
            price = parse.parse_price(title)
            layout, rooms = parse.parse_layout(title)
            out.append(
                RawListing(
                    source=self.name,
                    source_id=sid,
                    url=href,
                    title=title,
                    price=price,
                    layout=layout,
                    rooms=rooms,
                    floor=parse.parse_floor(title),
                    area=parse.parse_area(title),
                )
            )
        return out
