# i2i Academy - Web Scraping & ETL Pipeline Ödevi
## Sıfırdan, Adım Adım Uygulama Rehberi

Bu rehber hiçbir ön bilgin olmadığını varsayarak yazıldı. Sırayı bozmadan, adım adım ilerle.

---

## ADIM 0 - Elindeki dosyalar

Bu klasörde 2 dosya var:
- `etl.py` -> asıl Python programı (scraping + temizleme + veritabanına yazma)
- `requirements.txt` -> programın ihtiyaç duyduğu kütüphanelerin listesi

---

## ADIM 1 - Python'ın kurulu olduğunu kontrol et

Bilgisayarında terminal / komut satırı aç (Windows'ta "cmd" veya "PowerShell", Mac'te "Terminal") ve şunu yaz:

```bash
python --version
```

Eğer bir sürüm numarası görürsen (örn. `Python 3.11.4`) Python kurulu demektir, ADIM 2'ye geç.
Görmezsen: https://www.python.org/downloads/ adresinden Python indir, kurarken "Add Python to PATH" kutucuğunu MUTLAKA işaretle.

---

## ADIM 2 - Docker Desktop'ı kur ve aç

1. https://www.docker.com/products/docker-desktop/ adresinden bilgisayarına uygun Docker Desktop'ı indir.
2. Kur, bilgisayarı gerekiyorsa yeniden başlat.
3. Docker Desktop uygulamasını aç ve sol altta "Engine running" (yeşil) yazısını görene kadar bekle.

Docker, PostgreSQL veritabanını senin bilgisayarına kurmadan, izole bir "kutu" (container) içinde çalıştırmanı sağlayan bir araç.

---

## ADIM 3 - PostgreSQL container'ını başlat

Terminale şu tek satırlık komutu yapıştır ve Enter'a bas:

```bash
docker run --name i2i-postgres -e POSTGRES_DB=booksdb -e POSTGRES_USER=i2i_user -e POSTGRES_PASSWORD=i2i_pass -p 5432:5432 -d postgres:16
```

Bu komut ne yapıyor?
- `--name i2i-postgres` -> container'a bir isim veriyor
- `-e POSTGRES_DB=booksdb` -> `booksdb` adında bir veritabanı oluşturuyor
- `-e POSTGRES_USER / PASSWORD` -> kullanıcı adı ve şifre tanımlıyor
- `-p 5432:5432` -> container'ın içindeki veritabanı portunu senin bilgisayarına açıyor
- `-d postgres:16` -> resmi PostgreSQL 16 imajını arka planda (detached) çalıştırıyor

Kontrol etmek için:

```bash
docker ps
```

Listede `i2i-postgres` görüyorsan veritabanın çalışıyor demektir.

---

## ADIM 4 - Python sanal ortamı (virtual environment) oluştur

Bu, projenin kütüphanelerini bilgisayarının geneline karıştırmadan izole tutmak için yapılır.

Proje klasörünün içindeyken:

```bash
python -m venv venv
```

Sanal ortamı aktif et:

- Windows: `venv\Scripts\activate`
- Mac / Linux: `source venv/bin/activate`

Satırın başında `(venv)` yazısını görürsen doğru yoldasın.

---

## ADIM 5 - Gerekli kütüphaneleri kur

```bash
pip install -r requirements.txt
```

Bu, `requests`, `beautifulsoup4`, `pandas`, `psycopg2-binary` ve `SQLAlchemy` kütüphanelerini senin sanal ortamına kurar.

---

## ADIM 6 - Programı çalıştır

```bash
python etl.py
```

Terminalde şuna benzer satırlar akmaya başlayacak:

```
INFO | === ETL pipeline started ===
INFO | Extracting page 1: https://books.toscrape.com/catalogue/page-1.html
INFO | Extracting page 2: ...
INFO | Extraction finished: 60 raw rows collected.
INFO | Transformation finished: 60 clean rows.
INFO | Load finished: 60 rows upserted into 'books'.
INFO | === ETL pipeline summary ===
```

Bu çıktı, programın 3 adımı da (Extract, Transform, Load) başarıyla tamamladığını gösteriyor.

**Not:** Programı ikinci kez çalıştırırsan veritabanında yeni kopyalar oluşmaz, mevcut kayıtlar güncellenir (bu, ödevin istediği "idempotency" gereksinimi).

---

## ADIM 7 - Veritabanına girip veriyi kontrol et (opsiyonel ama tavsiye edilir)

```bash
docker exec -it i2i-postgres psql -U i2i_user -d booksdb
```

Bağlandıktan sonra:

```sql
SELECT COUNT(*) FROM books;
SELECT * FROM books LIMIT 5;
```

Çıkmak için: `\q`

Bu ekranın ekran görüntüsünü (screenshot) alıp ödev dokümanına eklemen gerekiyor (Bölüm 2.2 - Documentation gereksinimi).

---

## ADIM 8 - Kodu GitHub'a yükle

1. GitHub'da `i2i-Academy-WebScrapingETLPipelines-1` adında **public** bir repo oluştur (isimlendirme kuralı ödev dokümanında bu şekilde).
2. Bu repoya **sadece** `etl.py`, `requirements.txt` ve bir `README.md` (projeyi anlatan kısa açıklama) yükle.
3. **Bu ödev Word dosyasını GitHub'a yükleme** (doküman bunu açıkça yasaklıyor).
4. Küçük küçük, anlamlı commit mesajlarıyla yükle; hepsini tek seferde "bulk upload" yapma.

Örnek komutlar:

```bash
git init
git add etl.py requirements.txt
git commit -m "Add extract step: scrape books.toscrape.com"
git remote add origin <repo-linkin>
git push -u origin main
```

---

## ADIM 9 - Google Classroom'a teslim et

1. Repo linkini Google Classroom'daki ödev alanına yapıştır.
2. "Turn In" (Teslim Et) butonuna bas.
3. Paylaşılan Google Sheet'te bu ödevin checkbox'ını işaretle.

---

## Sık Karşılaşılan Sorunlar

| Sorun | Çözüm |
|---|---|
| `docker: command not found` | Docker Desktop kurulu değil veya açık değil |
| `connection refused` (Python programı çalışırken) | `docker ps` ile container'ın çalıştığını kontrol et |
| `port is already allocated` | 5432 portu başka bir programda kullanılıyor olabilir; `docker ps -a` ile eski container'ları durdur/sil |
| `ModuleNotFoundError` | Sanal ortamı aktif etmeyi unutmuş olabilirsin (`(venv)` yazısını kontrol et) |
