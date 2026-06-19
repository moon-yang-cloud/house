"""房天下租房抓取。

URL 形如 https://{城市拼音}.zu.fang.com/house/ 。
页面结构可能随时间变化，这里做尽量鲁棒的解析，解析不到就跳过。
"""
import re
import time
import httpx
from bs4 import BeautifulSoup

from .base import BaseSource, RawListing
from . import parse
from ..config import settings

CITY_SUBDOMAIN = {
    "上海": "sh",
    "北京": "bj",
    "广州": "gz",
    "深圳": "sz",
    "杭州": "hz",
    "成都": "cd",
    "南京": "nanjing",
    "武汉": "wuhan",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
}


class FangSource(BaseSource):
    name = "fang"
    display_name = "房天下"

    def fetch(self, city: str, max_items: int = 50) -> list[RawListing]:
        sub = CITY_SUBDOMAIN.get(city)
        if not sub:
            return []
        base = f"https://{sub}.zu.fang.com"
        results: list[RawListing] = []
        page = 1
        with httpx.Client(headers=HEADERS, timeout=15, follow_redirects=True) as client:
            while len(results) < max_items and page <= 5:
                url = f"{base}/house/i3{page}/" if page > 1 else f"{base}/house/"
                try:
                    r = client.get(url)
                    if r.status_code != 200:
                        break
                    r.encoding = r.charset_encoding or "gb2312"
                    rows = self._parse_list(r.text, base)
                    if not rows:
                        break
                    results.extend(rows)
                except Exception:
                    break
                page += 1
                time.sleep(settings.crawl_delay)
        return results[:max_items]

    def _parse_list(self, html: str, base: str) -> list[RawListing]:
        soup = BeautifulSoup(html, "lxml")
        out: list[RawListing] = []
        items = soup.select(".houseList dl") or soup.select("dl.list") or soup.select(".list dd")
        for it in items:
            a = it.select_one("p.title a") or it.select_one("a")
            if not a:
                continue
            title = a.get_text(strip=True)
            href = a.get("href", "")
            if href and not href.startswith("http"):
                href = base + href
            m = re.search(r"/(\d+)\.htm", href)
            sid = m.group(1) if m else href
            text = it.get_text(" ", strip=True)

            price_el = it.select_one(".price") or it.select_one("span.price")
            price = parse.parse_price(price_el.get_text() if price_el else text)
            layout, rooms = parse.parse_layout(text)

            # 小区/区域
            addr_el = it.select_one("p.gray6") or it.select_one(".address")
            community = None
            if addr_el:
                community = addr_el.get_text(" ", strip=True)[:60]

            out.append(
                RawListing(
                    source=self.name,
                    source_id=str(sid),
                    url=href,
                    title=title,
                    description=text[:300],
                    price=price,
                    layout=layout,
                    rooms=rooms,
                    floor=parse.parse_floor(text),
                    area=parse.parse_area(text),
                    community=community,
                    address_text=community,
                )
            )
        return out
