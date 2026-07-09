-- 03_gece_yuksek_tutar.sql
-- ------------------------------------------------------------
-- GECE YARISI ANOMALİ TUTAR TESPİTİ
-- Mantık: Her işyeri kategorisinin kendine özgü bir "normal" tutar
-- aralığı vardır (ör. Market ~250 TL, Kuyumcu ~9.000 TL). Bir işlemin
-- tutarı, kendi kategorisinin ortalamasının 3 standart sapma üzerinde
-- ise VE gece 00:00-05:00 arasında gerçekleşmişse şüpheli kabul edilir.
-- Bu yaklaşım "tek bir sabit eşik" yerine kategoriye göre normalleşmiş
-- bir anomali tespiti örneğidir (istatistiksel z-score mantığı).
-- ------------------------------------------------------------

WITH kategori_istatistik AS (
    SELECT
        merchant_category,
        AVG(amount) AS ort_tutar,
        -- SQLite'ta STDDEV yok; varyansı elle hesaplıyoruz
        SQRT(AVG(amount * amount) - AVG(amount) * AVG(amount)) AS std_tutar
    FROM transactions
    GROUP BY merchant_category
)
SELECT
    t.transaction_id,
    t.card_id,
    t.merchant_category,
    t.amount,
    ROUND(k.ort_tutar, 2) AS kategori_ortalamasi,
    ROUND((t.amount - k.ort_tutar) / NULLIF(k.std_tutar, 0), 2) AS z_score,
    t.transaction_time
FROM transactions t
JOIN kategori_istatistik k ON t.merchant_category = k.merchant_category
WHERE CAST(strftime('%H', t.transaction_time) AS INTEGER) BETWEEN 0 AND 5
    AND t.amount > k.ort_tutar + 3 * k.std_tutar
ORDER BY z_score DESC;
