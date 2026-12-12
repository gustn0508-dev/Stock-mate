#!/usr/bin/env python3
"""Fetch KRX market top-5, gainers/losers, and KR/US stock news into data/*.json."""

from __future__ import annotations

import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

KST = timezone(timedelta(hours=9))
UA = "Mozilla/5.0 (compatible; StockMateUpdater/1.0)"
EXCLUDE_KW = ("ETN", "ETF", "스팩", "선물", "인버스", "레버리지", "KODEX", "TIGER", "ACE ", "RISE ", "SOL ", "PLUS ")


def fetch_bytes(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(1_048_576)


def fetch_json(url: str) -> dict:
    return json.loads(fetch_bytes(url).decode("utf-8"))


def parse_num(val: str | float | int | None) -> float:
    if val is None:
        return 0.0
    s = str(val).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


def is_real_stock(name: str) -> bool:
    if not name:
        return False
    return not any(k in name for k in EXCLUDE_KW)


def is_common_stock(name: str) -> bool:
    return is_real_stock(name) and not re.search(r"(우|우B|우C|\d+우)$", name)


def format_stock(s: dict, market_label: str) -> dict:
    return {
        "name": s.get("stockName", ""),
        "code": s.get("itemCode", ""),
        "market": market_label,
        "price": int(parse_num(s.get("closePrice"))),
        "chg": round(parse_num(s.get("fluctuationsRatio")), 2),
        "val": s.get("accumulatedTradingValueKrwHangeul", "") or "",
        "url": f"https://finance.naver.com/item/main.naver?code={s.get('itemCode', '')}",
    }


def update_kr_market() -> None:
    kospi_idx = fetch_json("https://m.stock.naver.com/api/index/KOSPI/basic")
    kosdaq_idx = fetch_json("https://m.stock.naver.com/api/index/KOSDAQ/basic")

    cap_raw = fetch_json("https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=1&pageSize=15").get("stocks", [])
    top5 = [format_stock(s, "KOSPI") for s in cap_raw if is_common_stock(s.get("stockName", ""))][:5]

    up_pool = []
    for mkt, url in [
        ("KOSPI", "https://m.stock.naver.com/api/stocks/up/KOSPI?page=1&pageSize=20"),
        ("KOSDAQ", "https://m.stock.naver.com/api/stocks/up/KOSDAQ?page=1&pageSize=20"),
    ]:
        for s in fetch_json(url).get("stocks", []):
            if is_real_stock(s.get("stockName", "")):
                up_pool.append(format_stock(s, mkt))
    up_pool.sort(key=lambda x: x["chg"], reverse=True)

    down_pool = []
    for mkt, url in [
        ("KOSPI", "https://m.stock.naver.com/api/stocks/down/KOSPI?page=1&pageSize=20"),
        ("KOSDAQ", "https://m.stock.naver.com/api/stocks/down/KOSDAQ?page=1&pageSize=20"),
    ]:
        for s in fetch_json(url).get("stocks", []):
            if is_real_stock(s.get("stockName", "")):
                down_pool.append(format_stock(s, mkt))
    down_pool.sort(key=lambda x: x["chg"])

    now_kst = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    out = {
        "updated_at": now_kst,
        "indices": {
            "KOSPI": {"v": parse_num(kospi_idx.get("closePrice")), "c": parse_num(kospi_idx.get("fluctuationsRatio"))},
            "KOSDAQ": {"v": parse_num(kosdaq_idx.get("closePrice")), "c": parse_num(kosdaq_idx.get("fluctuationsRatio"))},
        },
        "top5": top5,
        "gainers": up_pool[:5],
        "losers": down_pool[:5],
    }
    (DATA_DIR / "kr-market.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated kr-market.json ({now_kst}): top5={len(top5)}, gainers={len(out['gainers'])}, losers={len(out['losers'])}")


def parse_rss(url: str, cat: str, limit: int = 8) -> list[dict]:
    raw = fetch_bytes(url)
    root = ET.fromstring(raw)
    rows = []
    for item in root.findall(".//item")[: limit * 2]:
        raw_title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        src_el = item.find("source")
        source = (src_el.text or "").strip() if src_el is not None and src_el.text else ""
        title = raw_title
        if not source and " - " in raw_title:
            title, source = raw_title.rsplit(" - ", 1)
        elif source and raw_title.endswith(" - " + source):
            title = raw_title[: -(len(source) + 3)]
        dt_str = pub
        try:
            dt = parsedate_to_datetime(pub).astimezone(KST)
            dt_str = dt.strftime("%m/%d %H:%M")
            ts = dt.timestamp()
        except Exception:
            ts = 0.0
        if title and link:
            rows.append({
                "cat": cat,
                "title": title.strip(),
                "source": source.strip() or "뉴스",
                "time": dt_str,
                "url": link,
                "_ts": ts,
            })
        if len(rows) >= limit:
            break
    return rows


def update_news() -> None:
    kr = parse_rss(
        "https://news.google.com/rss/search?q=%EC%BD%94%EC%8A%A4%ED%94%BC+%EC%A3%BC%EC%8B%9D+%EC%A6%9D%EC%8B%9C&hl=ko&gl=KR&ceid=KR:ko",
        "KR",
        8,
    )
    us = parse_rss(
        "https://news.google.com/rss/search?q=%EB%AF%B8%EA%B5%AD+%EC%A6%9D%EC%8B%9C+%EB%82%98%EC%8A%A4%EB%8B%A5&hl=ko&gl=KR&ceid=KR:ko",
        "US",
        8,
    )
    items = sorted(kr + us, key=lambda x: x.get("_ts", 0.0), reverse=True)
    for it in items:
        it.pop("_ts", None)
    now_kst = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    out = {"updated_at": now_kst, "items": items}
    (DATA_DIR / "news.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated news.json ({now_kst}): {len(items)} articles")


if __name__ == "__main__":
    update_kr_market()
    update_news()
