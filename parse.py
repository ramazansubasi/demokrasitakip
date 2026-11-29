import json, re, collections, unicodedata, sys, datetime, os
WEEKDAYS = ['pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi', 'pazar']
recs = json.load(open('data/records.json', encoding='utf-8'))
T = json.load(open('data/texts.json', encoding='utf-8'))
# sitede olmayıp başka kaynaktan tam metni kurtarılan kararlar (recovered.py)
if os.path.exists('data/recovered/records.json'):
    recs += json.load(open('data/recovered/records.json', encoding='utf-8'))
    T.update(json.load(open('data/recovered/texts.json', encoding='utf-8')))


def norm(s):
    return unicodedata.normalize('NFC', s)


def low(s):
    return norm(s).replace('I', 'ı').replace('İ', 'i').lower().replace('i̇', 'i')


def ws(s):
    return re.sub(r'\s+', ' ', s).strip()


DIRS = ['Emlak ve İstimlak', 'İnsan Kaynakları ve Eğitim', 'Mali Hizmetler', 'Fen İşleri', 'Yazı İşleri', 'Strateji Geliştirme',
        'İşletme ve İştirakler', 'Sosyal Destek Hizmetleri', 'Ulaşım Hizmetleri', 'Plan ve Proje', 'İmar ve Şehircilik', 'Aile Hizmetleri',
        'Spor Hizmetleri', 'Basın Yayın ve Halkla İlişkiler', 'Basın ve Yayın', 'Halkla İlişkiler', 'Hukuk İşleri', 'Park ve Bahçeler',
        'Bilgi İşlem', 'Kültür ve Sosyal İşler', 'Sosyal Yardım İşleri', 'Temizlik İşleri', 'Yapı Kontrol', 'Sıfır Atık',
        'İklim Değişikliği ve Sıfır Atık', 'Çevre Koruma ve Kontrol', 'Destek Hizmetleri', 'Veteriner İşleri', 'Sağlık İşleri', 'Zabıta',
        'Gelirler', 'Teftiş Kurulu', 'Dış İlişkiler', 'Kentsel Dönüşüm', 'Afet İşleri', 'Risk Yönetimi', 'Özel Kalem', 'Rehberlik ve Teftiş',
        'Muhtarlık İşleri', 'Kadın ve Aile Hizmetleri', 'Gençlik ve Spor Hizmetleri', 'Kültür İşleri', 'Sosyal Hizmetler',
        'Etüd ve Proje', 'Engelsiz Yaşam', 'Bilgi İşlem', 'Ruhsat ve Denetim', 'Kültür, Sanat ve Sosyal İşler', 'Kültür Sanat ve Sosyal İşler']
DIRS = sorted(set(DIRS), key=len, reverse=True)
DIRMAP = {'Basın ve Yayın': 'Basın Yayın ve Halkla İlişkiler', 'Halkla İlişkiler': 'Basın Yayın ve Halkla İlişkiler',
          'Sıfır Atık': 'İklim Değişikliği ve Sıfır Atık', 'Rehberlik ve Teftiş': 'Teftiş Kurulu', 'Kültür, Sanat ve Sosyal İşler': 'Kültür ve Sosyal İşler', 'Kültür Sanat ve Sosyal İşler': 'Kültür ve Sosyal İşler'}


def dir_pat(d):
    w = [re.escape(low(x)) for x in d.split()]
    return re.compile(r'(?<![\wçğıöşü])' + r'[\s,]+'.join(w) + r'\s*[\'’]?\s*m[üu]d[üu]rl[üu]')


DPATS = [(d, dir_pat(d)) for d in DIRS]

COMMS = [('Hukuk, Tarifeler ve İsimlendirme', r'hukuk,?\s*tarifeler'), ('Bütçe ve Kesin Hesap Tetkik', r'bütçe\s+ve\s+kesin'),
         ('İmar', r'(?<![\wçğıöşü])imar\s+komisyon'), ('Kadın ve Aile', r'kadın\s+ve\s+aile\s+komisyon'),
         ('Afet, Acil Durum Hazırlık ve Müdahale', r'afet,?\s*acil'), ('Çevre, Sağlık ve Ulaşım', r'çevre,?\s*sağlık'),
         ('Denetim', r'denetim\s+komisyon'), ('Eğitim, Kültür, Gençlik ve Spor', r'eğitim,?\s*kültür'),
         ('Mimari Estetik', r'mimari\s+estetik')]

MAH = ['Akfırat', 'Anadolu', 'Aydınlı', 'Aydıntepe', 'Cami', 'Evliya Çelebi', 'Fatih', 'İçmeler', 'İstasyon', 'Mescit',
       'Mimar Sinan', 'Orhanlı', 'Orta', 'Postane', 'Şifa', 'Tepeören', 'Yayla']
_B = r'(?<![\wçğıöşü])'  # word start
_E = r'(?![\wçğıöşü])'   # word end
MNAME = {low(m): m for m in MAH}
_NAME = '(?:' + '|'.join(r'\s*-?\s*'.join(re.escape(low(x)) for x in m.split()) for m in sorted(MAH, key=len, reverse=True)) + ')'
_MAHW = r'(?:mahalle\w*|mah\.?|mh\.?)' + _E
# A) "<ad> mahallesi", "<ad> mh.", "<ad> (içmeler) mah.", "aydınlı - mimar sinan - mahallesi"
# Tapu kayıtlarında eski ad + bugünkü mahalle birlikte yazılır: "aydınlı (içmeler) mah." -> ikisi de sayılır
_RA = re.compile(_B + '(' + _NAME + r')\s*[)\-–]?\s*(\([^)]{0,40}\)\s*|[-–]\s*[^-–]{1,30}?[-–]\s*)?' + _MAHW)
# B) enumerations: "akfırat, tepeören, anadolu, orta mahalle, fatih ve orhanlı mahalleleri"
_RB = re.compile(_B + '((?:' + _NAME + r'(?:\s+' + _MAHW + r')?\s*(?:,|\s+ve|\s+ile)\s*)+' + _NAME + r')\s+' + _MAHW)
# C) facilities named after the neighbourhood (a location, unlike a sports club's name)
_RC = re.compile(_B + '(' + _NAME + r'(?:\s*[-–,]\s*' + _NAME + r'|\s+ve\s+' + _NAME + r')*)\s+(?:halı\s+saha|çay\s+evi|çay\s+bahçe|düğün\s+salon|polis\s+merkez|sosyal\s+tesis|kültür\s+merkez|'
                 r'aile\s+sağlığı|bağlantı\s+yolu|spor\s+salonu|spor\s+tesis|kütüphane|meydan|pazar\s+yeri|sahil|yaşam\s+merkez|kreş|cemevi|cem\s+evi)')
# D) title-deed tables: "<ad> <ada> <parsel> <m²>"
_RD = re.compile(_B + '(' + _NAME + r')\s+\d{1,5}\s+\d{1,4}\s+[\d.,]+\s')


def find_mahalle(L):
    found = set()
    spans = []
    for m in _RA.finditer(L):
        spans += [m.group(1), m.group(2) or '']
    for rx in (_RB, _RC, _RD):
        spans += [m.group(1) for m in rx.finditer(L)]
    for s in spans:
        for n in re.finditer(_B + _NAME + _E, s):
            found.add(re.sub(r'\s*-?\s*', '', n.group(0)))
    keys = {re.sub(r'\s+', '', k): v for k, v in MNAME.items()}
    return sorted({keys[f] for f in found if f in keys})

CATS = [
    ('Meclis ve Komisyon Seçimleri', r'komisyon\w*\s+üye|encümen\s+üye|divan\s+kâtip|divan\s+katip|başkan\s+vekil\w*\s+seçim|komisyon\s+kurul|komisyon\s+adı|çalışma\s+takvim|meclis\s+tatil'),
    ('İmar ve Plan', r'imar\s+plan|plan\s+(tadilat|değişikli)|nazım|uygulama\s+imar|parselasyon|ruhsat|kentsel\s+tasarım|otopark\s+yönetmel|plan\s+notu|imar\s+kirliliği'),
    ('İsimlendirme', r'isimlendir|ad\s+veril|adının\s+verilmesi|cadde\s+sokak|yol\s+isim|park\s+isim|numarataj|isim\s+veril'),
    ('Bütçe, Borçlanma ve Mali', r'bütçe|borçlan|kredi|kesin\s+hesap|aktarma|faaliyet\s+rapor|performans\s+program|yatırım\s+ve\s+çalışma|stratejik\s+plan|haczedilemez|mali\s+tablo|denetim\s+komisyonu\s+rapor|denetim\s+rapor|gelir\s+tablo'),
    ('Ücret Tarifeleri', r'tarife|ücret|harç|otopark\s+ücret|fiyat|kullanım\s+bedeli|zilyet'),
    ('Personel ve Kadro', r'kadro|iptal[\s\-–]*ihdas|ihdas|personel|sözleşmeli|memur|işçi|sosyal\s+denge|toplu\s+sözleşme|yan\s+ödeme|ikramiye|maaş'),
    ('Taşınmaz, Tahsis ve Kamulaştırma', r'tahsis|kamulaştır|takas|taşınmaz|parsel|istimlak|devr\w*|devir|satış|kiraya|kira\s|tapu|hisse|irtifak|bağış|trafo|arsa'),
    ('Yönetmelik ve Yönerge', r'yönetmeli|yönerge|çalışma\s+esas|tüzük'),
    ('Protokol ve İşbirliği', r'protokol|işbirliği|iş\s+birliği|ortak\s+hizmet|kardeş\s+(şehir|belediye)|üyelik|birliğ\w*\s+üye|katılım|kooperatif|birliği'),
    ('Meclis ve Komisyon Seçimleri', r'seçim|komisyon\w*\s+üye|başkan\s+vekil|divan|encümen\s+üye|tatil|toplantı\s+gün|meclis\s+tatil|komisyon\w*\s+oluştur|ihtisas'),
    ('Ulaşım ve Trafik', r'ulaşım|trafik|durak|taksi|dolmuş|minibüs|otobüs|ukome|güzergah|toplu\s+taşıma'),
    ('Sosyal Hizmetler, Eğitim ve Kültür', r'sosyal|eğitim|okul|burs|kreş|yaşlı|engelli|kadın|aile|gençlik|spor|kültür|sağlık|cenaze|gıda|festival'),
    ('Afet, Çevre ve Dönüşüm', r'afet|deprem|kentsel\s+dönüşüm|riskli|çevre|atık|iklim|yeşil\s+alan|ağaç'),
]
CATS = [(n, re.compile(p)) for n, p in CATS]


def first_date(s):
    m = re.search(r'(\d{1,2})\s*[./]\s*(\d{1,2})\s*[./]\s*(\d{4})', s)
    if not m:
        return None
    y, mo, d = int(m.group(3)), int(m.group(2)), int(m.group(1))
    if not (2015 <= y <= 2030 and 1 <= mo <= 12 and 1 <= d <= 31):
        return None
    return f'{y}-{mo:02d}-{d:02d}'


TRMONTHS = {'ocak': 1, 'şubat': 2, 'mart': 3, 'nisan': 4, 'mayıs': 5, 'haziran': 6, 'temmuz': 7, 'ağustos': 8, 'eylül': 9, 'ekim': 10, 'kasım': 11, 'aralık': 12}
G = {'ak parti': 'AK Parti', 'akparti': 'AK Parti', 'adalet ve kalkınma': 'AK Parti', 'chp': 'CHP', 'cumhuriyet halk': 'CHP', 'mhp': 'MHP',
     'milliyetçi hareket': 'MHP', 'iyi parti': 'İYİ Parti', 'yeniden refah': 'Yeniden Refah', 'dem': 'DEM Parti'}

rows = []
for r in recs:
    docs = r.get('documents') or []
    for i, d in enumerate(docs):
        url = d['url'] if isinstance(d, dict) else d
        fn = d.get('filename', '') if isinstance(d, dict) else url.rsplit('/', 1)[-1]
        if url.startswith('/'):
            url = 'https://www.tuzla.bel.tr' + url
        key = f"{r['id']}_{i}.pdf"
        raw = T.get(key, {}).get('text', '')
        txt = ws(norm(raw))
        L = low(txt)
        row = {'id': key[:-4], 'title': r['title'], 'url': url, 'pages': T.get(key, {}).get('pages', 0), 'hasText': len(txt) > 200}
        # date: prefer "dd.mm.yyyy <gün> günü" in the decision body when the weekday matches the calendar
        # (some PDF headers carry a wrong year, e.g. 04.04.2021 for a 04.04.2022 Pazartesi session)
        dt = None
        for mm in re.finditer(r'(\d{1,2}\s*[./]\s*\d{1,2}\s*[./]\s*\d{4})\s*(pazartesi|salı|çarşamba|perşembe|cuma|cumartesi|pazar)\s+günü', L):
            cand = first_date(mm.group(1))
            if cand:
                try:
                    wd = datetime.date.fromisoformat(cand).weekday()
                except ValueError:
                    continue
                if WEEKDAYS[wd] == mm.group(2):
                    dt = cand
        m = None if dt else re.search(r'karar\s*tarih[iı]\s*[.:\s]*(\d{1,2}\s*[./]\s*\d{1,2}\s*[./]\s*\d{4})', L)
        if m:
            dt = first_date(m.group(1))
        if not dt:
            dt = first_date(r['title'])
        if not dt and r.get('meetingDate'):
            dt = first_date(r['meetingDate'])
        if not dt:
            m = re.search(r'(\d{1,2})\s+(' + '|'.join(TRMONTHS) + r')\s+(\d{4})', low(r['title']))
            if m:
                dt = f'{m.group(3)}-{TRMONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}'
        if not dt:
            m = re.search(r'(\d{2})-(\d{2})-(\d{4})', url)
            if m:
                dt = f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
        if not dt:
            dt = first_date(txt[:800])
        row['date'] = dt
        # number
        no = None
        m = re.search(r'karar\s*no\s*[.:\s]*(\d{1,4})', L)
        if m:
            no = int(m.group(1))
        if no is None:
            m = re.search(r'-\s*(\d{1,3})\s*$', r['title'])
            no = int(m.group(1)) if m else None
        row['no'] = no
        # subject
        subj = None
        m = re.search(r'kon[uü]su\s*[:\-]?\s*(?:["“”]|[\'‘’]{2})\s*(.{3,400}?)\s*(?:["“”]|[\'‘’]{2})', txt, re.I)
        if m:
            subj = m.group(1)
        if not subj:  # 2021 biçimi: konu tırnaksız yazılmış
            m = re.search(r'kon[uü]su\s*:?\s*["“]?\s*(.{3,700}?)\s*(?:belediye\s+meclis|belediye\s+bel)', txt, re.I)
            if m:
                subj = m.group(1)
                if len(subj) > 250:
                    subj = subj[:250].rsplit(' ', 1)[0] + '…'
        if not subj:
            m = re.search(r'\d{7}[ _](.+?)(?:_\d{10,}.*)?\.pdf', fn)
            if m:
                subj = m.group(1).replace('_', ' ')
                # dosya adlarında Türkçe harfler düşmüş
                for a, b in [('Yl ', 'Yılı '), ('Butce', 'Bütçe'), ('Tasars', 'Tasarısı'), ('Iptal', 'İptal'), ('Ihdas', 'İhdas')]:
                    subj = re.sub(r'(?<!\w)' + re.escape(a.strip()) + r'(?!\w)', b.strip(), subj)
        if not subj:
            m = re.search(r'teklifin\s+özü\s*:\s*(.{3,200}?)\.', txt, re.I)
            if m:
                subj = m.group(1)
        row['subject'] = ws(subj.strip(' "“”\'‘’.:')) if subj else ''
        # directorate: earliest mention
        hits = []
        for dname, p in DPATS:
            mm = p.search(L)
            if mm:
                hits.append((mm.start(), -len(dname), dname))
        hits.sort()
        dname = hits[0][2] if hits else None
        if not dname:
            dname = 'Meclis Üyesi / Grup Önergesi' if re.search(r'grup\s+başkan|önerge|meclis\s+üye\w*\s+teklif|başkanlık\s+divan', L) else 'Belirtilmemiş'
        row['directorate'] = DIRMAP.get(dname, dname)
        mv = re.search(r'(\d+)\s+re[dt]d?\s+oy\w*\s+karşılık\s+(\d+)', L)
        row['votesNo'], row['votesYes'] = (int(mv.group(1)), int(mv.group(2))) if mv else (None, None)
        row['secretBallot'] = 'gizli oylama' in L
        row['commissions'] = [n for n, p in COMMS if re.search(p, L)]
        # vote
        if re.search(r'oy\s?b[iı]rl[iı]ğ', L):
            vote = 'Oybirliği'
        elif re.search(r'oy\s?çokluğ', L):
            vote = 'Oyçokluğu'
        else:
            vote = 'Belirtilmemiş' if txt else 'PDF yok'
        row['vote'] = vote
        pdf_path = f"cache/pdfs/{key}"
        row['source'] = r.get('source', 'site')
        row['pdfStatus'] = 'ok' if txt else ('bozuk' if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 1000 else 'yok')
        if row['pdfStatus'] == 'bozuk':
            row['vote'] = 'PDF yok'
        og = set()
        for mm in re.finditer(r'muhalefet', L):
            ctx = L[max(0, mm.start() - 120):mm.start()]
            for k, v in G.items():
                if re.search(r'(?<![\wçğıöşü])' + k, ctx):
                    og.add(v)
        if 'muhalefet' in L and not og:
            og.add('Belirtilmemiş')
        row['opposition'] = sorted(og)
        row['commissionRejected'] = bool(re.search(r'raporu\w*\s+kabul\s+edilmey', L)) or bool(re.search(r'teklifin\s+reddi', L))
        row['returned'] = bool(re.search(r'(müdürlüğüne|müdürlüğe|müdürlüğüne\s+yeniden)\s+iade', L))
        row['withdrawn'] = bool(re.search(r'geri\s+çekil', L))
        row['term'] = '8. Dönem' if (dt and dt >= '2024-04-08') else '7. Dönem'
        row['mahalle'] = find_mahalle(L)
        amts = []
        for a in re.findall(r'(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?)\s*[-–]?\s*(?:\([^)]{0,80}\)\s*)?(?:tl|₺|türk\s+lira)', L):
            try:
                amts.append(float(a.replace('.', '').replace(',', '.')))
            except ValueError:
                pass
        row['maxAmount'] = max(amts) if amts else None
        # category: subject first, then body
        s_l = low(row['subject'])
        cat = None
        for n, p in CATS:
            if p.search(s_l):
                cat = n
                break
        if not cat:
            body = L[:3000]
            sc = collections.Counter({n: len(p.findall(body)) for n, p in CATS})
            if sc.most_common(1)[0][1] > 0:
                cat = sc.most_common(1)[0][0]
        row['category'] = cat or 'Diğer'
        # excerpts
        m = re.search(r'(?:TEKLİF(?:İ)?\s*(?:VE\s+KARAR)?\s*:|KOMİSYON\s+İNCELEMESİ\s*:|Teklifin\s+Özü\s*:)\s*(.{40,1200})', txt)
        ex = m.group(1) if m else txt[300:1300]
        ex = re.split(r'KOMİSYON GÖRÜŞÜ|K\s?O\s?M\s?İ\s?S\s?Y\s?O\s?N\s+G|K\s?A\s?R\s?A\s?R\s*:', ex)[0]
        row['excerpt'] = ex[:900].strip()
        ms = list(re.finditer(r'K\s?A\s?R\s?A\s?R\s*:\s*', txt))
        row['decisionText'] = txt[ms[-1].end():ms[-1].end() + 1200] if ms else ''
        row['text'] = txt
        rows.append(row)

# ---- Mükerrer kayıtları birleştir: aynı yıl + karar no + konu ----
def skey(s):
    return re.sub(r'[^a-z0-9]', '', low(s).translate(str.maketrans('çğıöşüâî', 'cgiosuai')))


groups = collections.OrderedDict()
for r in rows:
    k = (r['date'][:4], r['no'], skey(r['subject'])) if (r['date'] and r['no'] is not None) else ('id', r['id'])
    groups.setdefault(k, []).append(r)
merged = []
for k, g in groups.items():
    g.sort(key=lambda r: (r['pdfStatus'] != 'ok', -r['pages']))
    best = dict(g[0])
    best['siteRecords'] = [x['title'] for x in g]
    notes = []
    if len(g) > 1:
        notes.append(f"Sitede {len(g)} ayrı kayıt olarak yüklenmiş: " + ' · '.join(x['title'] for x in g))
    for x in g:
        m = re.search(r'-\s*(\d{1,3})\s*$', x['title'])
        if m and best['no'] is not None and int(m.group(1)) != best['no']:
            notes.append(f"'{x['title']}' kaydına {best['no']} numaralı kararın PDF'i yüklenmiş; {int(m.group(1))} numaralı karar sitede yok.")
    if best.get('source') == 'wayback':
        notes.append("Bu karar belediyenin bugünkü sitesinde yok. Metin, eski belediye sitesinin Wayback Machine (web.archive.org) arşivindeki kopyasından alındı.")
    if best['pdfStatus'] == 'yok':
        notes.append('PDF bağlantısı sitede açılmıyor (404).')
    elif best['pdfStatus'] == 'bozuk':
        notes.append('PDF sitede eksik/bozuk yüklenmiş; dosya açılamıyor.')
    best['siteNote'] = ' '.join(notes)
    merged.append(best)
print('mükerrer birleştirildi:', len(rows) - len(merged))
rows = merged

# ---- Sitede yayımlanmamış karar numaraları (her yıl numaralar 1'den başlar) ----
K = json.load(open('data/recovered/known.json', encoding='utf-8')) if os.path.exists('data/recovered/known.json') else {'known': {}, 'totals': {}, 'agenda': []}
REFS = json.load(open('data/recovered/references.json', encoding='utf-8')) if os.path.exists('data/recovered/references.json') else []
gaps = {}
first_year = min(r['date'][:4] for r in rows if r['date'])
for y in sorted({r['date'][:4] for r in rows if r['date']}):
    yr = [r for r in rows if r['date'] and r['date'][:4] == y and r['no'] is not None]
    nos = sorted({r['no'] for r in yr})
    if not nos:
        continue
    total = K['totals'].get(y)  # açık veri portalındaki yıl toplamı (varsa)
    mx = max(nos[-1], total or 0)
    missing = [n for n in range(1, mx + 1) if n not in nos]
    pub = sorted(yr, key=lambda r: r['no'])
    ranges = []
    for n in missing:
        if ranges and ranges[-1][1] == n - 1:
            ranges[-1][1] = n
        else:
            ranges.append([n, n])
    # her boşluğu, iki yanındaki yayımlanmış kararların tarihleriyle konumlandır; o aralıktaki gündem ilanlarını ekle
    rinfo = []
    for a_, b_ in ranges:
        prev = max((r for r in pub if r['no'] < a_), key=lambda r: r['no'], default=None)
        nxt = min((r for r in pub if r['no'] > b_), key=lambda r: r['no'], default=None)
        lo = prev['date'] if prev else f'{y}-01-01'
        hi = nxt['date'] if nxt else f'{y}-12-31'
        ag = [g for g in K['agenda'] if g['date'] and lo[:7] <= g['date'][:7] <= hi[:7] and (not prev or g['date'] > prev['date']) and g['date'][:4] == y]
        rinfo.append({'from': a_, 'to': b_, 'after': prev['date'] if prev else None, 'before': nxt['date'] if nxt else None,
                      'agenda': [{'date': g['date'], 'text': g['text'][:3000]} for g in ag]})
    known = []
    for kk, e in K['known'].items():
        if e['year'] == y and e['no'] in missing:
            known.append(e)
    seen = {(e['no']) for e in known}
    for ry, rn, rdate, ctx, by in REFS:
        if ry == y and rn in missing:
            e = next((k for k in known if k['no'] == rn), None)
            if not e:
                e = {'year': y, 'no': rn, 'date': rdate, 'subject': '', 'sources': []}
                known.append(e)
            if not any(x['type'] == 'atif' for x in e['sources']) and len(e['sources']) < 4:
                e['sources'].append({'type': 'atif', 'detail': by, 'context': re.sub(r'\s+', ' ', ctx)[:400]})
    known.sort(key=lambda e: e['no'])
    gaps[y] = {'max': mx, 'published': len(nos), 'missing': missing, 'first': min(r['date'] for r in yr), 'last': max(r['date'] for r in yr),
               'officialTotal': total, 'recovered': sorted(r['no'] for r in yr if r.get('source') == 'wayback'),
               'ranges': rinfo, 'known': known,
               'note': 'Sitedeki kayıtlar bu yılın ortasında başlıyor.' if y == first_year else ''}
json.dump(gaps, open('data/gaps.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('yayımlanmamış:', {y: len(v['missing']) for y, v in gaps.items()}, '| bilinen:', {y: len(v['known']) for y, v in gaps.items()})

json.dump(rows, open('data/rows.json', 'w', encoding='utf-8'), ensure_ascii=False)
C = collections.Counter
print(len(rows))
print('nodate', [r['title'] for r in rows if not r['date']], 'noSubj', sum(1 for r in rows if not r['subject']),
      'nodir', sum(1 for r in rows if not r['directorate']), 'nono', sum(1 for r in rows if r['no'] is None))
print(C(r['category'] for r in rows).most_common())
print(C(r['vote'] for r in rows), C(tuple(r['opposition']) for r in rows))
print(C(r['directorate'] for r in rows).most_common(45))
print(C(c for r in rows for c in r['commissions']).most_common())
print(C(m for r in rows for m in r['mahalle']).most_common())
print(sorted(C((r['date'] or '????')[:4] for r in rows).items()))
print('commRej', sum(r['commissionRejected'] for r in rows), 'ret', sum(r['returned'] for r in rows), 'wd', sum(r['withdrawn'] for r in rows))
