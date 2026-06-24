#!/usr/bin/env python3
"""
📊 Keyword Trend Analyzer — Douyin & Xiaohongshu
=================================================
Usage:
  python main.py <keyword>              # Analyze on both platforms
  python main.py <keyword> --platform douyin    # Douyin only
  python main.py <keyword> --platform xhs       # Xiaohongshu only
  python main.py <keyword> --demo               # Demo data (no network)
  python main.py web                            # Start web dashboard

Examples:
  python main.py "AI绘画"
  python main.py "减肥方法" --demo
  python main.py web
"""
import sys
import json
from datetime import datetime

from scraper import (
    search_douyin_posts, search_xhs_posts,
    compute_report, generate_demo_report,
    search_douyin_suggest, search_xhs_suggest,
)

# ---- CLI output helpers ----
C = {
    "reset": "\033[0m", "bold": "\033[1m",
    "red": "\033[91m", "green": "\033[92m", "yellow": "\033[93m",
    "blue": "\033[94m", "cyan": "\033[96m",
}

def header(text: str):
    print(f"\n{C['bold']}{C['cyan']}{'='*60}{C['reset']}")
    print(f"{C['bold']}{C['cyan']}  {text}{C['reset']}")
    print(f"{C['bold']}{C['cyan']}{'='*60}{C['reset']}\n")

def print_report(r):
    """Pretty-print a keyword report to terminal."""
    emoji = "🎵" if r.platform == "douyin" else "📕"
    print(f"  {emoji} 平台: {r.platform}")
    print(f"  🔥 热度分: {C['bold']}{r.trending_score}/100{C['reset']}")

    # Color the score
    if r.trending_score >= 80:
        bar = f"{C['red']}{'█' * int(r.trending_score/5)}{C['reset']}"
    elif r.trending_score >= 50:
        bar = f"{C['yellow']}{'█' * int(r.trending_score/5)}{C['reset']}"
    else:
        bar = f"{C['green']}{'█' * int(r.trending_score/5)}{C['reset']}"
    print(f"     [{bar}{' ' * (20 - int(r.trending_score/5))}]")

    print(f"  👀 预估曝光: {r.total_views:,}")
    print(f"  📝 分析帖子: {r.total_posts}")
    print(f"  ❤️  平均点赞: {r.avg_likes:,.1f}")
    print(f"  💬 平均评论: {r.avg_comments:,.1f}")
    print(f"  📊 互动率: {r.engagement_rate:,.1f}")

    if r.related_keywords:
        tags = "  ".join(f"[{w}]" for w in r.related_keywords[:8])
        print(f"  🏷️  关联热词: {tags}")

    if r.top_posts:
        print(f"\n  {C['bold']}🔥 热门 Top 5:{C['reset']}")
        for i, p in enumerate(r.top_posts[:5], 1):
            print(f"  {i}. {p.title[:60]}")
            print(f"     👍{p.likes:,}  💬{p.comments:,}  🔄{p.shares:,}  |  {p.author}  {p.publish_time}")

    print(f"\n  ⏱️  分析时间: {r.scraped_at}")


def export_json(reports: list, filename: str = None):
    """Export reports to JSON file."""
    if not filename:
        filename = f"trend_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    data = []
    for r in reports:
        data.append({
            "keyword": r.keyword,
            "platform": r.platform,
            "trending_score": r.trending_score,
            "total_views": r.total_views,
            "total_posts": r.total_posts,
            "avg_likes": r.avg_likes,
            "avg_comments": r.avg_comments,
            "engagement_rate": r.engagement_rate,
            "top_posts": [{"title": p.title, "likes": p.likes, "url": p.url}
                          for p in (r.top_posts or [])[:5]],
            "related_keywords": r.related_keywords,
        })
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"\n  📁 报告已导出: {filename}")
    return filename


# ---- Main ----
def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    cmd = sys.argv[1].lower()

    # Web mode
    if cmd == "web":
        from dashboard import app
        app.run(debug=True, host="0.0.0.0", port=5000)
        return

    # Keyword mode
    keyword = sys.argv[1]
    platform = "both"
    demo = False

    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--platform" and i + 1 < len(sys.argv):
            platform = sys.argv[i + 1].lower()
            i += 2
        elif sys.argv[i] == "--demo":
            demo = True
            i += 1
        elif sys.argv[i] == "--export":
            i += 1
        else:
            i += 1

    header(f"关键词分析: {keyword}")

    reports = []

    if demo:
        print("  ℹ️  演示模式（无网络请求，随机模拟数据）\n")
        r1 = generate_demo_report(keyword, "douyin")
        r2 = generate_demo_report(keyword, "xiaohongshu")
        reports = [r1, r2]
        for r in reports:
            print_report(r)
    elif platform == "douyin":
        print("  🔍 正在搜索抖音...")
        posts = search_douyin_posts(keyword)
        r = compute_report(keyword, "douyin", posts)
        reports = [r]
        print_report(r)
    elif platform in ("xhs", "xiaohongshu"):
        print("  🔍 正在搜索小红书...")
        posts = search_xhs_posts(keyword)
        r = compute_report(keyword, "xiaohongshu", posts)
        reports = [r]
        print_report(r)
    else:
        print("  🔍 正在搜索抖音...")
        dy_posts = search_douyin_posts(keyword)
        dy = compute_report(keyword, "douyin", dy_posts)
        reports.append(dy)

        print("  🔍 正在搜索小红书...")
        xhs_posts = search_xhs_posts(keyword)
        xhs = compute_report(keyword, "xiaohongshu", xhs_posts)
        reports.append(xhs)

        for r in reports:
            print_report(r)

    # Export
    if "--export" in sys.argv:
        export_json(reports)

    # Summary
    if len(reports) >= 2:
        avg = (reports[0].trending_score + reports[1].trending_score) / 2
        print(f"\n  {C['bold']}📊 综合热度分: {avg:.1f}/100{C['reset']}\n")


if __name__ == "__main__":
    main()
