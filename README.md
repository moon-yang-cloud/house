# HouseSearch · 附近租房聚合

选一个地理位置，聚合多个渠道的租房信息，在地图上展示，并提供"中介式"的周边配套信息和筛选功能。

## 功能

- 🗺️ 地图选点 / 地名定位（高德地图）
- 📡 多数据源可插拔抓取（已实现：豆瓣租房小组、房天下；预留接口可扩展）
- 📍 房源自动地理编码，按距离推荐附近房源
- 🏘️ 房源详情含周边配套（地铁、超市、医院、学校等），代替中介信息
- 🔎 按价格、户型、楼层筛选

## 目录结构

```
HouseSearch/
├── app/
│   ├── main.py          # FastAPI 入口（API + 托管前端）
│   ├── config.py        # 配置（读 .env）
│   ├── database.py      # SQLite
│   ├── models.py        # 房源数据模型
│   ├── amap.py          # 高德：地理编码 / 周边POI / 距离
│   ├── crawler.py       # 抓取调度 + 入库 + 地理编码
│   ├── crud.py          # 附近查询 + 筛选
│   └── sources/         # 数据源适配器
│       ├── base.py      #   基类（新增平台从这里继承）
│       ├── parse.py     #   文本解析（价格/户型/楼层/面积/地址）
│       ├── douban.py    #   豆瓣租房小组
│       ├── fang.py      #   房天下
│       └── registry.py  #   数据源注册表
├── frontend/            # 原生 HTML/JS 前端（高德 JS 地图）
├── crawl_cli.py         # 命令行抓取（可做定时任务）
├── requirements.txt
└── .env.example
```

## 快速开始

1) 安装依赖
```
pip install -r requirements.txt
```

2) 配置高德 Key：复制 `.env.example` 为 `.env`，填入你的 Key
- `AMAP_WEB_KEY`：高德控制台 → 应用管理 → 新建「Web服务」类型 Key（后端用）
- `AMAP_JS_KEY`：再建一个「Web端(JS API)」类型 Key（前端地图用）
- `AMAP_JS_SECURITY`：JS Key 的安全密钥

3) 启动服务
```
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
浏览器打开 http://localhost:8000

4) 抓房源：点页面里的「抓取最新房源」，或命令行
```
python crawl_cli.py --city 上海 --max 40
```

## 给朋友用（部署）

- 同一局域网：用 `--host 0.0.0.0` 启动后，朋友访问 `http://你的内网IP:8000`
- 公网：放到一台云服务器上同样方式启动，建议加 Nginx 反代 + HTTPS
- 定时更新房源：把 `crawl_cli.py` 加到 Windows「任务计划程序」或 Linux cron，定期跑

## 关于数据源（重要）

- 豆瓣、房天下等平台无开放 API，本项目通过网页抓取获取数据，属于平台条款的灰色地带。
  **请控制频率、仅供个人/朋友小范围使用，切勿大规模或商用。**
- 豆瓣未登录可能返回 403，可在 `.env` 增加 `DOUBAN_COOKIE=...`（登录后浏览器复制）提升成功率。
- 小红书、贝壳等强反爬平台未实现；如需接入，在 `app/sources/` 新建适配器并在 `registry.py` 注册即可。

## 扩展新数据源

1. 在 `app/sources/` 新建 `xxx.py`，写一个继承 `BaseSource` 的类，实现 `fetch(city, max_items)` 返回 `list[RawListing]`
2. 在 `app/sources/registry.py` 的 `_SOURCES` 里登记
3. 前端会自动出现该数据源的勾选项
