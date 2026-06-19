"""数据源基类。新增一个平台 = 新建一个继承 BaseSource 的类并注册。"""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RawListing:
    """各数据源抓取后产出的标准化结果。"""
    source: str
    source_id: str
    url: str
    title: str
    description: str = ""
    price: int | None = None
    layout: str | None = None
    rooms: int | None = None
    floor: int | None = None
    area: float | None = None
    district: str | None = None
    community: str | None = None
    address_text: str | None = None
    contact: str = ""
    posted_at: datetime | None = None


class BaseSource:
    name: str = "base"
    display_name: str = "基类"

    def fetch(self, city: str, max_items: int = 50) -> list[RawListing]:
        """抓取指定城市的房源，返回标准化列表。子类实现。"""
        raise NotImplementedError
