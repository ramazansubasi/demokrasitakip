"""Tuzla Belediyesi meclis kararlarını API'den listeler, PDF'leri indirir ve metinlerini çıkarır.

Çıktılar: data/records.json, data/texts.json, cache/pdfs/*.pdf
Kullanım: python fetch.py   (ardından: python parse.py && python build.py)
"""
import json, os, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import fitz  # PyMuPDF

API = 'https://www.tuzla.bel.tr/api/public/kurumsal/meclis-encumen/meclis-kararlari?limit=100&page={}'
UA = {'User-Agent': 'Mozilla/5.0'}
os.makedirs('data', exist_ok=True)
os.makedirs('cache/pdfs', exist_ok=True)


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


recs, page = [], 1
while True:
    d = json.loads(get(API.format(page)))
    recs += d['data']
    print('sayfa', page, len(recs), '/', d['pagination']['total'])
    if not d['pagination'].get('hasMore'):
        break
    page += 1
json.dump(recs, open('data/records.json', 'w', encoding='utf-8'), ensure_ascii=False)

jobs = []
for r in recs:
    for i, doc in enumerate(r.get('documents') or []):
        u = doc['url'] if isinstance(doc, dict) else doc
        if u.startswith('/'):
            u = 'https://www.tuzla.bel.tr' + u
        jobs.append((f"cache/pdfs/{r['id']}_{i}.pdf", u))


def dl(job):
    path, url = job
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return 0
    p = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(p.path)))
    for _ in range(3):
        try:
            open(path, 'wb').write(get(url))
            return 0
        except Exception as e:
            err = e
            time.sleep(2)
    print('HATA', url, err)
    return 1


with ThreadPoolExecutor(4) as ex:
    fails = sum(ex.map(dl, jobs))
print(len(jobs), 'PDF,', fails, 'indirilemedi')

texts = {}
for f in sorted(os.listdir('cache/pdfs')):
    try:
        doc = fitz.open('cache/pdfs/' + f)
        texts[f] = {'pages': doc.page_count, 'text': '\n'.join(p.get_text() for p in doc)}
    except Exception as e:
        texts[f] = {'pages': 0, 'text': '', 'err': str(e)}
json.dump(texts, open('data/texts.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(texts), 'PDF metni çıkarıldı')
