# Ödeme İşlemlerinde Kural Bazlı Fraud Tespiti (Mini Proje)

**Hanife Dilara Aşkın** — Kişisel öğrenme/portföy projesi

## Amaç

Bir ödeme kuruluşu (POS/kart işlemleri) senaryosunda, SQL kullanarak
kural bazlı bir fraud tespit sistemi kurmak, bu sistemin performansını
(precision/recall) ölçmek ve sonuçları yorumlamak. Proje, veri analizi
ve SQL becerilerimi fraud/risk analistliği bağlamında somut bir örnekle
göstermek amacıyla kendi inisiyatifimle hazırlanmıştır.

> **Not:** Veri seti tamamen sentetiktir (bkz. `data/generate_data.py`).
> Gerçek hiçbir kişi, kart veya işyeri bilgisi içermez. Fraud kalıpları,
> ödeme sektöründe yaygın bilinen senaryolara göre kurgulanmıştır.

## İş Bağlamı

Ödeme kuruluşları günde binlerce POS işlemini gerçek zamanlı
değerlendirmek zorundadır. Her işlemi manuel incelemek mümkün
olmadığından, önce **kural bazlı bir ön filtre** ile riskli işlemler
öne çıkarılır; ancak bu filtrenin ne kadar sıkı ya da gevşek olacağı
her zaman bir **precision–recall dengesi** kararıdır. Bu proje, o
kararın nasıl veriyle desteklenebileceğini gösteriyor.

## Veri Seti

`data/generate_data.py` çalıştırıldığında `transactions.db` (SQLite)
üretilir: 7.392 işlem, %5,3 fraud oranı. Her işlemde:

| Alan | Açıklama |
|---|---|
| `card_id`, `card_bin`, `card_country` | Kart bilgisi ve kartın kayıtlı ülkesi |
| `merchant_id`, `merchant_category` | İşyeri ve sektörü |
| `terminal_country` | İşlemin gerçekleştiği ülke |
| `amount`, `transaction_time`, `entry_mode` | Tutar, zaman, giriş yöntemi (chip/temassız/manuel) |
| `is_fraud`, `fraud_type` | Gerçek etiket (sadece değerlendirme için — gerçek sistemde bu bilgi işlem anında olmaz) |

Gömülü 4 fraud kalıbı: **kart testi (velocity)**, **ülke uyumsuzluğu**,
**gece yarısı anomali tutar**, **manuel giriş + yüksek tutar**.

## SQL Kuralları (`sql/`)

| Dosya | Kural |
|---|---|
| `01_kart_testi_velocity.sql` | Aynı kartın kısa sürede çok sayıda farklı işyerinde küçük tutarlı denemesi |
| `02_ulke_uyumsuzlugu.sql` | Kart ülkesi ≠ terminal ülkesi + yüksek tutar |
| `03_gece_yuksek_tutar.sql` | Gece saatlerinde, kategori ortalamasının 3 std sapma üzerinde tutar (z-score) |
| `04_manuel_giris_yuksek_tutar.sql` | Manuel kart girişi + kategori ortalamasının 3 katı üzeri tutar |
| `05_birlesik_risk_skoru.sql` | 4 kuralı birleştiren toplam risk skoru + "İncelemeye Al / Normal" kararı |

## Sonuçlar (`analysis/`)

`evaluate_rules.py`, birleşik risk skorunu farklı eşik değerlerinde
gerçek etiketlerle karşılaştırıp precision/recall/F1 hesaplıyor:

| Eşik | Precision | Recall | F1 | İnceleme Oranı |
|---|---|---|---|---|
| ≥1 kural | 62.4% | 86.7% | 72.6% | %7,4 |
| ≥2 kural | 100.0% | 12.2% | 21.8% | %0,7 |
| ≥3 kural | 100.0% | 1.3% | 2.5% | %0,1 |

**Temel bulgu:** Tek bir kuralın tetiklenmesini yeterli sayan (eşik=1)
yaklaşım, işlemlerin yalnızca %7,4'ünü incelemeye yönlendirerek
fraud'ların **%87'sini** yakalıyor ve bu incelenenlerin **%62'si**
gerçekten fraud çıkıyor — bu, gerçek dünyada makul kabul edilebilecek
bir denge. Detaylı yorum ve grafik için `analysis/results.md` ve
`analysis/precision_recall_by_threshold.png` dosyalarına bakınız.

## Nasıl Çalıştırılır

```bash
cd data && python3 generate_data.py        # transactions.db oluşturur
cp transactions.db ../sql/                 # SQL dosyalarının kullandığı yol
cd ../analysis && python3 evaluate_rules.py  # results.md + grafik üretir
```

SQL dosyalarını doğrudan incelemek için herhangi bir SQLite istemcisiyle
(`transactions.db`) veya `sqlite3`/DB Browser for SQLite ile açabilirsiniz.

## Sonraki Adımlar (gerçek bir ekipte nasıl devam ederdim)

- Kuralları birbirinden bağımsız ağırlıklandırmak yerine, geçmiş
  vakalardan öğrenen bir **lojistik regresyon / gradient boosting**
  modeliyle karşılaştırmak
- **Zaman bazlı geri test (backtesting)**: kuralları geçmiş bir dönemde
  eğitip, sonraki dönemde test etmek (bu projede tüm veri tek seferde
  değerlendirildi — gerçek sistemde veri sızıntısını önlemek gerekir)
- Yanlış pozitiflerin müşteri deneyimine etkisini (ör. reddedilen meşru
  işlem sayısı) maliyet olarak modele dahil etmek

## Kullanılan Araçlar

Python (pandas, sqlite3, matplotlib), SQL (SQLite — PostgreSQL'e taşınabilir
sözdizimi), istatistiksel z-score, precision/recall/F1 değerlendirmesi.
