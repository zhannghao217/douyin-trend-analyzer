"""
Flask web dashboard for keyword trend analysis.
"""
import json
import threading
from flask import Flask, render_template, request, jsonify

from scraper import (
    search_douyin_posts, search_xhs_posts,
    compute_report, generate_demo_report,
)

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

# In-memory cache
cache = {}


def _analyze_async(keyword: str, platform: str, demo: bool):
    """Run analysis in background, store in cache."""
    cache_key = f"{platform}:{keyword}"
    cache[cache_key] = {"status": "running"}

    try:
        if demo or platform == "demo":
            report = generate_demo_report(keyword, "douyin")
            report2 = generate_demo_report(keyword, "xiaohongshu")
            cache[cache_key] = {
                "status": "done",
                "douyin": _report_to_dict(report),
                "xiaohongshu": _report_to_dict(report2),
                "keyword": keyword,
            }
        elif platform == "douyin":
            posts = search_douyin_posts(keyword)
            report = compute_report(keyword, "douyin", posts)
            cache[cache_key] = {"status": "done", "douyin": _report_to_dict(report), "keyword": keyword}
        elif platform == "xiaohongshu":
            posts = search_xhs_posts(keyword)
            report = compute_report(keyword, "xiaohongshu", posts)
            cache[cache_key] = {"status": "done", "xiaohongshu": _report_to_dict(report), "keyword": keyword}
        else:
            # Both platforms
            dy_posts = search_douyin_posts(keyword)
            xhs_posts = search_xhs_posts(keyword)
            dy_report = compute_report(keyword, "douyin", dy_posts)
            xhs_report = compute_report(keyword, "xiaohongshu", xhs_posts)
            cache[cache_key] = {
                "status": "done",
                "douyin": _report_to_dict(dy_report),
                "xiaohongshu": _report_to_dict(xhs_report),
                "keyword": keyword,
            }
    except Exception as e:
        cache[cache_key] = {"status": "error", "message": str(e)}


def _report_to_dict(r) -> dict:
    return {
        "keyword": r.keyword,
        "platform": r.platform,
        "total_views": r.total_views,
        "total_posts": r.total_posts,
        "avg_likes": round(r.avg_likes, 1),
        "avg_comments": round(r.avg_comments, 1),
        "engagement_rate": round(r.engagement_rate, 1),
        "trending_score": r.trending_score,
        "top_posts": [
            {
                "title": p.title,
                "author": p.author,
                "likes": p.likes,
                "comments": p.comments,
                "shares": p.shares,
                "time": p.publish_time,
                "url": p.url,
            }
            for p in (r.top_posts or [])[:10]
        ],
        "related_keywords": r.related_keywords or [],
        "scraped_at": r.scraped_at,
    }


# ---- Routes ----

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(force=True)
    keyword = (data.get("keyword") or "").strip()
    platform = data.get("platform", "both")
    demo = data.get("demo", True)

    if not keyword:
        return jsonify({"status": "error", "message": "请输入关键词"}), 400

    cache_key = f"{platform}:{keyword}"

    # Return cached result
    if cache_key in cache and cache[cache_key].get("status") == "done":
        return jsonify(cache[cache_key])

    # Start async analysis
    t = threading.Thread(target=_analyze_async, args=(keyword, platform, demo))
    t.start()
    t.join(timeout=10)  # wait up to 10s

    if cache_key in cache:
        return jsonify(cache[cache_key])

    return jsonify({"status": "running", "message": "分析中，请稍后刷新..."})


@app.route("/api/compare", methods=["POST"])
def compare():
    """Compare multiple keywords."""
    data = request.get_json(force=True)
    keywords = data.get("keywords", [])
    if not keywords:
        return jsonify({"status": "error", "message": "请提供关键词列表"}), 400

    results = []
    for kw in keywords[:5]:
        cache_key = f"both:{kw}"
        if cache_key in cache and cache[cache_key].get("status") == "done":
            results.append(cache[cache_key])
        else:
            dy = generate_demo_report(kw, "douyin")
            xhs = generate_demo_report(kw, "xiaohongshu")
            entry = {
                "status": "done",
                "keyword": kw,
                "douyin": _report_to_dict(dy),
                "xiaohongshu": _report_to_dict(xhs),
            }
            results.append(entry)

    return jsonify({"status": "done", "results": results})


if __name__ == "__main__":
    print("🚀 Trend Analyzer Dashboard")
    print("   http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
