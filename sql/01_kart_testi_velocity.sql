-- 01_kart_testi_velocity.sql
-- ------------------------------------------------------------
-- KART TESTİ (velocity fraud) TESPİTİ
-- Mantık: Dolandırıcılar çaldıkları kart bilgilerinin "canlı" olup
-- olmadığını anlamak için kısa sürede birden fazla işyerinde küçük
-- tutarlı işlem dener. Bu sorgu, aynı kartın 10 dakikalık pencerede
-- 4'ten fazla farklı işlemde kullanılmasını yakalar.
--
-- Not: SQLite ve PostgreSQL'de aynı şekilde çalışır (self-join
-- tabanlı, pencere fonksiyonu gerektirmez -> taşınabilirlik yüksek).
-- ------------------------------------------------------------

SELECT
    t1.card_id,
    COUNT(*) AS islem_sayisi_10dk,
    MIN(t1.transaction_time) AS ilk_islem,
    MAX(t1.transaction_time) AS son_islem,
    ROUND(AVG(t1.amount), 2) AS ortalama_tutar,
    GROUP_CONCAT(DISTINCT t1.merchant_id) AS kullanilan_isyerleri
FROM transactions t1
JOIN transactions t2
    ON t1.card_id = t2.card_id
    AND t2.transaction_time BETWEEN t1.transaction_time
        AND datetime(t1.transaction_time, '+10 minutes')
GROUP BY t1.card_id, t1.transaction_id
HAVING COUNT(*) >= 4
ORDER BY islem_sayisi_10dk DESC;

-- Basitleştirilmiş "kart bazında toplam şüpheli yoğunluk" özeti:
-- (rapor / dashboard için)
SELECT
    card_id,
    COUNT(*) AS toplam_islem,
    SUM(CASE WHEN amount < 25 THEN 1 ELSE 0 END) AS kucuk_tutarli_islem,
    COUNT(DISTINCT merchant_id) AS farkli_isyeri_sayisi
FROM transactions
GROUP BY card_id
HAVING kucuk_tutarli_islem >= 4 AND farkli_isyeri_sayisi >= 3
ORDER BY kucuk_tutarli_islem DESC;
