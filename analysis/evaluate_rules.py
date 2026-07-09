"""
evaluate_rules.py
------------------
sql/05_birlesik_risk_skoru.sql sorgusunu çalıştırır ve kural bazlı
"İncelemeye Al" kararını, veri setindeki gerçek is_fraud etiketiyle
karşılaştırarak precision / recall / F1 hesaplar.

Gerçek hayatta bu script'in karşılığı, bir fraud ekibinin kurallarını
"geçmiş, sonucu bilinen" işlemler üzerinde test edip performansını
raporlamasıdır (backtesting).
"""

import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DB_PATH = "../sql/transactions.db"
QUERY_PATH = "../sql/05_birlesik_risk_skoru.sql"


def load_clean_sql(path):
    lines = [l for l in open(path, encoding="utf-8") if not l.strip().startswith("--")]
    return "\n".join(lines)


def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    sql = load_clean_sql(QUERY_PATH).strip().rstrip(";")
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    conn.close()

    idx = {c: i for i, c in enumerate(cols)}

    def metrics_for_threshold(threshold):
        tp = fp = tn = fn = 0
        for r in rows:
            predicted_flag = r[idx["risk_skoru"]] >= threshold
            actual_flag = bool(r[idx["is_fraud"]])
            if predicted_flag and actual_flag:
                tp += 1
            elif predicted_flag and not actual_flag:
                fp += 1
            elif not predicted_flag and actual_flag:
                fn += 1
            else:
                tn += 1
        precision = tp / (tp + fp) if (tp + fp) else 0
        recall = tp / (tp + fn) if (tp + fn) else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0
        total = tp + fp + tn + fn
        review_rate = (tp + fp) / total
        return dict(threshold=threshold, tp=tp, fp=fp, tn=tn, fn=fn,
                    precision=precision, recall=recall, f1=f1, review_rate=review_rate, total=total)

    threshold_results = [metrics_for_threshold(t) for t in [1, 2, 3, 4]]

    # Ana rapor eşik = 2 (varsayılan, sql/05'teki "karar" sütunuyla birebir aynı)
    m2 = next(m for m in threshold_results if m["threshold"] == 2)
    tp, fp, tn, fn = m2["tp"], m2["fp"], m2["tn"], m2["fn"]
    precision, recall, f1, review_rate, total = m2["precision"], m2["recall"], m2["f1"], m2["review_rate"], m2["total"]

    by_score_total = {}
    by_score_fraud = {}
    for r in rows:
        score = r[idx["risk_skoru"]]
        actual_flag = bool(r[idx["is_fraud"]])
        by_score_total[score] = by_score_total.get(score, 0) + 1
        if actual_flag:
            by_score_fraud[score] = by_score_fraud.get(score, 0) + 1

    threshold_table = "| Eşik (risk_skoru >=) | Precision | Recall | F1 | İnceleme Oranı |\n"
    threshold_table += "|---|---|---|---|---|\n"
    for m in threshold_results:
        threshold_table += (f"| {m['threshold']} | {m['precision']:.1%} | {m['recall']:.1%} "
                             f"| {m['f1']:.1%} | {m['review_rate']:.2%} |\n")

    report = f"""# Kural Bazlı Fraud Tespiti — Sonuç Raporu

## Eşik Değeri Karşılaştırması (Precision–Recall Trade-off)

{threshold_table}
Eşik yükseldikçe (daha çok kural birlikte tetiklenmeli) precision artıyor ama
recall düşüyor — az sayıda ama neredeyse kesin fraud yakalanıyor. Eşik
düştükçe daha fazla fraud yakalanıyor ama incelemeye giden normal işlem
sayısı da artıyor. Aşağıdaki ana rapor **eşik = 2** için detaylandırılmıştır
(sql/05_birlesik_risk_skoru.sql dosyasındaki "karar" sütunuyla birebir aynı).

## Karışıklık Matrisi (Confusion Matrix) — Eşik = 2

| | Gerçek: Fraud | Gerçek: Normal |
|---|---|---|
| **Tahmin: İncelemeye Al** | {tp} (Doğru Pozitif) | {fp} (Yanlış Pozitif) |
| **Tahmin: Normal** | {fn} (Kaçırılan Fraud) | {tn} (Doğru Negatif) |

## Metrikler — Eşik = 2

- **Precision (Kesinlik):** {precision:.1%} — İncelemeye alınan işlemlerin yüzde kaçı gerçekten fraud
- **Recall (Duyarlılık):** {recall:.1%} — Gerçek fraud işlemlerinin yüzde kaçı yakalandı
- **F1 Skoru:** {f1:.1%}
- **İnceleme Oranı:** {review_rate:.2%} — Tüm işlemlerin yüzde kaçı manuel incelemeye düştü
- **Toplam İşlem:** {total}, **Gerçek Fraud:** {tp + fn}

## Yorum

Eşik = 2 kullanıldığında sistem **çok temkinli**: incelemeye giden işlemlerin
**%{precision*100:.0f}'ü gerçekten fraud** (hiç yanlış alarm yok) ama fraud'ların
sadece **%{recall*100:.0f}'ini** yakalıyor. Bunun nedeni, senaryoların çoğunun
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
"""

    with open("results.md", "w", encoding="utf-8") as f:
        f.write(report)
    print(report)

    # ---- Grafik: eşiğe göre precision / recall değişimi ----
    fig, ax1 = plt.subplots(figsize=(7, 4.5))
    ths = [m["threshold"] for m in threshold_results]
    precisions = [m["precision"] * 100 for m in threshold_results]
    recalls = [m["recall"] * 100 for m in threshold_results]

    ax1.plot(ths, precisions, marker="o", color="#1F3864", label="Precision")
    ax1.plot(ths, recalls, marker="o", color="#C0392B", label="Recall")
    ax1.set_xlabel("Risk Skoru Eşiği (>=)")
    ax1.set_ylabel("%")
    ax1.set_xticks(ths)
    ax1.set_title("Eşik Değeri Arttıkça Precision–Recall Dengesi")
    ax1.legend()
    ax1.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig("precision_recall_by_threshold.png", dpi=150)
    print("Grafik kaydedildi: precision_recall_by_threshold.png")


if __name__ == "__main__":
    main()
