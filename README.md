# Tuzla Meclis Kararları

Tuzla Belediye Meclisi'nin yayımladığı karar PDF'lerini toplayıp metinlerinden konu, teklif eden birim, komisyon, oylama, muhalefet ve mahalle bilgilerini çıkaran; sonucu tek dosyalık bir analiz sayfasında gösteren araç. Bağımsız bir çalışmadır; resmî kayıt için her kararın belediye sitesindeki PDF'i esas alınır.

## Kurulum

Python 3.12 ve PyMuPDF gerekir:

```
pip install pymupdf
```

## Veriyi güncelleme

Sırasıyla çalıştırın:

```
python fetch.py       # karar listesini API'den çeker, PDF'leri cache/pdfs'e indirir, metinleri çıkarır
python recovered.py   # sitede olmayan kararlar için ek kaynakları (Wayback, atıflar, açık veri, gündem) hazırlar
python parse.py       # her karardan alanları çıkarır, mükerrerleri birleştirir, eksik numaraları hesaplar
python organize.py    # PDF'leri kararlar/<yıl>/ altına okunur adlarla dizer, kararlar-listesi.csv yazar
python build.py       # template.html'den iki sayfa üretir
```

Çıktılar:

- `tuzla-meclis-kararlari-tarayici.html`: tarayıcıda çift tıklayarak açılan tam sayfa.
- `tuzla-meclis-kararlari.html`: claude.ai Artifact olarak yayımlanan sürüm (doctype/charset'i yayın platformu ekler).
- `kararlar/kararlar-listesi.csv`: Excel'de açılan karar listesi (`;` ayraçlı, UTF-8).

## Yayın (GitHub Pages)

`.github/workflows/pages.yml` her gün 03:00 UTC'de (06:00 Türkiye), `main`'e her gönderimde ve Actions sekmesinden elle çalıştırıldığında veri hattını (fetch → recovered → parse → build) çalıştırır ve sayfayı GitHub Pages'e yayımlar. İndirilen PDF'ler Actions önbelleğinde saklanır; her gece yalnızca yeni kararlar indirilir.

İlk kurulum (bir kez):

1. GitHub'da boş bir depo açın ve bu depoyu oraya gönderin.
2. Depo ayarlarında **Settings → Pages → Build and deployment → Source** alanını **GitHub Actions** yapın.
3. **Actions** sekmesinden "Sayfayı güncelle ve yayımla" iş akışını çalıştırın. İlk çalıştırma bütün PDF'leri indirdiği için birkaç dakika sürer.

## Klasörler

| Yol | İçerik | Depoda mı |
|---|---|---|
| `*.py`, `template.html` | Veri hattı ve sayfa şablonu | Evet |
| `data/recovered/` | Sitede olmayan kararlar için elde toplanan kaynaklar: Wayback kopyaları, meclis gündemi ilanları, açık veri karar sayıları, İBB kararlarındaki Tuzla atıfları | Evet |
| `data/recovered/plan-2021-03-08/` | 08.03.2021 onaylı imar planının (6068 ada 1 ve 5 parseller dahil) raporları ve paftaları; PNG'ler depoda, PDF'ler değil | Kısmen |
| `cache/`, `kararlar/` | İndirilen PDF'ler | Hayır |
| `data/*.json` | Betiklerin ürettiği veri | Hayır |

Plan PDF'leri Çevre, Şehircilik ve İklim Değişikliği İstanbul İl Müdürlüğü'nün 15.03.2021 tarihli duyurusundaki arşivden alındı:
https://webdosya.csb.gov.tr/db/istanbul/duyurular/web-tuzla--cmeler-ayd_nl_-20210315113317.rar

## Kaynaklar

- Belediye karar listesi: `https://www.tuzla.bel.tr/api/public/kurumsal/meclis-encumen/meclis-kararlari`
- Eski site kopyaları: Wayback Machine (web.archive.org)
- Yıllık karar sayıları: veri.tuzla.bel.tr açık veri portalı
- İBB meclis kararları (Tuzla kararlarına atıflar için): `https://webapi.ibb.istanbul/api/meclis-kararlari`

Konu, kategori, birim, oylama ve mahalle alanları kalıplarla otomatik çıkarılır; tek tük hata olabilir.
