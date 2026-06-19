"""高德地图服务封装：地理编码、周边POI搜索、距离计算。"""
import math
import httpx

from .config import settings

GEO_URL = "https://restapi.amap.com/v3/geocode/geo"
AROUND_URL = "https://restapi.amap.com/v3/place/around"


def geocode(address: str, city: str | None = None) -> tuple[float, float] | None:
    """地名/地址 -> (lng, lat)。失败返回 None。"""
    if not settings.amap_web_key or not address:
        return None
    params = {"key": settings.amap_web_key, "address": address}
    if city:
        params["city"] = city
    try:
        r = httpx.get(GEO_URL, params=params, timeout=10)
        data = r.json()
        if data.get("status") == "1" and data.get("geocodes"):
            loc = data["geocodes"][0]["location"]  # "lng,lat"
            lng, lat = loc.split(",")
            return float(lng), float(lat)
    except Exception:
        return None
    return None


# 周边配套分类：高德 POI types
POI_GROUPS = {
    "地铁站": "150500",
    "公交站": "150700",
    "超市": "060400",
    "医院": "090100",
    "学校": "141200",
    "餐饮": "050000",
    "商场": "060100",
    "公园": "110100",
}


def around(lng: float, lat: float, radius: int = 1000) -> dict:
    """返回某点周边各类配套（每类最多取几个）。"""
    result: dict[str, list[dict]] = {}
    if not settings.amap_web_key:
        return result
    for name, code in POI_GROUPS.items():
        params = {
            "key": settings.amap_web_key,
            "location": f"{lng},{lat}",
            "types": code,
            "radius": radius,
            "sortrule": "distance",
            "offset": 5,
            "page": 1,
        }
        try:
            r = httpx.get(AROUND_URL, params=params, timeout=10)
            data = r.json()
            pois = []
            if data.get("status") == "1":
                for p in data.get("pois", [])[:5]:
                    pois.append({
                        "name": p.get("name"),
                        "distance": p.get("distance"),
                        "address": p.get("address"),
                    })
            result[name] = pois
        except Exception:
            result[name] = []
    return result


def haversine(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    """两点球面距离，单位米。"""
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))
