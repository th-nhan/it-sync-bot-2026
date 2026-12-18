import os
import json
import time
import math
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
STORE_NAME = os.getenv("FILE_SEARCH_STORE_NAME", "").strip()
SCRAPE_STATE_FILE = "state.json"
UPLOAD_STATE_FILE = "upload_state.json"

CHUNK_SIZE_TOKENS = 800
CHARS_PER_TOKEN = 4


def estimate_chunks(filepath: str) -> int:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()
        return max(1, math.ceil((len(text) / CHARS_PER_TOKEN) / CHUNK_SIZE_TOKENS))
    except OSError:
        return 0


def load_json(path: str) -> dict:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(path: str, data: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_or_create_store(client: genai.Client) -> str:
    global STORE_NAME
    if STORE_NAME:
        return STORE_NAME

    store = client.file_search_stores.create(
        config={"display_name": "OptiBot Knowledge Base"}
    )
    STORE_NAME = store.name
    print(f"[INFO] Đã tạo File Search Store mới: {STORE_NAME}")
    print(f"[INFO] Hãy dán FILE_SEARCH_STORE_NAME={STORE_NAME} vào .env / GitHub Secrets cho các lần chạy sau.")
    return STORE_NAME


def sync_to_gemini_store():
    if not API_KEY:
        raise ValueError("Thiếu GEMINI_API_KEY trong biến môi trường hoặc file .env")

    client = genai.Client(api_key=API_KEY)
    store_name = get_or_create_store(client)

    scrape_state = load_json(SCRAPE_STATE_FILE)
    upload_state = load_json(UPLOAD_STATE_FILE)

    added, updated, skipped = 0, 0, 0
    total_chunks_embedded = 0

    for art_id, info in scrape_state.items():
        filepath = info.get("file")
        new_hash = info.get("hash")

        if not filepath or not os.path.exists(filepath):
            continue

        prev = upload_state.get(art_id)

        # 1. Không thay đổi -> Bỏ qua
        if prev and prev.get("hash") == new_hash:
            skipped += 1
            continue

        # 2. Nếu bài viết đã cập nhật -> xóa document cũ nếu có tên lưu lại
        if prev and prev.get("doc_name"):
            try:
                client.file_search_stores.documents.delete(name=prev["doc_name"])
            except Exception as e:
                print(f"[WARN] Không thể xóa document cũ {prev['doc_name']}: {e}")
            status = "updated"
        else:
            status = "added"

        # 3. Upload & tự động chunk/embed vào File Search Store
        operation = client.file_search_stores.upload_to_file_search_store(
            file_search_store_name=store_name,
            file=filepath,
            config={"display_name": info.get("slug", art_id),"mime_type": "text/markdown",},
        )

        # Chờ API index xong
        while not operation.done:
            time.sleep(2)
            operation = client.operations.get(operation)

        doc_name = getattr(getattr(operation, "response", None), "document_name", "")
        chunks = estimate_chunks(filepath)
        total_chunks_embedded += chunks

        upload_state[art_id] = {
            "title": info.get("title"),
            "file": filepath,
            "hash": new_hash,
            "doc_name": doc_name,
            "chunks_est": chunks,
        }

        if status == "added":
            added += 1
        else:
            updated += 1

        print(f"[{status.upper()}] {filepath} (~{chunks} chunks)")

    save_json(UPLOAD_STATE_FILE, upload_state)

    print("\n===== SYNC SUMMARY =====")
    print(f"File Search Store : {store_name}")
    print(f"Added             : {added}")
    print(f"Updated           : {updated}")
    print(f"Skipped           : {skipped}")
    print(f"Total embedded    : {added + updated} files (~{total_chunks_embedded} chunks)")
    print("========================")


if __name__ == "__main__":
    sync_to_gemini_store()