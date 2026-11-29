"""Belediye sitesinde bulunmayan kararlar için ek kaynaklar.

Üretir:
  data/recovered/records.json  - tam metni kurtarılan kararlar (parse.py bunları sitedeki kayıtlar gibi işler)
  data/recovered/texts.json    - bu kararların metinleri
  data/recovered/known.json    - metni yok ama varlığı/konusu bilinen kararlar ve yıllık toplamlar

Kaynaklar:
  * Wayback Machine'deki eski site sayfaları (data/recovered/wayback_*.html)
  * Diğer kararlardaki atıflar ("04.02.2021 tarihli 014 sayılı Meclis Kararı")
  * Arama motoru dizinindeki eski sayfa başlıkları (elle girildi, aşağıda)
  * Belediye açık veri portalı: yıl ve aylara göre alınan karar sayıları
  * Meclis gündemi ilanları (data/recovered/meclis-gundemi.json)
Kullanım: python recovered.py   (parse.py'den önce)
"""
import csv, glob, html, json, os, re, unicodedata

D = 'data/recovered'

# ---------- 1) Wayback'ten kurtarılan tam metinler ----------
records, texts = [], {}
for f in sorted(glob.glob(os.path.join(D, 'wayback_*.html'))):
    m = re.search(r'wayback_(\d{4})-(\d{2})-(\d{2})_(\d{3})\.html', f)
    y, mo, d, no = m.groups()
    s = open(f, encoding='utf-8', errors='replace').read()
    page = re.search(r'twitter:url" value="([^"]+)"', s)
    orig = page.group(1) if page else ''
    i = s.find('KARAR NO')
    seg = s[max(0, i - 600):]
    seg = re.split(r'audiojs\.events|Tuzla Eğitim Kenti', seg)[0]
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', seg)))
    t = t[t.find('T.C.'):] if 'T.C.' in t else t[t.find('KARAR TARİHİ'):]
    rid = f'wayback-{y}-{no}'
    ts = {'2021-04-09': '20210804234730', '2021-05-17': '20210804223051'}.get(f'{y}-{mo}-{d}', '2021')
    records.append({
        'id': rid, 'title': f'Meclis Kararı {d}.{mo}.{y} - {int(no)} (eski site, Wayback arşivi)',
        'documents': [{'url': f'https://web.archive.org/web/{ts}/{orig}', 'filename': os.path.basename(f)}],
        'source': 'wayback', 'originalUrl': orig})
    texts[f'{rid}_0.pdf'] = {'pages': 1, 'text': t}
json.dump(records, open(os.path.join(D, 'records.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(texts, open(os.path.join(D, 'texts.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('kurtarılan tam metin:', len(records))

# ---------- 2) Metni olmayan ama bilinen kararlar ----------
def low(s):
    return unicodedata.normalize('NFC', s).replace('I', 'ı').replace('İ', 'i').lower().replace('i̇', 'i')


known = {}  # "YYYY-NNN" -> {...}


def add(y, no, date, subject, source, detail=''):
    k = f'{y}-{int(no):03d}'
    e = known.setdefault(k, {'year': y, 'no': int(no), 'date': date, 'subject': subject, 'sources': []})
    if subject and not e['subject']:
        e['subject'] = subject
    if date and not e['date']:
        e['date'] = date
    e['sources'].append({'type': source, 'detail': detail})


# 2a) diğer kararlardaki atıflar (parse.py çıktısı gerekmez; site metinleri doğrudan taranır)
site_texts = json.load(open('data/texts.json', encoding='utf-8'))
site_recs = {r['id']: r for r in json.load(open('data/records.json', encoding='utf-8'))}
pat = re.compile(r'(\d{1,2})[./](\d{1,2})[./](\d{4})\s*(?:tarih\w*)?\s*(?:ve|,)?\s*(\d{1,3})\s*(?:sayılı|nolu|no\.?lu|numaralı)\s*(?:belediye\s+)?(?:meclis\s+)?karar')
refs = []
for key, v in site_texts.items():
    t = re.sub(r'\s+', ' ', v['text'])
    L = low(t)
    rid = key.rsplit('_', 1)[0]
    for m in pat.finditer(L):
        d, mo, y, n = m.groups()
        ctx = t[m.end():m.end() + 400]
        refs.append((y, int(n), f'{y}-{int(mo):02d}-{int(d):02d}', ctx, site_recs.get(rid, {}).get('title', rid)))
json.dump([list(r) for r in refs], open(os.path.join(D, 'references.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# 2a') atıflardan okunan konular (atıf yapan kararın metninden elle özetlendi)
REF_SUBJECTS = [
    ('2021', 12, '2021-02-04', "Aydınlı 181 parseldeki 9.125 m² belediye hissesinin borca karşılık İstanbul Deri OSB'ye devri", '2021/47 sayılı karar (20.05.2021)'),
    ('2021', 14, '2021-02-04', '58 isimsiz imar yoluna isim verilmesi (47 şehit ismi Valilik onayından geçmedi)', '2026/68 ve 2026/76 sayılı kararlar'),
    ('2024', 93, '2024-09-05', "Tepeören (Anadolu Yakası OSB) 14 parseldeki belediye taşınmazlarına (21.167 m²) ilişkin karar", '2024/139 sayılı karar (07.11.2024)'),
    ('2025', 50, '2025-03-06', 'Tuzla Kulüpleri Derneği ve spor kulüpleriyle ortak hizmet projesi', '2025/95 sayılı karar (09.05.2025)'),
    ('2025', 154, '2025-09-12', 'İmar hakkı transferine ilişkin usul ve esaslar', '2025/174 sayılı karar (06.11.2025)'),
]
for y, n, d, s_, by in REF_SUBJECTS:
    add(y, n, d, s_, 'atif', by)

# 2b) arama motoru dizininde başlığı görülen eski site sayfaları (sayfalar artık açılmıyor)
SEARCH_INDEX = [
    ('2021', 22, '2021-04-05', 'Meclis Divan Kâtibi seçimi (gizli oylama)', 'https://www.tuzla.bel.tr/icerik/42/7324/meclis-karari-05042021--22.aspx'),
    ('2021', 25, '2021-04-05', 'Komisyon üye seçimi', 'https://www.tuzla.bel.tr/icerik/42/7327/meclis-karari-05042021--25.aspx'),
    ('2021', 28, '2021-04-05', 'Komisyon üye seçimi', 'https://www.tuzla.bel.tr/icerik/1/7330/meclis-karari-05042021--28.aspx'),
]
for y, n, d, s, u in SEARCH_INDEX:
    add(y, n, d, s, 'arama-motoru', u)

# ---------- 3) Açık veri: yıllık karar toplamları ----------
totals, monthly = {}, []
with open(os.path.join(D, 'acikveri-meclis-karar-sayilari.csv'), encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        y, m, n = row['YIL'], int(row['AY']), int(row['KARAR SAYISI'])
        monthly.append({'year': y, 'month': m, 'sessions': int(row['BIRLESIM']), 'decisions': n})
for y in sorted({r['year'] for r in monthly}):
    months = [r for r in monthly if r['year'] == y]
    if len(months) == 12:
        totals[y] = sum(r['decisions'] for r in months)

# ---------- 4) Gündem ilanları: karar numarası olmadan konu listesi ----------
agenda = []
for x in json.load(open(os.path.join(D, 'meclis-gundemi.json'), encoding='utf-8')):
    c = x.get('content') or ''
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c)))
    i = t.find('GÜNDEM')
    if i < 0:
        continue
    body = re.split(r'Tuzla Eğitim Kenti', t[i:])[0].strip()
    agenda.append({'date': x.get('publishDate'), 'title': x.get('title'), 'text': body})

json.dump({'known': known, 'refsRaw': len(refs), 'totals': totals, 'monthly': monthly, 'agenda': agenda},
          open(os.path.join(D, 'known.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('arama dizini:', len(SEARCH_INDEX), '| atıf:', len(refs), '| açık veri yıl toplamı:', totals, '| gündem metni olan ilan:', len(agenda))
