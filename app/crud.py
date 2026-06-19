"""房源查询：按地理范围 + 条件筛选。"""
from sqlalchemy.orm import Session

from . import amap
from .models import Listing


def search_nearby(
    db: Session,
    lng: float,
    lat: float,
    radius: int = 3000,
    price_min: int | None = None,
    price_max: int | None = None,
    rooms: int | None = None,
    floor_min: int | None = None,
    floor_max: int | None = None,
    sources: list[str] | None = None,
    limit: int = 200,
) -> list[dict]:
    q = db.query(Listing).filter(Listing.geocoded == 1)

    # 经纬度粗筛（先用矩形框缩小范围，再精算距离）
    deg = radius / 111000.0 * 1.5
    q = q.filter(
        Listing.lng.between(lng - deg, lng + deg),
        Listing.lat.between(lat - deg, lat + deg),
    )
    if price_min is not None:
        q = q.filter(Listing.price >= price_min)
    if price_max is not None:
        q = q.filter(Listing.price <= price_max)
    if rooms is not None:
        q = q.filter(Listing.rooms == rooms)
    if floor_min is not None:
        q = q.filter(Listing.floor >= floor_min)
    if floor_max is not None:
        q = q.filter(Listing.floor <= floor_max)
    if sources:
        q = q.filter(Listing.source.in_(sources))

    results = []
    for lst in q.limit(1000).all():
        dist = amap.haversine(lng, lat, lst.lng, lst.lat)
        if dist <= radius:
            results.append((dist, lst))
    results.sort(key=lambda x: x[0])

    out = []
    for dist, lst in results[:limit]:
        out.append(_to_dict(lst, round(dist)))
    return out


def get_listing(db: Session, listing_id: int) -> Listing | None:
    return db.query(Listing).filter(Listing.id == listing_id).first()


def _to_dict(lst: Listing, distance: int | None = None) -> dict:
    return {
        "id": lst.id,
        "source": lst.source,
        "url": lst.url,
        "title": lst.title,
        "description": lst.description,
        "price": lst.price,
        "layout": lst.layout,
        "rooms": lst.rooms,
        "floor": lst.floor,
        "area": lst.area,
        "district": lst.district,
        "community": lst.community,
        "address_text": lst.address_text,
        "lng": lst.lng,
        "lat": lst.lat,
        "contact": lst.contact,
        "distance": distance,
    }


def to_dict(lst: Listing) -> dict:
    return _to_dict(lst)
