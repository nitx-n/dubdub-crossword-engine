import json, os, re
import feedparser
from urllib.parse import quote

TOPIC_QUERIES = {
    "sports": "cricket OR football OR sports",
    "entertainment": "bollywood OR hollywood OR film OR music OR celebrity",
    "current_affairs": "india politics OR business OR economy OR technology",
    "other": "science OR weather OR lifestyle",
}


def fetch_news_for_date(news_date: str, cache_dir: str = "data"):
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"news_{news_date}.json")
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)

    articles = []
    for topic, q in TOPIC_QUERIES.items():
        url = f"https://news.google.com/rss/search?q={quote(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(url)
        for entry in feed.entries[:12]:
            title = re.sub(r"\s+-\s+[^-]+$", "", entry.get("title", "")).strip()
            summary = re.sub(r"<[^>]+>", "", entry.get("summary", title)).strip()
            link = entry.get("link", "https://news.google.com")
            if title and link.startswith("http"):
                articles.append({
                    "topic": topic,
                    "title": title,
                    "summary": summary or title,
                    "url": link,
                    "published_date": news_date,
                })

    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2)
    return articles