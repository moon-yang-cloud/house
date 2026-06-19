from pathlib import Path

from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import amap, crud
from .config import settings
from .crawler import crawl
from .database import get_db, init_db
from .sources import registry

app = FastAPI(title="HouseSearch 租房聚合")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@app.on_event("startup")
def _startup():
    init_db()


@app.get("/api/config")
def get_config():
    """前端初始化所需（高德 JS Key 等）。"""
    return {
        "amap_js_key": settings.amap_js_key,
        "amap_js_security": settings.amap_js_security,
        "default_city": settings.default_city,
    }


@app.get("/api/sources")
def get_sources():
    return registry.source_meta()


@app.post("/api/crawl")
def trigger_crawl(
    city: str | None = None,
    sources: str | None = Query(None, description="逗号分隔的数据源名，留空=全部"),
    max_items: int = 50,
):
    src_list = [s.strip() for s in sources.split(",")] if sources else None
    stats = crawl(city=city, sources=src_list, max_items=max_items)
    return stats


@app.get("/api/search")
def search(
    lng: float,
    lat: float,
    radius: int = 3000,
    price_min: int | None = None,
    price_max: int | None = None,
    rooms: int | None = None,
    floor_min: int | None = None,
    floor_max: int | None = None,
    sources: str | None = None,
    db: Session = Depends(get_db),
):
    src_list = [s.strip() for s in sources.split(",")] if sources else None
    return crud.search_nearby(
        db, lng=lng, lat=lat, radius=radius,
        price_min=price_min, price_max=price_max, rooms=rooms,
        floor_min=floor_min, floor_max=floor_max, sources=src_list,
    )


@app.get("/api/listing/{listing_id}")
def listing_detail(listing_id: int, db: Session = Depends(get_db)):
    lst = crud.get_listing(db, listing_id)
    if not lst:
        raise HTTPException(404, "房源不存在")
    data = crud.to_dict(lst)
    # 周边配套（中介式信息）
    if lst.lng and lst.lat:
        data["nearby"] = amap.around(lst.lng, lst.lat, radius=1500)
    else:
        data["nearby"] = {}
    return data


@app.get("/api/geocode")
def geocode(address: str, city: str | None = None):
    coords = amap.geocode(address, city=city or settings.default_city)
    if not coords:
        raise HTTPException(404, "无法解析该地址")
    return {"lng": coords[0], "lat": coords[1]}


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")


# 静态资源（放最后，避免覆盖 API 路由）
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
