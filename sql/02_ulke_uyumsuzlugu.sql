-- 02_ulke_uyumsuzlugu.sql
-- ------------------------------------------------------------
-- ÜLKE UYUMSUZLUĞU TESPİTİ
-- Mantık: Kartın kayıtlı olduğu ülke (card_country) ile işlemin
-- gerçekleştiği terminalin ülkesi (terminal_country) farklıysa VE
-- tutar belirli bir eşiğin (2.000 TL) üzerindeyse, bu işlem
-- ek incelemeye alınmalıdır. Küçük tutarlı yurt dışı işlemler
-- (örn. online abonelik) genelde meşru olduğu için eşik kullanılır.
-- ------------------------------------------------------------

SELECT
    transaction_id,
    card_id,
    card_country,
    terminal_country,
    amount,
    transaction_time,
    merchant_category
FROM transactions
WHERE card_country <> terminal_country
    AND amount > 2000
ORDER BY amount DESC;

-- Ülke bazında risk özeti (hangi ülke çiftleri en çok tekrar ediyor?)
SELECT
    card_country,
    terminal_country,
    COUNT(*) AS islem_sayisi,
    ROUND(AVG(amount), 2) AS ortalama_tutar
FROM transactions
WHERE card_country <> terminal_country
GROUP BY card_country, terminal_country
ORDER BY islem_sayisi DESC;
