# Kural Bazlı Fraud Tespiti — Sonuç Raporu

## Eşik Değeri Karşılaştırması (Precision–Recall Trade-off)

| Eşik (risk_skoru >=) | Precision | Recall | F1 | İnceleme Oranı |
|---|---|---|---|---|
| 1 | 62.4% | 86.7% | 72.6% | 7.37% |
| 2 | 100.0% | 12.2% | 21.8% | 0.65% |
| 3 | 100.0% | 1.3% | 2.5% | 0.07% |
| 4 | 0.0% | 0.0% | 0.0% | 0.00% |

Eşik yükseldikçe (daha çok kural birlikte tetiklenmeli) precision artıyor ama
recall düşüyor — az sayıda ama neredeyse kesin fraud yakalanıyor. Eşik
düştükçe daha fazla fraud yakalanıyor ama incelemeye giden normal işlem
sayısı da artıyor. Aşağıdaki ana rapor **eşik = 2** için detaylandırılmıştır
(sql/05_birlesik_risk_skoru.sql dosyasındaki "karar" sütunuyla birebir aynı).

## Karışıklık Matrisi (Confusion Matrix) — Eşik = 2

| | Gerçek: Fraud | Gerçek: Normal |
|---|---|---|
| **Tahmin: İncelemeye Al** | 48 (Doğru Pozitif) | 0 (Yanlış Pozitif) |
| **Tahmin: Normal** | 344 (Kaçırılan Fraud) | 7000 (Doğru Negatif) |

## Metrikler — Eşik = 2

- **Precision (Kesinlik):** 100.0% — İncelemeye alınan işlemlerin yüzde kaçı gerçekten fraud
- **Recall (Duyarlılık):** 12.2% — Gerçek fraud işlemlerinin yüzde kaçı yakalandı
- **F1 Skoru:** 21.8%
- **İnceleme Oranı:** 0.65% — Tüm işlemlerin yüzde kaçı manuel incelemeye düştü
- **Toplam İşlem:** 7392, **Gerçek Fraud:** 392

## Yorum

Eşik = 2 kullanıldığında sistem **çok temkinli**: incelemeye giden işlemlerin
**%100'ü gerçekten fraud** (hiç yanlış alarm yok) ama fraud'ların
sadece **%12'ini** yakalıyor. Bunun nedeni, senaryoların çoğunun
(kart testi, ülke uyumsuzluğu, gece yüksek tutar, manuel yüksek tutar) tek
başına yalnızca **bir** kuralı tetiklemesi — yani "2 kural birden tetiklensin"
şartı gerçekte birbirinden bağımsız fraud tiplerini kaçırıyor.

Eşik = 1'e düşürüldüğünde (tabloya bakınız) recall belirgin şekilde artıyor,
precision biraz düşüyor — bu, gerçek fraud ekiplerinin her gün yaptığı klasik
**precision–recall dengesi** kararına birebir örnek. Hangi eşiğin seçileceği
işin önceliğine bağlı: müşteri deneyimini bozmamak öncelikliyse yüksek eşik,
kaybı en aza indirmek öncelikliyse düşük eşik tercih edilir.

Kalan kaçırılan fraud işlemler, kuralların henüz kapsamadığı daha incelikli
kalıpları (ör. çok yavaş/sabırlı kart testi) işaret ediyor — bu da projenin
"sonraki adımlar" bölümünde önerilen makine öğrenmesi modelinin neden
gerekli olduğunu gösteriyor.
