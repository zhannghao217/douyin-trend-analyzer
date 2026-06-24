"""
Keyword trend scraper for Douyin & Xiaohongshu.
Uses platform search APIs + public endpoints.
"""
import re
import json
import time
import hashlib
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class TrendItem:
    platform: str          # "douyin" | "xiaohongshu"
    keyword: str
    title: str
    author: str
    likes: int
    comments: int
    shares: int
    publish_time: str
    url: str

@dataclass
class KeywordReport:
    keyword: str
    platform: str
    total_views: int
    total_posts: int
    avg_likes: float
    avg_comments: float
    engagement_rate: float   # (likes+comments+shares)/views
    trending_score: float    # composite 0-100
    top_posts: list = field(default_factory=list)
    related_keywords: list = field(default_factory=list)
    scraped_at: str = ""

# ---------------------------------------------------------------------------
# Douyin (抖音) — uses web search API
# ---------------------------------------------------------------------------

DOUYIN_SEARCH_URL = "https://www.douyin.com/search/{}"
DOUYIN_API_SUGGEST = (
    "https://www.douyin.com/aweme/v1/web/search/item/suggest/?"
    "device_platform=webapp&aid=6383&keyword={}"
)
DOUYIN_API_GENERAL = (
    "https://www.douyin.com/aweme/v1/web/general/search/single/?"
    "device_platform=webapp&aid=6383&search_source=normal_search&"
    "keyword={}&offset={}&count=20"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.douyin.com/",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def search_douyin_suggest(keyword: str) -> list[str]:
    """Get Douyin search suggestions (related keywords)."""
    try:
        url = DOUYIN_API_SUGGEST.format(keyword)
        resp = requests.get(url, headers=HEADERS, timeout=10)
        data = resp.json()
        words = []
        for item in data.get("sug_list", []):
            w = item.get("sug_name", "") or item.get("word", "")
            if w and w != keyword:
                words.append(w)
        return words[:10]
    except Exception:
        return []


def search_douyin_posts(keyword: str, limit: int = 30) -> list[TrendItem]:
    """Search Douyin posts by keyword. Returns parsed TrendItems."""
    results = []
    offset = 0
    session = requests.Session()
    session.headers.update(HEADERS)

    while len(results) < limit:
        try:
            url = DOUYIN_API_GENERAL.format(keyword, offset)
            resp = session.get(url, timeout=10)
            data = resp.json()

            items = data.get("data", [])
            if not items:
                break

            for item in items:
                aweme = item.get("aweme_info") or item
                if not aweme:
                    continue
                stats = aweme.get("statistics", {})
                results.append(TrendItem(
                    platform="douyin",
                    keyword=keyword,
                    title=aweme.get("desc", "")[:80],
                    author=aweme.get("author", {}).get("nickname", "未知"),
                    likes=stats.get("digg_count", 0),
                    comments=stats.get("comment_count", 0),
                    shares=stats.get("share_count", 0),
                    publish_time=datetime.fromtimestamp(
                        aweme.get("create_time", 0)
                    ).strftime("%Y-%m-%d") if aweme.get("create_time") else "未知",
                    url=f"https://www.douyin.com/video/{aweme.get('aweme_id','')}",
                ))
            offset += 20
            time.sleep(0.8)   # rate limit
        except Exception as e:
            print(f"  [douyin] page err: {e}")
            break

    return results[:limit]


# ---------------------------------------------------------------------------
# Xiaohongshu (小红书) — uses web search
# ---------------------------------------------------------------------------

XHS_SEARCH_URL = "https://www.xiaohongshu.com/search_result?keyword={}"
XHS_API_SEARCH = (
    "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes?"
    "keyword={}&page={}&page_size=20&sort=general"
)

XHS_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.xiaohongshu.com/",
    "Accept": "application/json",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def search_xhs_suggest(keyword: str) -> list[str]:
    """Get XHS search suggestions."""
    try:
        url = (
            "https://edith.xiaohongshu.com/api/sns/web/v1/search/guide?"
            f"keyword={keyword}"
        )
        resp = requests.get(url, headers=XHS_HEADERS, timeout=10)
        data = resp.json()
        words = []
        for item in data.get("data", {}).get("sug_items", []):
            w = item.get("text", "")
            if w and w != keyword:
                words.append(w)
        return words[:10]
    except Exception:
        return []


def search_xhs_posts(keyword: str, limit: int = 30) -> list[TrendItem]:
    """Search Xiaohongshu notes by keyword."""
    results = []
    page = 1

    while len(results) < limit:
        try:
            url = XHS_API_SEARCH.format(keyword, page)
            resp = requests.get(url, headers=XHS_HEADERS, timeout=10)
            data = resp.json()

            notes = data.get("data", {}).get("items", [])
            if not notes:
                break

            for note in notes:
                nc = note.get("note_card") or note
                interact = nc.get("interact_info", {})
                results.append(TrendItem(
                    platform="xiaohongshu",
                    keyword=keyword,
                    title=nc.get("display_title", "")[:80],
                    author=nc.get("user", {}).get("nickname", "未知"),
                    likes=int(interact.get("liked_count", 0)),
                    comments=int(interact.get("comment_count", 0)),
                    shares=int(interact.get("share_count", 0)),
                    publish_time=datetime.fromtimestamp(
                        nc.get("time", 0) / 1000
                    ).strftime("%Y-%m-%d") if nc.get("time") else "未知",
                    url=f"https://www.xiaohongshu.com/explore/{nc.get('note_id','')}",
                ))
            page += 1
            time.sleep(1.0)
        except Exception as e:
            print(f"  [xhs] page err: {e}")
            break

    return results[:limit]


# ---------------------------------------------------------------------------
# Trend scoring engine
# ---------------------------------------------------------------------------

def compute_report(keyword: str, platform: str, posts: list[TrendItem]) -> KeywordReport:
    """Compute composite trend score from post data."""
    if not posts:
        return KeywordReport(
            keyword=keyword, platform=platform,
            total_views=0, total_posts=0,
            avg_likes=0, avg_comments=0,
            engagement_rate=0, trending_score=0,
            scraped_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )

    total_likes = sum(p.likes for p in posts)
    total_comments = sum(p.comments for p in posts)
    total_shares = sum(p.shares for p in posts)
    n = len(posts)

    # Engagement rate (normalized)
    avg_engagement = (total_likes + total_comments * 2 + total_shares * 3) / max(n, 1)

    # Trending score 0-100
    # Based on: avg likes, comment ratio, share ratio, volume
    like_score = min(total_likes / max(n, 1) / 500, 1.0) * 40
    comment_score = min(total_comments / max(n, 1) / 50, 1.0) * 30
    share_score = min(total_shares / max(n, 1) / 100, 1.0) * 20
    volume_score = min(n / 30, 1.0) * 10
    trending = min(like_score + comment_score + share_score + volume_score, 100)

    # Related keywords
    if platform == "douyin":
        related = search_douyin_suggest(keyword)
    else:
        related = search_xhs_suggest(keyword)

    return KeywordReport(
        keyword=keyword,
        platform=platform,
        total_views=total_likes * 15,   # rough estimate
        total_posts=n,
        avg_likes=total_likes / max(n, 1),
        avg_comments=total_comments / max(n, 1),
        engagement_rate=avg_engagement,
        trending_score=round(trending, 1),
        top_posts=sorted(posts, key=lambda p: p.likes, reverse=True)[:10],
        related_keywords=related,
        scraped_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )


# ---------------------------------------------------------------------------
# Demo data (for portfolio showcase when APIs are rate-limited)
# ---------------------------------------------------------------------------

def generate_demo_report(keyword: str, platform: str = "douyin") -> KeywordReport:
    """Generate realistic demo data for portfolio display."""
    import random
    rng = random.Random(hash(keyword) % (2**31))

    posts = []
    templates = [
        "震惊！{k}的秘诀终于公开了 🤯",
        "关于{k}你必须知道的3件事",
        "{k}新手入门指南，收藏这一篇就够了",
        "我用{k}一个月后的真实感受",
        "2024最火的{k}趋势分析 📊",
        "别再被{k}割韭菜了！避坑指南",
        "{k}深度评测：值不值得买？",
        "保姆级{k}教程，手把手教你",
        "身边人都不知道的{k}冷知识",
        "对比了20个{k}产品，只推荐这3个",
    ]

    for i in range(30):
        title = rng.choice(templates).replace("{k}", keyword)
        posts.append(TrendItem(
            platform=platform,
            keyword=keyword,
            title=title,
            author=f"用户{rng.randint(1000, 9999)}",
            likes=rng.randint(50, 50000),
            comments=rng.randint(5, 3000),
            shares=rng.randint(10, 8000),
            publish_time=f"2024-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}",
            url=f"https://www.{'douyin.com' if platform=='douyin' else 'xiaohongshu.com'}/example",
        ))

    total_likes = sum(p.likes for p in posts)
    total_comments = sum(p.comments for p in posts)
    total_shares = sum(p.shares for p in posts)
    n = len(posts)

    return KeywordReport(
        keyword=keyword, platform=platform,
        total_views=total_likes * 15,
        total_posts=n,
        avg_likes=total_likes / n,
        avg_comments=total_comments / n,
        engagement_rate=(total_likes + total_comments * 2 + total_shares * 3) / n,
        trending_score=round(rng.uniform(35, 95), 1),
        top_posts=sorted(posts, key=lambda p: p.likes, reverse=True)[:10],
        related_keywords=[f"{keyword}教程", f"{keyword}推荐", f"{keyword}测评",
                          f"{keyword}新手", f"{keyword}对比", f"{keyword}排行"],
        scraped_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )
