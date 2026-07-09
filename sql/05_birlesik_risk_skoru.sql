-- 05_birlesik_risk_skoru.sql
-- ------------------------------------------------------------
-- BİRLEŞİK RİSK SKORU
-- Tek bir kuralın tetiklenmesi çoğu zaman yeterli değildir;
-- gerçek fraud sistemleri birden fazla sinyali birleştirip bir
-- "risk skoru" üretir. Burada 4 kuralın her biri 1 puan olacak
-- şekilde basit bir toplam skor oluşturuluyor. Skor >= 2 olan
-- işlemler "incelemeye alınmalı" (manual review) olarak işaretlenir.
--
-- Bu, gerçek dünyada kullanılan "rule-based scoring engine"
-- yaklaşımının basitleştirilmiş bir versiyonudur.
-- ------------------------------------------------------------

WITH kategori_istatistik AS (
    SELECT
        merchant_category,
        AVG(amount) AS ort_tutar,
        SQRT(AVG(amount * amount) - AVG(amount) * AVG(amount)) AS std_tutar
    FROM transactions
    GROUP BY merchant_category
),
kart_testi AS (
    SELECT DISTINCT card_id
    FROM (
        SELECT
            card_id,
            COUNT(*) AS kucuk_tutarli_islem,
            COUNT(DISTINCT merchant_id) AS farkli_isyeri
        FROM transactions
        WHERE amount < 25
        GROUP BY card_id
        HAVING kucuk_tutarli_islem >= 4 AND farkli_isyeri >= 3
    )
),
skorlu AS (
    SELECT
        t.transaction_id,
        t.card_id,
        t.is_fraud,               -- gerçek etiket (sadece değerlendirme için)
        t.fraud_type,
        (CASE WHEN kt.card_id IS NOT NULL THEN 1 ELSE 0 END)
        + (CASE WHEN t.card_country <> t.terminal_country AND t.amount > 2000 THEN 1 ELSE 0 END)
        + (CASE WHEN CAST(strftime('%H', t.transaction_time) AS INTEGER) BETWEEN 0 AND 5
                 AND t.amount > k.ort_tutar + 3 * k.std_tutar THEN 1 ELSE 0 END)
        + (CASE WHEN t.entry_mode = 'manuel' AND t.amount > k.ort_tutar * 3 THEN 1 ELSE 0 END)
          AS risk_skoru
    FROM transactions t
    JOIN kategori_istatistik k ON t.merchant_category = k.merchant_category
    LEFT JOIN kart_testi kt ON t.card_id = kt.card_id
)
SELECT
    transaction_id,
    card_id,
    risk_skoru,
    CASE WHEN risk_skoru >= 2 THEN 'İncelemeye Al' ELSE 'Normal' END AS karar,
    is_fraud,
    fraud_type
FROM skorlu
ORDER BY risk_skoru DESC;
