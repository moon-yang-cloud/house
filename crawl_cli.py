"""命令行抓取：python crawl_cli.py --city 上海 --max 40

适合放进定时任务（Windows 计划任务）定期更新房源。
"""
import argparse

from app.crawler import crawl
from app.database import init_db


def main():
    p = argparse.ArgumentParser(description="HouseSearch 抓取工具")
    p.add_argument("--city", default=None, help="城市，默认取 .env 的 DEFAULT_CITY")
    p.add_argument("--sources", default=None, help="逗号分隔数据源，留空=全部 (douban,fang)")
    p.add_argument("--max", type=int, default=50, help="每个源最多抓取条数")
    args = p.parse_args()

    init_db()
    srcs = [s.strip() for s in args.sources.split(",")] if args.sources else None
    stats = crawl(city=args.city, sources=srcs, max_items=args.max)
    print("抓取结果：")
    for k, v in stats.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
