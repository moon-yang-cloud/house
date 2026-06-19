"""抓取调度：运行数据源 -> 去重入库 -> 地理编码。"""
import time

from sqlalchemy.orm import Session

from . import amap
from .config import settings
from .database import SessionLocal
from .models import Listing
from .sources import registry
from .sources.parse import guess_address


def crawl(city: str | None = None, sources: list[str] | None = None,
          max_items: int = 50, do_geocode: bool = True) -> dict:
    """抓取并入库，返回统计信息。"""
    city = city or settings.default_city
    srcs = [registry.get_source(s) for s in sources] if sources else registry.all_sources()
    srcs = [s for s in srcs if s]

    stats = {"city": city, "fetched": 0, "new": 0, "updated": 0, "geocoded": 0, "by_source": {}}
    db: Session = SessionLocal()
    try:
        for src in srcs:
            try:
                raws = src.fetch(city, max_items=max_items)
            except Exception as e:
                stats["by_source"][src.name] = f"error: {e}"
                continue
            stats["by_source"][src.name] = len(raws)
            stats["fetched"] += len(raws)

            for raw in raws:
                existing = (
                    db.query(Listing)
                    .filter(Listing.source == raw.source, Listing.source_id == raw.source_id)
                    .first()
                )
                if existing:
                    continue
                listing = Listing(
                    source=raw.source,
                    source_id=raw.source_id,
                    url=raw.url,
                    title=raw.title,
                    description=raw.description or "",
                    price=raw.price,
                    layout=raw.layout,
                    rooms=raw.rooms,
                    floor=raw.floor,
                    area=raw.area,
                    district=raw.district,
                    community=raw.community,
                    address_text=raw.address_text or guess_address(raw.title, city),
                    contact=raw.contact,
                    posted_at=raw.posted_at,
                    geocoded=0,
                )
                db.add(listing)
                stats["new"] += 1
            db.commit()

        if do_geocode:
            stats["geocoded"] = _geocode_pending(db, city)
    finally:
        db.close()
    return stats


def _geocode_pending(db: Session, city: str, limit: int = 100) -> int:
    pending = (
        db.query(Listing)
        .filter(Listing.geocoded == 0, Listing.address_text.isnot(None))
        .limit(limit)
        .all()
    )
    count = 0
    for lst in pending:
        coords = amap.geocode(lst.address_text, city=city)
        if coords:
            lst.lng, lst.lat = coords
            lst.geocoded = 1
            count += 1
        else:
            lst.geocoded = 2
        db.commit()
        time.sleep(0.2)
    return count
