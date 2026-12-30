"""Giai đoạn 3: Phân khúc khách hàng RFM, kiểm tra bảng quyết định 27 tổ hợp,
ước lượng tham số (n_s, q_s, v_s, CI 95%) và kiểm chứng CH1 / H1.

Quy ước đã chốt (khớp report/main.tex và xử lý chuẩn các biên dữ liệu):
- Chỉ xét khách hàng có >= 1 hóa đơn mua thường (F >= 1) trong cửa sổ quan sát.
- R = số ngày từ lần mua thường cuối cùng đến T0: < 30 -> 3đ, 30..90 -> 2đ, > 90 -> 1đ.
- F = số hóa đơn thường duy nhất (hóa đơn hủy 'C' không tính vào F).
  Vì q33(F) = 1 ở cả hai giai đoạn: F <= q33 -> 1đ, q33 < F < q67 -> 2đ, F >= q67 -> 3đ.
- M = tổng LineTotal (đã trừ hóa đơn hủy 'C'): < q33 -> 1đ, [q33, q67) -> 2đ, >= q67 -> 3đ.
- Luật 5 nhóm theo đúng thứ tự ưu tiên:
    1) R=3 và F=3 -> Trung thành
    2) R=1 và (F=3 hoặc M=3) -> Nguy cơ rời bỏ
    3) R=3 và F=1 -> Mới
    4) R=1 và F=1 -> Không ưu tiên
    5) Còn lại -> Bình thường
- Mua lại trong 90 ngày sau T0: có >= 1 hóa đơn mua thường trong [T0, T0 + 90 ngày).
- v_s: lợi nhuận gộp bình quân (= doanh thu ròng 90 ngày * GROSS_MARGIN) của người có mua lại.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

CLEAN_PATH = config.DATA_PROCESSED_DIR / "online_retail_II_clean.csv"


def assign_segment(r_score: int, f_score: int, m_score: int) -> str:
    """Áp luật NẾU–THÌ theo đúng thứ tự ưu tiên trong report/main.tex."""
    if r_score == 3 and f_score == 3:
        return "Trung thành"
    if r_score == 1 and (f_score == 3 or m_score == 3):
        return "Nguy cơ rời bỏ"
    if r_score == 3 and f_score == 1:
        return "Mới"
    if r_score == 1 and f_score == 1:
        return "Không ưu tiên"
    return "Bình thường"


def build_decision_table_27() -> pd.DataFrame:
    """Sinh và kiểm tra bảng quyết định 27 tổ hợp (R, F, M) in {1,2,3}^3."""
    rows = []
    for r, f, m in itertools.product([3, 2, 1], [3, 2, 1], [3, 2, 1]):
        seg = assign_segment(r, f, m)
        matched_rules = []
        if r == 3 and f == 3:
            matched_rules.append("Luật 1 (Trung thành)")
        if r == 1 and (f == 3 or m == 3):
            matched_rules.append("Luật 2 (Nguy cơ rời bỏ)")
        if r == 3 and f == 1:
            matched_rules.append("Luật 3 (Mới)")
        if r == 1 and f == 1:
            matched_rules.append("Luật 4 (Không ưu tiên)")
        if not matched_rules:
            matched_rules.append("Luật 5 (Còn lại -> Bình thường)")
        rows.append({
            "R_score": r,
            "F_score": f,
            "M_score": m,
            "RFM_code": f"{r}{f}{m}",
            "segment": seg,
            "matched_rule_first": matched_rules[0],
            "num_rules_matched": len(matched_rules),
            "all_rules_matched": "; ".join(matched_rules),
        })
    dt = pd.DataFrame(rows)
    assert len(dt) == 27, f"Kỳ vọng 27 tổ hợp, nhận {len(dt)}"
    assert dt["segment"].isin(config.SEGMENTS).all(), "Có nhãn nhóm không hợp lệ"
    assert dt["RFM_code"].nunique() == 27, "Có tổ hợp trùng lặp"
    return dt


def compute_rfm_period(
    df: pd.DataFrame,
    obs_start: str,
    t0: str,
    horizon_days: int,
) -> tuple[pd.DataFrame, dict]:
    """Tính RFM, gán nhóm và gắn nhãn kết cục 90 ngày sau T0 cho một giai đoạn."""
    s = pd.Timestamp(obs_start)
    e = pd.Timestamp(t0)
    fut_end = e + pd.Timedelta(days=horizon_days)

    w_obs = df[(df["InvoiceDate"] >= s) & (df["InvoiceDate"] < e)]
    w_norm = w_obs[~w_obs["IsCancel"]]

    # Chỉ khách có >= 1 hóa đơn thường mới có R và F >= 1
    last_date = w_norm.groupby("Customer ID")["InvoiceDate"].max()
    r_days = (e - last_date).dt.days
    f_cnt = w_norm.groupby("Customer ID")["Invoice"].nunique()
    # Hóa đơn hủy được trừ vào M
    m_net = w_obs.groupby("Customer ID")["LineTotal"].sum()
    # Số hóa đơn hủy để tham khảo/kiểm tra
    c_cnt = w_obs[w_obs["IsCancel"]].groupby("Customer ID")["Invoice"].nunique()

    only_cancel_count = int(len(set(w_obs["Customer ID"].unique()) - set(f_cnt.index)))

    rfm = pd.DataFrame({"R": r_days, "F": f_cnt}).join(m_net.rename("M"), how="left").join(c_cnt.rename("CancelInvoices"), how="left")
    rfm["M"] = rfm["M"].fillna(0.0)
    rfm["CancelInvoices"] = rfm["CancelInvoices"].fillna(0).astype(int)
    rfm.index.name = "Customer ID"
    rfm = rfm.reset_index()

    # Ngưỡng phân vị 33% / 67%
    f_q33, f_q67 = rfm["F"].quantile([1 / 3, 2 / 3]).values
    m_q33, m_q67 = rfm["M"].quantile([1 / 3, 2 / 3]).values

    # Chấm điểm R: <30 -> 3, 30..90 -> 2, >90 -> 1
    rfm["R_score"] = np.where(rfm["R"] < 30, 3, np.where(rfm["R"] <= 90, 2, 1))
    # Chấm điểm F: <=q33 -> 1 (xử lý đồng hạng q33=1), q33<F<q67 -> 2, >=q67 -> 3
    rfm["F_score"] = np.where(rfm["F"] <= f_q33, 1, np.where(rfm["F"] < f_q67, 2, 3))
    # Chấm điểm M: <q33 -> 1, [q33, q67) -> 2, >=q67 -> 3
    rfm["M_score"] = np.where(rfm["M"] < m_q33, 1, np.where(rfm["M"] < m_q67, 2, 3))

    rfm["RFM_code"] = rfm["R_score"].astype(str) + rfm["F_score"].astype(str) + rfm["M_score"].astype(str)
    rfm["segment"] = [
        assign_segment(int(r), int(f), int(m))
        for r, f, m in zip(rfm["R_score"], rfm["F_score"], rfm["M_score"])
    ]

    # Kết cục 90 ngày sau T0
    w_fut = df[(df["InvoiceDate"] >= e) & (df["InvoiceDate"] < fut_end)]
    w_fut_norm = w_fut[~w_fut["IsCancel"]]
    fut_orders = w_fut_norm.groupby("Customer ID")["Invoice"].nunique().rename("fut_orders")
    fut_net_rev = w_fut.groupby("Customer ID")["LineTotal"].sum().rename("fut_net_rev")

    rfm = rfm.merge(fut_orders, on="Customer ID", how="left").merge(fut_net_rev, on="Customer ID", how="left")
    rfm["fut_orders"] = rfm["fut_orders"].fillna(0).astype(int)
    rfm["fut_net_rev"] = rfm["fut_net_rev"].fillna(0.0)
    rfm["rebuy_90d"] = (rfm["fut_orders"] >= 1).astype(int)
    # Chỉ tính doanh thu/lợi nhuận của người có mua lại (rebuy_90d == 1)
    rfm["fut_gross_profit"] = np.where(rfm["rebuy_90d"] == 1, rfm["fut_net_rev"] * config.GROSS_MARGIN, 0.0)

    # Giá trị đơn trung bình toàn giai đoạn (tham chiếu cho Giai đoạn 4)
    avg_order_value_obs = float(w_norm.groupby("Invoice")["LineTotal"].sum().mean())
    avg_order_value_fut = float(w_fut_norm.groupby("Invoice")["LineTotal"].sum().mean()) if len(w_fut_norm) > 0 else 0.0
    total_fut_rev_all = float(w_fut["LineTotal"].sum())
    total_fut_rev_cohort = float(rfm.loc[rfm["rebuy_90d"] == 1, "fut_net_rev"].sum())

    meta = {
        "obs_start": obs_start,
        "t0": t0,
        "fut_end": str(fut_end.date()),
        "customers_f_ge_1": int(len(rfm)),
        "customers_only_cancel_excluded": only_cancel_count,
        "customers_m_le_zero": int((rfm["M"] <= 0).sum()),
        "f_q33": float(f_q33),
        "f_q67": float(f_q67),
        "m_q33": round(float(m_q33), 2),
        "m_q67": round(float(m_q67), 2),
        "total_obs_net_rev": round(float(rfm["M"].sum()), 2),
        "total_fut_net_rev_all_customers": round(total_fut_rev_all, 2),
        "total_fut_net_rev_cohort_buyers": round(total_fut_rev_cohort, 2),
        "avg_order_value_obs": round(avg_order_value_obs, 2),
        "avg_order_value_fut": round(avg_order_value_fut, 2),
        "overall_rebuy_rate": round(float(rfm["rebuy_90d"].mean()), 6),
        "rebuy_with_nonpos_net_rev": int(((rfm["rebuy_90d"] == 1) & (rfm["fut_net_rev"] <= 0)).sum()),
        "r_score_counts": {int(k): int(v) for k, v in rfm["R_score"].value_counts().sort_index().items()},
        "f_score_counts": {int(k): int(v) for k, v in rfm["F_score"].value_counts().sort_index().items()},
        "m_score_counts": {int(k): int(v) for k, v in rfm["M_score"].value_counts().sort_index().items()},
    }
    return rfm, meta


def summarize_segments(rfm: pd.DataFrame, suffix: str) -> pd.DataFrame:
    """Tổng hợp tham số n_s, q_s, SE_s, CI 95%, v_s theo 5 nhóm."""
    total_n = len(rfm)
    total_m = float(rfm["M"].sum())
    rows = []
    for seg in config.SEGMENTS:
        sub = rfm[rfm["segment"] == seg]
        n_s = int(len(sub))
        buyers = sub[sub["rebuy_90d"] == 1]
        n_buy = int(len(buyers))
        q_s = float(n_buy / n_s) if n_s > 0 else 0.0
        se_s = float(np.sqrt(q_s * (1.0 - q_s) / n_s)) if n_s > 0 else 0.0
        ci_low = max(0.0, q_s - 1.96 * se_s)
        ci_high = min(1.0, q_s + 1.96 * se_s)
        v_s = float(buyers["fut_net_rev"].mean() * config.GROSS_MARGIN) if n_buy > 0 else 0.0
        avg_order_fut_s = float(buyers["fut_net_rev"].sum() / buyers["fut_orders"].sum()) if buyers["fut_orders"].sum() > 0 else 0.0
        rev_s = float(sub["M"].sum())
        rows.append({
            "segment": seg,
            f"n_{suffix}": n_s,
            f"cust_share_{suffix}_pct": round(n_s / total_n * 100, 2) if total_n > 0 else 0.0,
            f"rev_{suffix}": round(rev_s, 2),
            f"rev_share_{suffix}_pct": round(rev_s / total_m * 100, 2) if total_m > 0 else 0.0,
            f"buyers_{suffix}": n_buy,
            f"q_{suffix}": q_s,
            f"se_{suffix}": se_s,
            f"ci95_low_{suffix}": ci_low,
            f"ci95_high_{suffix}": ci_high,
            f"v_{suffix}": v_s,
            f"avg_buyer_net_rev_{suffix}": float(buyers["fut_net_rev"].mean()) if n_buy > 0 else 0.0,
            f"avg_order_val_{suffix}": avg_order_fut_s,
        })
    return pd.DataFrame(rows)


def count_concordant_pairs(q1: dict[str, float], q2: dict[str, float]) -> tuple[int, int, list[dict]]:
    """Đếm số cặp nhóm giữ nguyên thứ tự theo q_s giữa 2 giai đoạn (trên 10 cặp)."""
    segs = config.SEGMENTS
    concordant = 0
    total = 0
    details = []
    for s1, s2 in itertools.combinations(segs, 2):
        total += 1
        d1 = q1[s1] - q1[s2]
        d2 = q2[s1] - q2[s2]
        same = (d1 > 0 and d2 > 0) or (d1 < 0 and d2 < 0) or (d1 == 0 and d2 == 0)
        if same:
            concordant += 1
        details.append({
            "pair": f"{s1} vs {s2}",
            "diff_est": round(d1, 4),
            "diff_val": round(d2, 4),
            "same_order": bool(same),
        })
    return concordant, total, details


def main() -> None:
    proc = psutil.Process()
    t0_all = time.perf_counter()

    print(f"[1/4] Đang đọc {CLEAN_PATH} ...")
    df = pd.read_csv(CLEAN_PATH, parse_dates=["InvoiceDate"])
    print(f"      Đã nạp {len(df):,} dòng.")

    # 1. Bảng quyết định 27 tổ hợp
    print("[2/4] Đang tạo và kiểm tra bảng quyết định 27 tổ hợp ...")
    dt27 = build_decision_table_27()
    dt27_path = config.OUTPUTS_DIR / "rfm_decision_table_27.csv"
    dt27.to_csv(dt27_path, index=False, encoding="utf-8-sig")
    print(f"      OK: {len(dt27)}/27 tổ hợp | Phân bố nhóm: {dt27['segment'].value_counts().to_dict()}")

    # 2. Tính RFM và ước lượng cho 2 giai đoạn
    print("[3/4] Đang tính RFM và ước lượng tham số cho Obs1 (Ước lượng) & Obs2 (Kiểm tra) ...")
    t_rfm = time.perf_counter()
    rfm1, meta1 = compute_rfm_period(df, config.OBS1_START, config.T0_1, config.EST_DAYS)
    rfm2, meta2 = compute_rfm_period(df, config.OBS2_START, config.T0_2, config.VAL_DAYS)
    rfm_seconds = time.perf_counter() - t_rfm

    sum1 = summarize_segments(rfm1, "est")
    sum2 = summarize_segments(rfm2, "val")
    seg_summary = sum1.merge(sum2, on="segment", how="inner")
    seg_summary["q_abs_diff"] = (seg_summary["q_val"] - seg_summary["q_est"]).abs()
    seg_summary["q_diff"] = seg_summary["q_val"] - seg_summary["q_est"]
    seg_summary["v_diff_pct"] = (seg_summary["v_val"] - seg_summary["v_est"]) / seg_summary["v_est"] * 100

    # Kiểm chứng CH1 / H1
    mae_q = float(seg_summary["q_abs_diff"].mean())
    q1_map = dict(zip(seg_summary["segment"], seg_summary["q_est"]))
    q2_map = dict(zip(seg_summary["segment"], seg_summary["q_val"]))
    concordant, total_pairs, pair_details = count_concordant_pairs(q1_map, q2_map)

    rank_est = seg_summary.sort_values("q_est", ascending=False)["segment"].tolist()
    rank_val = seg_summary.sort_values("q_val", ascending=False)["segment"].tolist()
    most_stable = seg_summary.loc[seg_summary["q_abs_diff"].idxmin(), "segment"]
    most_changed = seg_summary.loc[seg_summary["q_abs_diff"].idxmax(), "segment"]

    # Độ rộng CI 95% của q_s
    seg_summary["ci95_width_est"] = seg_summary["ci95_high_est"] - seg_summary["ci95_low_est"]
    widest_ci_seg = seg_summary.loc[seg_summary["ci95_width_est"].idxmax(), "segment"]

    ch1_h1 = {
        "mae_q": round(mae_q, 6),
        "mae_q_pct_points": round(mae_q * 100, 2),
        "concordant_pairs": concordant,
        "total_pairs": total_pairs,
        "exact_order_preserved": bool(rank_est == rank_val),
        "rank_est": rank_est,
        "rank_val": rank_val,
        "most_stable_segment": most_stable,
        "most_changed_segment": most_changed,
        "widest_ci95_segment_est": widest_ci_seg,
        "h1_supported": bool(concordant == total_pairs),
        "pair_details": pair_details,
        "meta_obs1_est": meta1,
        "meta_obs2_val": meta2,
        "runtime_rfm_seconds": round(rfm_seconds, 2),
        "runtime_total_seconds": round(time.perf_counter() - t0_all, 2),
        "rss_memory_mb": round(proc.memory_info().rss / (1024 * 1024), 2),
    }

    # 3. Lưu toàn bộ đầu ra
    print("[4/4] Đang lưu kết quả Giai đoạn 3 ...")
    rfm1.to_csv(config.OUTPUTS_DIR / "rfm_customers_obs1.csv", index=False, encoding="utf-8-sig")
    rfm2.to_csv(config.OUTPUTS_DIR / "rfm_customers_obs2.csv", index=False, encoding="utf-8-sig")
    seg_summary.to_csv(config.OUTPUTS_DIR / "rfm_segment_summary.csv", index=False, encoding="utf-8-sig")
    with open(config.OUTPUTS_DIR / "ch1_h1_results.json", "w", encoding="utf-8") as f:
        json.dump(ch1_h1, f, ensure_ascii=False, indent=2)

    # Báo cáo Markdown tóm tắt
    md = [
        "# Tóm tắt kết quả Giai đoạn 3: Phân khúc RFM & kiểm chứng CH1/H1",
        "",
        f"- **Thời gian tính RFM:** {ch1_h1['runtime_rfm_seconds']}s | **Tổng thời gian:** {ch1_h1['runtime_total_seconds']}s | **RAM (RSS):** {ch1_h1['rss_memory_mb']} MB",
        f"- **Obs1 (`{config.OBS1_START}` → `{config.T0_1}`):** **{meta1['customers_f_ge_1']:,}** khách (`F>=1`; loại `{meta1['customers_only_cancel_excluded']}` khách chỉ có đơn hủy; `q33(F)={meta1['f_q33']}`, `q67(F)={meta1['f_q67']}`, `q33(M)={meta1['m_q33']:,.2f}`, `q67(M)={meta1['m_q67']:,.2f}`).",
        f"- **Est 90d (`{config.T0_1}` → `{meta1['fut_end']}`):** DT ròng toàn bộ = **{meta1['total_fut_net_rev_all_customers']:,.2f} GBP** | AOV (Obs1) = **{meta1['avg_order_value_obs']:,.2f} GBP** | AOV (Est) = **{meta1['avg_order_value_fut']:,.2f} GBP**.",
        f"- **Obs2 (`{config.OBS2_START}` → `{config.T0_2}`):** **{meta2['customers_f_ge_1']:,}** khách (`F>=1`; loại `{meta2['customers_only_cancel_excluded']}` khách chỉ có đơn hủy; `q33(F)={meta2['f_q33']}`, `q67(F)={meta2['f_q67']}`, `q33(M)={meta2['m_q33']:,.2f}`, `q67(M)={meta2['m_q67']:,.2f}`).",
        f"- **Val 90d (`{config.T0_2}` → `{meta2['fut_end']}`):** DT ròng toàn bộ = **{meta2['total_fut_net_rev_all_customers']:,.2f} GBP** | AOV (Obs2) = **{meta2['avg_order_value_obs']:,.2f} GBP** | AOV (Val) = **{meta2['avg_order_value_fut']:,.2f} GBP**.",
        "",
        "## Bảng tổng hợp 5 nhóm (chuẩn bị cho Bảng `nhom`)",
        "",
        "| Nhóm | n_est | % KH est | % DT est | q_est | CI 95% est | v_est (GBP) | n_val | q_val | v_val (GBP) | |Δq| |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, row in seg_summary.iterrows():
        md.append(
            f"| {row['segment']} | {int(row['n_est']):,} | {row['cust_share_est_pct']:.2f}% | {row['rev_share_est_pct']:.2f}% | "
            f"{row['q_est']:.4f} | [{row['ci95_low_est']:.3f}, {row['ci95_high_est']:.3f}] | {row['v_est']:,.2f} | "
            f"{int(row['n_val']):,} | {row['q_val']:.4f} | {row['v_val']:,.2f} | {row['q_abs_diff']:.4f} |"
        )
    md.extend([
        "",
        "## Kiểm chứng CH1 & H1",
        f"- **MAE của $q_s$:** **{mae_q:.4f}** ({mae_q * 100:.2f} điểm phần trăm).",
        f"- **Số cặp nhóm giữ nguyên thứ tự theo $q_s$:** **{concordant} / {total_pairs}** cặp.",
        f"- **Thứ tự giảm dần `q_est`:** {' > '.join(rank_est)}",
        f"- **Thứ tự giảm dần `q_val`:** {' > '.join(rank_val)}",
        f"- **Nhóm ổn định nhất:** {most_stable} | **Nhóm thay đổi nhiều nhất:** {most_changed}",
        f"- **Nhóm có khoảng tin cậy 95% của $q_s$ rộng nhất (Est):** {widest_ci_seg}",
        f"- **Kết luận H1:** {'Ủng hộ' if ch1_h1['h1_supported'] else 'Không ủng hộ hoàn toàn (xem số cặp)'}",
    ])
    (config.OUTPUTS_DIR / "rfm_summary.md").write_text("\n".join(md), encoding="utf-8")

    # In tóm tắt ra màn hình
    print("\n=== BẢNG 5 NHÓM RFM (EST vs VAL) ===")
    show_cols = ["segment", "n_est", "cust_share_est_pct", "rev_share_est_pct", "q_est", "q_val", "v_est", "v_val", "q_abs_diff"]
    print(seg_summary[show_cols].round(4).to_string(index=False))
    print(f"\nMAE(q_s) = {mae_q:.4f} | Cặp giữ thứ tự = {concordant}/{total_pairs} | H1 = {'ỦNG HỘ' if ch1_h1['h1_supported'] else 'BÁC BỎ (xem chi tiết)'}")
    print(f"Thứ tự q_est: {' > '.join(rank_est)}")
    print(f"Thứ tự q_val: {' > '.join(rank_val)}")
    print(f"Nhóm ổn định nhất: {most_stable} | Thay đổi nhiều nhất: {most_changed} | CI rộng nhất: {widest_ci_seg}")


if __name__ == "__main__":
    main()
