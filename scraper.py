import os
import re
import json
import hashlib
import requests
from markdownify import markdownify as md

BASE_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json"
OUTPUT_DIR = "articles"
MAX_ARTICLES = 40  # Lấy dư để chắc chắn >= 30 bài


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def html_to_clean_markdown(html_content: str) -> str:
    if not html_content:
        return ""
    # Chuyển HTML -> Markdown, dùng heading kiểu # (ATX)
    markdown = md(html_content, heading_style="ATX", strip=["script", "style", "iframe"])
    # Loại bỏ các dòng trống dư thừa
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)
    return markdown.strip()


def fetch_articles(limit: int = MAX_ARTICLES):
    articles = []
    url = f"{BASE_URL}?per_page=30&page=1"

    while url and len(articles) < limit:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        for item in data.get("articles", []):
            # Bỏ qua bài viết nháp hoặc trống
            if item.get("draft") or not item.get("body"):
                continue
            articles.append(item)
            if len(articles) >= limit:
                break

        url = data.get("next_page")

    return articles


def save_articles_to_md(articles):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    metadata = {}

    for art in articles:
        art_id = str(art["id"])
        title = art.get("title", "Untitled")
        html_url = art.get("html_url", "")
        updated_at = art.get("updated_at", "")
        slug = slugify(title) or art_id
        filepath = os.path.join(OUTPUT_DIR, f"{slug}.md")

        body_md = html_to_clean_markdown(art.get("body", ""))
        full_md = f"# {title}\n\nArticle URL: {html_url}\nUpdated At: {updated_at}\n\n---\n\n{body_md}\n"

        # Tính hash để dùng cho tính năng delta sync ở Bước 2 & 3
        content_hash = hashlib.md5(full_md.encode("utf-8")).hexdigest()

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(full_md)

        metadata[art_id] = {
            "title": title,
            "slug": slug,
            "file": filepath,
            "url": html_url,
            "updated_at": updated_at,
            "hash": content_hash,
        }

    # Lưu metadata để lần sau so sánh added / updated / skipped
    with open("state.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print(f"Đã cào và lưu thành công {len(articles)} bài viết vào thư mục '{OUTPUT_DIR}/'.")

SEARCH_URL = "https://support.optisigns.com/api/v2/help_center/articles/search.json"


def fetch_search_articles(query: str, limit: int = 5):
    resp = requests.get(
        SEARCH_URL,
        params={"query": query, "locale": "en-us", "per_page": limit},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return [
        item for item in data.get("results", [])
        if not item.get("draft") and item.get("body")
    ]

if __name__ == "__main__":
    articles = fetch_articles(MAX_ARTICLES)
    seen_ids = {str(a["id"]) for a in articles}

    for art in fetch_search_articles("youtube", limit=5):
        if str(art["id"]) not in seen_ids:
            articles.append(art)
            seen_ids.add(str(art["id"]))

    save_articles_to_md(articles)