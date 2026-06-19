from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, DateTime, UniqueConstraint

from .database import Base


class Listing(Base):
    """一条租房房源信息（来自各数据源，结构尽量统一）。"""

    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("source", "source_id", name="uq_source_item"),)

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(32), index=True)        # 数据源：douban / fang ...
    source_id = Column(String(128), index=True)    # 源内唯一ID（用于去重）
    url = Column(String(512))                       # 原帖链接

    title = Column(String(512))
    description = Column(Text, default="")

    # 结构化字段（尽力解析，缺失为 None）
    price = Column(Integer, index=True)             # 月租，单位元
    layout = Column(String(64))                     # 户型，如 "2室1厅"
    rooms = Column(Integer)                         # 室数量（用于筛选）
    floor = Column(Integer)                         # 楼层
    area = Column(Float)                            # 面积 m²
    district = Column(String(64), index=True)       # 区域/商圈
    community = Column(String(128))                 # 小区名

    # 地理信息（由高德地理编码得到）
    address_text = Column(String(256))              # 用于地理编码的文本
    lng = Column(Float, index=True)
    lat = Column(Float, index=True)
    geocoded = Column(Integer, default=0)           # 0未尝试 1成功 2失败

    contact = Column(String(128), default="")
    posted_at = Column(DateTime)                    # 原帖发布时间（若有）
    created_at = Column(DateTime, default=datetime.utcnow)
