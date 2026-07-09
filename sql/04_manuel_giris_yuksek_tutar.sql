-- 04_manuel_giris_yuksek_tutar.sql
-- ------------------------------------------------------------
-- MANUEL KART GİRİŞİ + YÜKSEK TUTAR TESPİTİ
-- Mantık: Kart bilgisinin fiziksel olarak okutulmadan (chip/temassız
-- değil) elle girildiği işlemler, çalıntı kart numaralarının
-- kullanıldığı senaryolarda daha sık görülür. Bu risk tek başına
-- düşükken, yüksek tutarla birleştiğinde önemli bir sinyal olur.
-- ------------------------------------------------------------

WITH kategori_istatistik AS (
    SELECT merchant_category, AVG(amount) AS ort_tutar
    FROM transactions
    GROUP BY merchant_category
)
SELECT
    t.transaction_id,
    t.card_id,
    t.merchant_category,
    t.amount,
    ROUND(k.ort_tutar, 2) AS kategori_ortalamasi,
    ROUND(t.amount / k.ort_tutar, 2) AS ortalamaya_oran,
    t.entry_mode,
    t.transaction_time
FROM transactions t
JOIN kategori_istatistik k ON t.merchant_category = k.merchant_category
WHERE t.entry_mode = 'manuel'
    AND t.amount > k.ort_tutar * 3
ORDER BY ortalamaya_oran DESC;
