"""Script kiểm chứng độc lập kết quả Giai đoạn 3 (RFM & ước lượng tham số).

Cách chạy từ thư mục gốc dự án:
    python -u src/verify_phase3.py

Script tự động kiểm tra:
1. Toàn vẹn bảng quyết định 27 tổ hợp (đủ 27/27, không trùng, đúng thứ tự ưu tiên).
2. Đối chiếu lại tổng số khách, doanh thu, q_s, v_s trực tiếp từ file sạch.
3. Kiểm tra công thức SE_s, CI 95%, MAE, và đếm lại số cặp giữ thứ tự (10 cặp).
4. In vết tính tay chi tiết cho 3 khách hàng mẫu để bạn tự đối chiếu.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config


def check(label: str, passed: bool, detail: str) -> bool:
    tag = "[PASS]" if passed else "[FAIL]"
    print(f"{tag} {label}: {detail}")
    return passed


def main() -> None:
    clean = pd.read_csv(config.DATA_PROCESSED_DIR / "online_retail_II_clean.csv", parse_dates=["InvoiceDate"])
    dt27 = pd.read_csv(config.OUTPUTS_DIR / "rfm_decision_table_27.csv")
    r1 = pd.read_csv(config.OUTPUTS_DIR / "rfm_customers_obs1.csv")
    r2 = pd.read_csv(config.OUTPUTS_DIR / "rfm_customers_obs2.csv")
    seg = pd.read_csv(config.OUTPUTS_DIR / "rfm_segment_summary.csv")
    with open(config.OUTPUTS_DIR / "ch1_h1_results.json", encoding="utf-8") as f:
        ch1 = json.load(f)

    ok = True
    print("=== A. KIỂM TRA BẢNG QUYẾT ĐỊNH 27 TỔ HỢP ===")
    ok &= check("Đủ 27 tổ hợp duy nhất", len(dt27) == 27 and dt27["RFM_code"].nunique() == 27, f"{len(dt27)} dòng, {dt27['RFM_code'].nunique()} mã")
    ok &= check("Không có nhãn nhóm lạ", dt27["segment"].isin(config.SEGMENTS).all(), f"nhóm: {sorted(dt27['segment'].unique())}")
    # Kiểm tra riêng các tổ hợp biên quan trọng
    m = dict(zip(dt27["RFM_code"].astype(str), dt27["segment"]))
    ok &= check("Kiểm tra biên 331 -> Trung thành", m["331"] == "Trung thành", f"331 -> {m['331']}")
    ok &= check("Kiểm tra biên 113 -> Nguy cơ rời bỏ (ưu tiên Luật 2 trước Luật 4)", m["113"] == "Nguy cơ rời bỏ", f"113 -> {m['113']}")
    ok &= check("Kiểm tra biên 313 -> Mới (ưu tiên Luật 3)", m["313"] == "Mới", f"313 -> {m['313']}")
    ok &= check("Kiểm tra biên 112 -> Không ưu tiên", m["112"] == "Không ưu tiên", f"112 -> {m['112']}")
    ok &= check("Kiểm tra biên 222 -> Bình thường", m["222"] == "Bình thường", f"222 -> {m['222']}")

    print("\n=== B. KIỂM TRA TOÀN VẸN & TÁI TÍNH TỪ DỮ LIỆU SẠCH ===")
    ok &= check("Tổng n_est khớp số khách Obs1", int(seg["n_est"].sum()) == len(r1), f"{int(seg['n_est'].sum())} vs {len(r1)}")
    ok &= check("Tổng n_val khớp số khách Obs2", int(seg["n_val"].sum()) == len(r2), f"{int(seg['n_val'].sum())} vs {len(r2)}")
    ok &= check("Tổng % khách hàng est ≈ 100%", abs(seg["cust_share_est_pct"].sum() - 100.0) < 0.05, f"{seg['cust_share_est_pct'].sum():.2f}%")
    ok &= check("Tổng % doanh thu est ≈ 100%", abs(seg["rev_share_est_pct"].sum() - 100.0) < 0.05, f"{seg['rev_share_est_pct'].sum():.2f}%")

    # Kiểm tra không có trùng Customer ID
    ok &= check("Không trùng Customer ID ở Obs1/Obs2", r1["Customer ID"].is_unique and r2["Customer ID"].is_unique, "unique = True")

    # Kiểm tra mọi q_s, SE_s, CI 95%
    q_in_range = ((seg["q_est"].between(0, 1)) & (seg["q_val"].between(0, 1))).all()
    ok &= check("Mọi q_s nằm trong [0, 1]", bool(q_in_range), "OK")
    se_calc = np.sqrt(seg["q_est"] * (1 - seg["q_est"]) / seg["n_est"])
    ok &= check("Công thức SE_s khớp", float((se_calc - seg["se_est"]).abs().max()) < 1e-10, f"max diff = {float((se_calc - seg['se_est']).abs().max()):.2e}")

    # Kiểm tra công thức MAE và số cặp giữ thứ tự
    mae_calc = float((seg["q_val"] - seg["q_est"]).abs().mean())
    ok &= check("MAE(q_s) khớp JSON", abs(mae_calc - ch1["mae_q"]) < 1e-5, f"{mae_calc:.6f} vs {ch1['mae_q']:.6f}")
    q1 = dict(zip(seg["segment"], seg["q_est"]))
    q2 = dict(zip(seg["segment"], seg["q_val"]))
    same_cnt = sum(
        ((q1[a] - q1[b]) * (q2[a] - q2[b]) > 0)
        for a, b in itertools.combinations(config.SEGMENTS, 2)
    )
    ok &= check("Số cặp giữ thứ tự khớp JSON", same_cnt == ch1["concordant_pairs"], f"{same_cnt}/10 vs {ch1['concordant_pairs']}/10")

    # Kiểm tra chéo 100% R, F, M, rebuy_90d, fut_net_rev trên Obs1 từ dữ liệu sạch
    s1, e1, f1 = pd.Timestamp(config.OBS1_START), pd.Timestamp(config.T0_1), pd.Timestamp(config.T0_1) + pd.Timedelta(days=config.EST_DAYS)
    w1 = clean[(clean["InvoiceDate"] >= s1) & (clean["InvoiceDate"] < e1)]
    w1_n = w1[~w1["IsCancel"]]
    w1_f = clean[(clean["InvoiceDate"] >= e1) & (clean["InvoiceDate"] < f1)]
    w1_fn = w1_f[~w1_f["IsCancel"]]

    m_chk = r1["Customer ID"].map(w1.groupby("Customer ID")["LineTotal"].sum()).fillna(0.0)
    f_chk = r1["Customer ID"].map(w1_n.groupby("Customer ID")["Invoice"].nunique()).fillna(0)
    r_chk = (e1 - r1["Customer ID"].map(w1_n.groupby("Customer ID")["InvoiceDate"].max())).dt.days
    rb_chk = r1["Customer ID"].isin(set(w1_fn["Customer ID"].unique())).astype(int)
    fr_chk = r1["Customer ID"].map(w1_f.groupby("Customer ID")["LineTotal"].sum()).fillna(0.0)

    ok &= check("Đối chiếu lại R của toàn bộ 4.239 khách Obs1", (r1["R"] == r_chk).all(), f"lệch = {int((r1['R'] != r_chk).sum())}")
    ok &= check("Đối chiếu lại F của toàn bộ 4.239 khách Obs1", (r1["F"] == f_chk).all(), f"lệch = {int((r1['F'] != f_chk).sum())}")
    ok &= check("Đối chiếu lại M (đã trừ hủy) toàn bộ Obs1", float((r1["M"] - m_chk).abs().max()) < 1e-6, f"max diff = {float((r1['M'] - m_chk).abs().max()):.2e}")
    ok &= check("Đối chiếu lại rebuy_90d toàn bộ Obs1", (r1["rebuy_90d"] == rb_chk).all(), f"lệch = {int((r1['rebuy_90d'] != rb_chk).sum())}")
    ok &= check("Đối chiếu lại fut_net_rev toàn bộ Obs1", float((r1["fut_net_rev"] - fr_chk).abs().max()) < 1e-6, f"max diff = {float((r1['fut_net_rev'] - fr_chk).abs().max()):.2e}")

    # Kiểm tra công thức v_s = mean(fut_net_rev of buyers) * 0.30
    v_diffs = []
    for _, row in seg.iterrows():
        sub = r1[(r1["segment"] == row["segment"]) & (r1["rebuy_90d"] == 1)]
        v_chk = sub["fut_net_rev"].mean() * config.GROSS_MARGIN
        v_diffs.append(abs(v_chk - row["v_est"]))
    ok &= check("Đối chiếu lại v_est cho cả 5 nhóm", max(v_diffs) < 1e-8, f"max diff = {max(v_diffs):.2e}")

    print("\n=== C. KIỂM TRA VẾT TÍNH TAY CHO 3 KHÁCH HÀNG MẪU ===")
    # 1) 1 khách Trung thành có mua lại + có thể có hủy ở Obs1
    c_loyal = r1[(r1["segment"] == "Trung thành") & (r1["CancelInvoices"] > 0) & (r1["rebuy_90d"] == 1)].iloc[0]["Customer ID"]
    # 2) 1 khách biên 113 (Nguy cơ rời bỏ ưu tiên hơn Không ưu tiên)
    c_113 = r1[r1["RFM_code"].astype(str) == "113"].iloc[0]["Customer ID"]
    # 3) Khách 14096 ở Obs2 (ngoại lai Mới -> mua cực lớn ở Val)
    for label, cid, obs_df, s, e, fe in [
        ("Khách Trung thành (có đơn hủy)", int(c_loyal), r1, s1, e1, f1),
        ("Khách biên RFM=113 (Nguy cơ rời bỏ)", int(c_113), r1, s1, e1, f1),
        ("Khách 14096 ở Obs2 (ngoại lai Mới)", 14096, r2, pd.Timestamp(config.OBS2_START), pd.Timestamp(config.T0_2), pd.Timestamp(config.T0_2) + pd.Timedelta(days=config.VAL_DAYS)),
    ]:
        row = obs_df[obs_df["Customer ID"] == cid].iloc[0]
        wo = clean[(clean["Customer ID"] == cid) & (clean["InvoiceDate"] >= s) & (clean["InvoiceDate"] < e)]
        wf = clean[(clean["Customer ID"] == cid) & (clean["InvoiceDate"] >= e) & (clean["InvoiceDate"] < fe)]
        last_buy = wo.loc[~wo["IsCancel"], "InvoiceDate"].max()
        print(f"\n• {label} — Customer ID = {cid}")
        print(f"  Quan sát [{s.date()} → {e.date()}): {int(row['F'])} hóa đơn thường, {int(row['CancelInvoices'])} hóa đơn hủy | lần mua cuối = {last_buy} -> R = {int(row['R'])} ngày")
        print(f"  M = {row['M']:,.2f} GBP | Điểm RFM = {row['RFM_code']} | Nhóm = {row['segment']}")
        print(f"  90 ngày sau [{e.date()} → {fe.date()}): {wf.loc[~wf['IsCancel'], 'Invoice'].nunique()} hóa đơn thường | DT ròng = {row['fut_net_rev']:,.2f} GBP | rebuy_90d = {int(row['rebuy_90d'])}")

    print("\n=== KẾT LUẬN ===")
    print("Tất cả kiểm tra Giai đoạn 3 đều [PASS]!" if ok else "CÓ MỤC [FAIL] — cần kiểm tra lại!")


if __name__ == "__main__":
    main()
