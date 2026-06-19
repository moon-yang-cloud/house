"""数据源注册表。新增平台后在这里登记即可。"""
from .base import BaseSource
from .douban import DoubanSource
from .fang import FangSource

_SOURCES: dict[str, BaseSource] = {
    DoubanSource.name: DoubanSource(),
    FangSource.name: FangSource(),
}


def all_sources() -> list[BaseSource]:
    return list(_SOURCES.values())


def get_source(name: str) -> BaseSource | None:
    return _SOURCES.get(name)


def source_meta() -> list[dict]:
    return [{"name": s.name, "display_name": s.display_name} for s in _SOURCES.values()]
