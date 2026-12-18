from scraper import fetch_articles, fetch_search_articles, save_articles_to_md, MAX_ARTICLES
from uploader import sync_to_gemini_store


def main():
    print("=== BẮT ĐẦU SCRAPE ===")
    articles = fetch_articles(MAX_ARTICLES)
    seen_ids = {str(a["id"]) for a in articles}

    for q in ["youtube", "how to add a youtube video", "youtube app"]:
        for art in fetch_search_articles(q, limit=10):
            art_id = str(art["id"])
            if art_id not in seen_ids:
                articles.append(art)
                seen_ids.add(art_id)

    save_articles_to_md(articles)

    print("\n=== BẮT ĐẦU DELTA SYNC LÊN GEMINI ===")
    sync_to_gemini_store()
    print("\n=== HOÀN TẤT (EXIT 0) ===")


if __name__ == "__main__":
    main()