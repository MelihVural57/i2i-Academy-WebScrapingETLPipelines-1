"""
i2i Academy - Web Scraping & ETL Pipeline Homework
====================================================

Bu script 3 adimdan olusur:
  1) EXTRACT  -> books.toscrape.com sitesinden kitap verisi cekilir
  2) TRANSFORM-> ham veri Pandas ile temizlenir
  3) LOAD     -> temiz veri Docker uzerinde calisan PostgreSQL'e yazilir

Kullanim:
    python etl.py
"""

import time
import logging
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup
import pandas as pd
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# AYARLAR (kendi Docker container bilgilerinle eslesmeli)
# ---------------------------------------------------------------------------
BASE_URL = "https://books.toscrape.com/catalogue/page-{}.html"
MAX_PAGES = 3          # denemek icin 3 sayfa yeterli (istersen artir)
REQUEST_DELAY = 1.0    # saniye - siteyi yormamak icin (rate limiting)

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "booksdb",
    "user": "i2i_user",
    "password": "i2i_pass",
}

TABLE_NAME = "books"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("etl")


# ---------------------------------------------------------------------------
# 1) EXTRACT
# ---------------------------------------------------------------------------
def extract() -> list[dict]:
    """books.toscrape.com sitesinden ham veriyi ceker."""
    raw_rows = []

    rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

    for page in range(1, MAX_PAGES + 1):
        url = BASE_URL.format(page)
        log.info(f"Extracting page {page}: {url}")

        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            log.warning(f"Page {page} not reachable (status {response.status_code}), stopping.")
            break

        soup = BeautifulSoup(response.text, "html.parser")
        books = soup.select("article.product_pod")

        for book in books:
            title = book.h3.a["title"]
            price_text = book.select_one(".price_color").get_text(strip=True)
            availability_text = book.select_one(".availability").get_text(strip=True)
            rating_class = book.select_one("p.star-rating")["class"]
            rating_word = rating_class[1] if len(rating_class) > 1 else None

            raw_rows.append(
                {
                    "title": title,
                    "price_raw": price_text,
                    "availability_raw": availability_text,
                    "rating_word": rating_word,
                    "rating_numeric": rating_map.get(rating_word),
                }
            )

        time.sleep(REQUEST_DELAY)  # nazik davran, sunucuyu yorma

    log.info(f"Extraction finished: {len(raw_rows)} raw rows collected.")
    return raw_rows


# ---------------------------------------------------------------------------
# 2) TRANSFORM
# ---------------------------------------------------------------------------
def transform(raw_rows: list[dict]) -> pd.DataFrame:
    """Ham veriyi temizler ve DataFrame'e cevirir."""
    df = pd.DataFrame(raw_rows)

    if df.empty:
        log.warning("No data to transform.")
        return df

    # "£51.77" -> 51.77
    df["price"] = (
        df["price_raw"]
        .str.replace("£", "", regex=False)
        .str.replace("Â", "", regex=False)  # bazen encoding artigi gelir
        .str.strip()
        .astype(float)
    )

    # "In stock (22 available)" -> True
    df["in_stock"] = df["availability_raw"].str.contains("In stock", case=False, na=False)

    # eksik/boS rating -> None birakiyoruz, zorla doldurmuyoruz
    df["rating"] = df["rating_numeric"]

    # gereksiz ham kolonlari at
    df = df.drop(columns=["price_raw", "availability_raw", "rating_word", "rating_numeric"])

    # eksik title olan satirlari at (kritik alan)
    before = len(df)
    df = df.dropna(subset=["title"])
    dropped = before - len(df)
    if dropped:
        log.info(f"Dropped {dropped} rows with missing title.")

    # her satira calistirma zaman damgasi ekle
    df["scraped_at"] = datetime.now(timezone.utc)

    log.info(f"Transformation finished: {len(df)} clean rows.")
    return df


# ---------------------------------------------------------------------------
# 3) LOAD
# ---------------------------------------------------------------------------
def load(df: pd.DataFrame) -> int:
    """Temiz veriyi PostgreSQL'e yazar (idempotent - tekrar calistirinca duplicate olusmaz)."""
    if df.empty:
        log.warning("Nothing to load.")
        return 0

    conn_str = (
        f"postgresql+psycopg2://{DB_CONFIG['user']}:{DB_CONFIG['password']}"
        f"@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
    )
    engine = create_engine(conn_str)

    create_table_sql = f"""
    CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL UNIQUE,
        price NUMERIC(10, 2),
        in_stock BOOLEAN,
        rating INTEGER,
        scraped_at TIMESTAMPTZ
    );
    """

    upsert_sql = f"""
    INSERT INTO {TABLE_NAME} (title, price, in_stock, rating, scraped_at)
    VALUES (:title, :price, :in_stock, :rating, :scraped_at)
    ON CONFLICT (title)
    DO UPDATE SET
        price = EXCLUDED.price,
        in_stock = EXCLUDED.in_stock,
        rating = EXCLUDED.rating,
        scraped_at = EXCLUDED.scraped_at;
    """

    inserted = 0
    with engine.begin() as conn:
        conn.execute(text(create_table_sql))
        for _, row in df.iterrows():
            conn.execute(
                text(upsert_sql),
                {
                    "title": row["title"],
                    "price": row["price"],
                    "in_stock": bool(row["in_stock"]),
                    "rating": None if pd.isna(row["rating"]) else int(row["rating"]),
                    "scraped_at": row["scraped_at"],
                },
            )
            inserted += 1

    log.info(f"Load finished: {inserted} rows upserted into '{TABLE_NAME}'.")
    return inserted


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    log.info("=== ETL pipeline started ===")

    raw_rows = extract()
    df = transform(raw_rows)
    inserted = load(df)

    log.info("=== ETL pipeline summary ===")
    log.info(f"Scraped rows     : {len(raw_rows)}")
    log.info(f"Transformed rows : {len(df)}")
    log.info(f"Inserted/updated : {inserted}")
    log.info("=== ETL pipeline finished ===")


if __name__ == "__main__":
    main()
