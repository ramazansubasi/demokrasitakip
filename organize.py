"""İndirilen karar PDF'lerini okunur adlarla yıl klasörlerine dizer ve Excel'de açılacak bir liste yazar.

kararlar/<yıl>/<tarih>_<karar no>_<konu>.pdf   (cache/pdfs içindeki dosyaya sabit bağlantı: ek disk yeri kaplamaz)
kararlar/kararlar-listesi.csv
Kullanım: python organize.py   (parse.py'den sonra)
"""
import csv, json, os, re, shutil

rows = json.load(open('data/rows.json', encoding='utf-8'))
TERMS = {'7. Dönem': '7. Dönem · Şadi Yazıcı (2019–2024)', '8. Dönem': '8. Dönem · Eren Ali Bingöl (2024–)'}
OUT = 'kararlar'
if os.path.isdir(OUT):
    for d in os.listdir(OUT):
        p = os.path.join(OUT, d)
        if os.path.isdir(p) and re.fullmatch(r'\d{4}|tarihsiz', d):
            shutil.rmtree(p)
os.makedirs(OUT, exist_ok=True)


def clean(s, n=90):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f“”‘’\']', '', s or '')
    s = re.sub(r'\s+', ' ', s).strip(' .')
    return (s[:n].rstrip(' .,-') if len(s) > n else s) or 'konu-okunamadi'


used, listing, linked, copied, missing = set(), [], 0, 0, 0
for r in sorted(rows, key=lambda r: (r['date'] or '', r['no'] or 0)):
    src = f"cache/pdfs/{r['id']}.pdf"
    ok = os.path.exists(src) and os.path.getsize(src) > 1000
    ext = '.pdf'
    if r.get('source') == 'wayback' and r['date'] and r['no'] is not None:
        src = f"data/recovered/wayback_{r['date']}_{r['no']:03d}.html"
        ok, ext = os.path.exists(src), '.html'
    year = (r['date'] or 'tarihsiz')[:4]
    name = f"{r['date'] or 'tarihsiz'}_{(r['no'] if r['no'] is not None else 0):03d}_{clean(r['subject'])}"
    base, k = name, 2
    while name.lower() in used:
        name, k = f'{base} ({k})', k + 1
    used.add(name.lower())
    rel = f'{year}/{name}{ext}'
    if ok:
        os.makedirs(os.path.join(OUT, year), exist_ok=True)
        dst = os.path.join(OUT, rel)
        try:
            os.link(src, dst)
            linked += 1
        except OSError:
            shutil.copy2(src, dst)
            copied += 1
    else:
        missing += 1
    listing.append({
        'Tarih': '.'.join(reversed(r['date'].split('-'))) if r['date'] else '', 'Karar No': r['no'] if r['no'] is not None else '',
        'Konu': r['subject'], 'Kategori': r['category'], 'Teklif Eden': r['directorate'], 'Komisyon': '; '.join(r['commissions']),
        'Oylama': r['vote'], 'Ret/Kabul': f"{r['votesNo']} ret / {r['votesYes']} kabul" if r['votesNo'] is not None else '',
        'Muhalefet': ', '.join(r['opposition']), 'Mahalleler': ', '.join(r['mahalle']), 'Dönem': TERMS.get(r['term'], r['term']),
        'Dosya': rel.replace('/', '\\') if ok else 'SİTEDE YOK (404)', 'Kaynak URL': r['url'], 'Not': r.get('siteNote', '')})

with open(os.path.join(OUT, 'kararlar-listesi.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(listing[0]), delimiter=';')
    w.writeheader()
    w.writerows(listing)
print(f'{linked} bağlantı, {copied} kopya, {missing} eksik; {len(listing)} satırlık liste yazıldı')
