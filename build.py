import json, datetime, sys, os

rows = json.load(open('data/rows.json', encoding='utf-8'))
keep = ['id', 'title', 'url', 'pages', 'date', 'no', 'subject', 'directorate', 'commissions', 'vote', 'opposition', 'votesYes', 'votesNo',
        'secretBallot', 'commissionRejected', 'returned', 'term', 'mahalle', 'maxAmount', 'category', 'excerpt', 'decisionText', 'text',
        'siteNote', 'pdfStatus', 'source']
data = [{k: r.get(k) for k in keep} for r in rows]
dates = sorted(r['date'] for r in data if r['date'])
TR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
fmt = lambda d: f"{TR[int(d[5:7]) - 1]} {d[:4]}"
meta = {'firstYm': dates[0][:7], 'lastYm': dates[-1][:7], 'range': f"{fmt(dates[0])} – {fmt(dates[-1])}",
        'fetched': datetime.date.fromtimestamp(os.path.getmtime('data/records.json')).strftime('%d.%m.%Y'),
        'gaps': json.load(open('data/gaps.json', encoding='utf-8'))}
records = json.load(open('data/records.json', encoding='utf-8'))
site_rows = sum(len(r['siteRecords']) for r in rows)
meta.update(records=len(records), pdfs=sum(len(r.get('documents') or []) for r in records),
            pdfOk=sum(1 for v in json.load(open('data/texts.json', encoding='utf-8')).values() if len(v['text'].strip()) > 200),
            dupes=site_rows - len(rows), pdfMissing=sum(1 for r in rows if r['pdfStatus'] != 'ok'))
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
tpl = open('template.html', encoding='utf-8').read()
out = tpl.replace('/*__DATA__*/', blob).replace('/*__META__*/', json.dumps(meta, ensure_ascii=False))
dst = sys.argv[1] if len(sys.argv) > 1 else 'tuzla-meclis-kararlari.html'
open(dst, 'w', encoding='utf-8').write(out)
print(dst, len(out.encode('utf-8')) / 1e6, 'MB', meta)

# Tarayıcıda çift tıklayarak açılabilen, internet bağlantısı olmadan da çalışan tam sayfa
# (artifact sürümünde doctype/charset'i yayın platformu ekliyor; burada biz ekliyoruz)
standalone = ('<!doctype html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n'
              '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
              '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
              'body{margin:0;font-size:14px}img{max-width:100%}[hidden]{display:none!important}</style>\n'
              '</head>\n<body>\n' + out + '\n</body>\n</html>\n')
open('tuzla-meclis-kararlari-tarayici.html', 'w', encoding='utf-8').write(standalone)
print('tuzla-meclis-kararlari-tarayici.html (tarayıcıda doğrudan açmak için)')
