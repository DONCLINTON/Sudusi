#!/usr/bin/env python3
"""Submit every published Sudusi article URL to IndexNow in compliant batches."""
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_ANON_KEY = os.environ["SUPABASE_ANON_KEY"]
SITE = os.environ.get("SITE_URL", "https://sudusi.netlify.app").rstrip("/")
INDEXNOW_KEY = os.environ["INDEXNOW_KEY"]
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
PAGE_SIZE = 1000
BATCH_SIZE = 10000


def fetch_page(offset):
    url = (
        f"{SUPABASE_URL}/rest/v1/articles"
        f"?select=id,slug&source=eq.sudusi&status=eq.published"
        f"&order=date.asc&limit={PAGE_SIZE}&offset={offset}"
    )
    request = Request(url, headers={
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
        "Accept": "application/json",
    })
    with urlopen(request, timeout=30) as response:
        rows = json.loads(response.read().decode("utf-8"))
    if not isinstance(rows, list):
        raise RuntimeError("Supabase returned an unexpected response.")
    return rows


def submit_batch(urls, batch_number):
    payload = {
        "host": SITE.split("://", 1)[1],
        "key": INDEXNOW_KEY,
        "keyLocation": f"{SITE}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }
    data = json.dumps(payload).encode("utf-8")
    request = Request(
        INDEXNOW_ENDPOINT,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    last_error = None
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                status = response.status
                detail = response.read(500).decode("utf-8", "replace")
                if status in (200, 202):
                    print(f"Batch {batch_number}: accepted {len(urls)} URLs (HTTP {status})")
                    return
                last_error = f"HTTP {status}: {detail}"
                if status != 429 and status < 500:
                    break
        except HTTPError as error:
            detail = error.read(500).decode("utf-8", "replace")
            last_error = f"HTTP {error.code}: {detail}"
            if error.code != 429 and error.code < 500:
                break
        except (URLError, TimeoutError) as error:
            last_error = str(error)
        if attempt < 2:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Batch {batch_number} failed: {last_error}")


def main():
    urls = []
    seen = set()
    offset = 0
    while True:
        rows = fetch_page(offset)
        for row in rows:
            slug_or_id = row.get("slug") or row.get("id")
            if not slug_or_id:
                continue
            url = f"{SITE}/article/{quote(str(slug_or_id), safe='')}"
            if url not in seen:
                seen.add(url)
                urls.append(url)
        print(f"Fetched {len(rows)} rows at offset {offset}; unique published URLs: {len(urls)}")
        if len(rows) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

    if not urls:
        print("No published article URLs found; nothing to submit.")
        return

    total_batches = (len(urls) + BATCH_SIZE - 1) // BATCH_SIZE
    for start in range(0, len(urls), BATCH_SIZE):
        batch_number = start // BATCH_SIZE + 1
        submit_batch(urls[start:start + BATCH_SIZE], batch_number)
    print(f"COMPLETE: IndexNow accepted submission batches for {len(urls)} published article URLs across {total_batches} batch(es).")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
