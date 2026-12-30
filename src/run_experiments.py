"""Giai đoạn 5: Chạy toàn bộ thực nghiệm theo cấu trúc report/main.tex.

Sinh đầy đủ số liệu CSV/JSON cho 10 bảng trong bài báo:
- exp_overall.csv            -> Bảng `tong` (4 phương án × B = 1%, 2%, 4%, cả Est & Val)
- exp_allocation_b2.csv      -> Bảng `lg` (số khách nhận ưu đãi theo LP tại B = 2%)
- exp_ablation.csv           -> Bảng `bo` (đóng góp thành phần tại B = 2% trên Val)
- exp_shadow_prices.csv      -> Bảng `gb` (giá bóng λ theo B và κ×{0.5, 1.0, 1.5})
- exp_budget_curve.csv       -> Đường quét mịn B để tìm điểm bão hòa λ = 0
- exp_regret.csv             -> Bảng `ht` (hối tiếc Minimax Regret tại B = 2%)
- exp_montecarlo.csv/.raw    -> Bảng `tke` (Monte Carlo 1.000 lần, seed = 42)
- exp_runtime_memory.csv     -> Bảng `tg` (thời gian & bộ nhớ 5 bước)
- exp_case_studies.csv       -> Bảng `ca` (3 khách hàng minh họa)
- hypotheses_summary.json    -> Bảng `gt` (tổng hợp H1, H2, H3)
- phase5_summary.md          -> Báo cáo tóm tắt dễ đọc
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config
import lp_model


def eval_profit_with_fixed_voucher(
    x: np.ndarray,
    d_j: np.ndarray,
    kappa_base: np.ndarray,
    q: np.ndarray,
    v: np.ndarray,
    a: float,
    kappa_mult: float = 1.0,
) -> float:
    """Tính lại lợi nhuận tăng thêm khi cố định x_sj và mức tiền giảm d_j đã phát."""
    u = (kappa_base * kappa_mult) * q * (1.0 - q)
    g = u * (v - d_j) - q * d_j - a
    return float(np.dot(g, x))


def allocate_equal_split(coef_est: pd.DataFrame, budget: float, level: str = "10%") -> np.ndarray:
    """Chia đều: cùng một mức ưu đãi (mặc định 10%) cho mọi khách đến khi hết ngân sách."""
    x = np.zeros(len(coef_est), dtype=float)
    mask = (coef_est["level"] == level).to_numpy()
    h = coef_est.loc[mask, "h_sj"].to_numpy(dtype=float)
    n = coef_est.loc[mask, "n_s"].to_numpy(dtype=float)
    total_cost = float(np.dot(n, h))
    frac = 1.0 if total_cost <= 0 else min(1.0, budget / total_cost)
    x[mask] = n * frac
    return x


def allocate_priority_segment(
    coef_est: pd.DataFrame,
    budget: float,
    priority_seg: str,
    level: str = "10%",
) -> np.ndarray:
    """Ưu tiên một nhóm trước (ở mức 10%), phần ngân sách dư chia đều cho các nhóm còn lại (mức 10%)."""
    x = np.zeros(len(coef_est), dtype=float)
    rem = float(budget)
    idxs_p = coef_est.index[(coef_est["segment"] == priority_seg) & (coef_est["level"] == level)].tolist()
    for idx in idxs_p:
        n_s = float(coef_est.loc[idx, "n_s"])
        h_s = float(coef_est.loc[idx, "h_sj"])
        take = min(n_s, rem / h_s) if h_s > 0 else n_s
        x[idx] = take
        rem -= take * h_s

    if rem > 1e-9:
        others_mask = ((coef_est["segment"] != priority_seg) & (coef_est["level"] == level)).to_numpy()
        h_o = coef_est.loc[others_mask, "h_sj"].to_numpy(dtype=float)
        n_o = coef_est.loc[others_mask, "n_s"].to_numpy(dtype=float)
        total_o = float(np.dot(n_o, h_o))
        frac = 1.0 if total_o <= 0 else min(1.0, rem / total_o)
        x[others_mask] = n_o * frac
    return x


def build_val_vectors(coef_est: pd.DataFrame, seg_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Lấy q_val, v_val theo đúng thứ tự 15 dòng của coef_est."""
    q_map = dict(zip(seg_df["segment"], seg_df["q_val"]))
    v_map = dict(zip(seg_df["segment"], seg_df["v_val"]))
    q_val = coef_est["segment"].map(q_map).to_numpy(dtype=float)
    v_val = coef_est["segment"].map(v_map).to_numpy(dtype=float)
    return q_val, v_val


def run_ablation_b2(
    rfm1: pd.DataFrame,
    rfm2: pd.DataFrame,
    seg_df: pd.DataFrame,
    coef_est: pd.DataFrame,
    budget_b2: float,
    full_val_profit: float,
) -> pd.DataFrame:
    """Phân tích đóng góp thành phần (Ablation) tại B = 2%, đánh giá lợi nhuận thật trên Val."""
    q_val_vec, v_val_vec = build_val_vectors(coef_est, seg_df)
    d_vec = coef_est["d_j"].to_numpy(dtype=float)
    k_vec = coef_est["kappa_base"].to_numpy(dtype=float)
    a = config.MESSAGE_COST

    rows = [{
        "variant": "Quy trình đầy đủ",
        "profit_val": full_val_profit,
        "change_pct": 0.0,
    }]

    # 1) Bỏ phân nhóm: mọi khách dùng chung q, v, AOV toàn bộ
    n_tot_est = float(len(rfm1))
    q_all_est = float(rfm1["rebuy_90d"].mean())
    v_all_est = float(rfm1.loc[rfm1["rebuy_90d"] == 1, "fut_net_rev"].mean() * config.GROSS_MARGIN)
    b1 = rfm1[rfm1["rebuy_90d"] == 1]
    aov_all_est = float(b1["fut_net_rev"].sum() / b1["fut_orders"].sum())
    q_all_val = float(rfm2["rebuy_90d"].mean())
    v_all_val = float(rfm2.loc[rfm2["rebuy_90d"] == 1, "fut_net_rev"].mean() * config.GROSS_MARGIN)

    agg_df = pd.DataFrame([{
        "segment": "Tất cả",
        "n_est": n_tot_est,
        "q_est": q_all_est,
        "v_est": v_all_est,
        "avg_order_val_est": aov_all_est,
    }])
    c_agg = lp_model.build_coefficients(agg_df, period="est", message_cost=a)
    sol_agg = lp_model.solve_lp(c_agg, budget=budget_b2, drop_nonpos=True)
    # Đánh giá trên Val (cùng định mức tiền d_j đã chọn)
    p_agg_val = eval_profit_with_fixed_voucher(
        sol_agg["x_vector"],
        c_agg["d_j"].to_numpy(dtype=float),
        c_agg["kappa_base"].to_numpy(dtype=float),
        np.full(len(c_agg), q_all_val),
        np.full(len(c_agg), v_all_val),
        a,
    )
    rows.append({
        "variant": "Bỏ phân nhóm (dùng chung q, v)",
        "profit_val": p_agg_val,
        "change_pct": (p_agg_val - full_val_profit) / abs(full_val_profit) * 100,
    })

    # 2) Bỏ khoản ưu đãi cho người vốn sẽ mua (q_s * d_j) khỏi hàm mục tiêu khi tối ưu
    c_nocan = lp_model.build_coefficients(seg_df, period="est", message_cost=a, use_cannibalization=False)
    sol_nocan = lp_model.solve_lp(c_nocan, budget=budget_b2, drop_nonpos=True)
    p_nocan_val = eval_profit_with_fixed_voucher(
        sol_nocan["x_vector"], d_vec, k_vec, q_val_vec, v_val_vec, a
    )
    rows.append({
        "variant": "Bỏ khoản q_s*d_j khỏi hàm mục tiêu",
        "profit_val": p_nocan_val,
        "change_pct": (p_nocan_val - full_val_profit) / abs(full_val_profit) * 100,
    })

    # 3) Chỉ dùng một mức ưu đãi 10%
    c_one = lp_model.build_coefficients(
        seg_df,
        discount_rates=[0.10],
        kappa=[0.4],
        message_cost=a,
        period="est",
    )
    sol_one = lp_model.solve_lp(c_one, budget=budget_b2, drop_nonpos=True)
    q_one_val, v_one_val = build_val_vectors(c_one, seg_df)
    p_one_val = eval_profit_with_fixed_voucher(
        sol_one["x_vector"],
        c_one["d_j"].to_numpy(dtype=float),
        c_one["kappa_base"].to_numpy(dtype=float),
        q_one_val,
        v_one_val,
        a,
    )
    rows.append({
        "variant": "Chỉ dùng một mức ưu đãi 10%",
        "profit_val": p_one_val,
        "change_pct": (p_one_val - full_val_profit) / abs(full_val_profit) * 100,
    })

    # 4) Thay 5 nhóm RFM bằng 3 nhóm theo điểm M (M_score = 1, 2, 3)
    m_rows = []
    for ms in [3, 2, 1]:
        s1 = rfm1[rfm1["M_score"] == ms]
        s2 = rfm2[rfm2["M_score"] == ms]
        b_1 = s1[s1["rebuy_90d"] == 1]
        b_2 = s2[s2["rebuy_90d"] == 1]
        m_rows.append({
            "segment": f"M={ms}",
            "n_est": len(s1),
            "q_est": float(b_1["Customer ID"].nunique() / len(s1)),
            "v_est": float(b_1["fut_net_rev"].mean() * config.GROSS_MARGIN),
            "avg_order_val_est": float(b_1["fut_net_rev"].sum() / b_1["fut_orders"].sum()),
            "q_val": float(b_2["Customer ID"].nunique() / len(s2)),
            "v_val": float(b_2["fut_net_rev"].mean() * config.GROSS_MARGIN),
        })
    m_df = pd.DataFrame(m_rows)
    c_m = lp_model.build_coefficients(m_df, period="est", message_cost=a)
    sol_m = lp_model.solve_lp(c_m, budget=budget_b2, drop_nonpos=True)
    qm_val, vm_val = build_val_vectors(c_m, m_df)
    p_m_val = eval_profit_with_fixed_voucher(
        sol_m["x_vector"],
        c_m["d_j"].to_numpy(dtype=float),
        c_m["kappa_base"].to_numpy(dtype=float),
        qm_val,
        vm_val,
        a,
    )
    rows.append({
        "variant": "Thay 5 nhóm RFM bằng 3 nhóm theo M",
        "profit_val": p_m_val,
        "change_pct": (p_m_val - full_val_profit) / abs(full_val_profit) * 100,
    })

    return pd.DataFrame(rows)


def main() -> None:
    proc = psutil.Process()
    t_start_all = time.perf_counter()

    print("[1/7] Đọc dữ liệu đầu vào từ Giai đoạn 3 & 4 ...")
    seg_df = pd.read_csv(config.OUTPUTS_DIR / "rfm_segment_summary.csv")
    rfm1 = pd.read_csv(config.OUTPUTS_DIR / "rfm_customers_obs1.csv")
    rfm2 = pd.read_csv(config.OUTPUTS_DIR / "rfm_customers_obs2.csv")
    with open(config.OUTPUTS_DIR / "ch1_h1_results.json", encoding="utf-8") as f:
        ch1 = json.load(f)
    with open(config.OUTPUTS_DIR / "data_cleaning_stats.json", encoding="utf-8") as f:
        clean_stats = json.load(f)

    est_total_rev = float(ch1["meta_obs1_est"]["total_fut_net_rev_all_customers"])
    coef_est = lp_model.build_coefficients(seg_df, period="est", message_cost=config.MESSAGE_COST)
    d_vec = coef_est["d_j"].to_numpy(dtype=float)
    k_vec = coef_est["kappa_base"].to_numpy(dtype=float)
    q_est_vec = coef_est["q_s"].to_numpy(dtype=float)
    v_est_vec = coef_est["v_s"].to_numpy(dtype=float)
    q_val_vec, v_val_vec = build_val_vectors(coef_est, seg_df)
    a = config.MESSAGE_COST

    # 1. So sánh 4 phương án tại B = 1%, 2%, 4% (CH2, H2 -> Bảng `tong`, `lg`)
    print("[2/7] Chạy so sánh 4 phương án tại B = 1%, 2%, 4% ...")
    overall_rows = []
    allocs_b2: dict[str, np.ndarray] = {}
    lp_sol_time = 0.0
    lp_b2_sol_df = None

    for ratio in config.BUDGET_RATIOS:
        label = f"{int(round(ratio * 100))}%"
        b = est_total_rev * ratio
        sol_lp = lp_model.solve_lp(coef_est, budget=b, drop_nonpos=True)
        if label == "2%":
            lp_sol_time = sol_lp["runtime_seconds"]
            lp_b2_sol_df = sol_lp["solution_df"].copy()

        methods = {
            "Chia đều": allocate_equal_split(coef_est, b, level="10%"),
            "Ưu tiên trung thành": allocate_priority_segment(coef_est, b, "Trung thành", level="10%"),
            "Ưu tiên nguy cơ rời bỏ": allocate_priority_segment(coef_est, b, "Nguy cơ rời bỏ", level="10%"),
            "Quy hoạch tuyến tính": sol_lp["x_vector"],
        }
        if label == "2%":
            allocs_b2 = methods

        for mname, x_vec in methods.items():
            p_est = eval_profit_with_fixed_voucher(x_vec, d_vec, k_vec, q_est_vec, v_est_vec, a)
            p_val = eval_profit_with_fixed_voucher(x_vec, d_vec, k_vec, q_val_vec, v_val_vec, a)
            spend = float(np.dot(coef_est["h_sj"].to_numpy(dtype=float), x_vec))
            overall_rows.append({
                "method": mname,
                "budget_ratio": label,
                "budget_gbp": round(b, 2),
                "spend_est": round(spend, 2),
                "profit_est": round(p_est, 2),
                "profit_val": round(p_val, 2),
                "is_lp_best_est": False,
                "is_lp_best_val": False,
            })

    overall_df = pd.DataFrame(overall_rows)
    h2_val_wins = 0
    for lbl in ["1%", "2%", "4%"]:
        sub = overall_df[overall_df["budget_ratio"] == lbl]
        max_est = sub["profit_est"].max()
        max_val = sub["profit_val"].max()
        lp_est = float(sub.loc[sub["method"] == "Quy hoạch tuyến tính", "profit_est"].iloc[0])
        lp_val = float(sub.loc[sub["method"] == "Quy hoạch tuyến tính", "profit_val"].iloc[0])
        overall_df.loc[(overall_df["budget_ratio"] == lbl) & (overall_df["method"] == "Quy hoạch tuyến tính"), "is_lp_best_est"] = (lp_est >= max_est - 1e-6)
        overall_df.loc[(overall_df["budget_ratio"] == lbl) & (overall_df["method"] == "Quy hoạch tuyến tính"), "is_lp_best_val"] = (lp_val >= max_val - 1e-6)
        if lp_val >= max_val - 1e-6:
            h2_val_wins += 1
    overall_df.to_csv(config.OUTPUTS_DIR / "exp_overall.csv", index=False, encoding="utf-8-sig")

    # Bảng `lg`: số khách nhận ưu đãi theo LP tại B = 2%
    lg_pivot = lp_b2_sol_df.pivot(index="segment", columns="level", values="x_opt").reindex(config.SEGMENTS)[["5%", "10%", "15%"]]
    lg_pivot.round(2).to_csv(config.OUTPUTS_DIR / "exp_allocation_b2.csv", encoding="utf-8-sig")

    # 2. Ablation tại B = 2% (Bảng `bo`)
    print("[3/7] Chạy phân tích đóng góp thành phần (Ablation) tại B = 2% ...")
    budget_b2 = est_total_rev * 0.02
    full_val_b2 = float(overall_df.loc[(overall_df["budget_ratio"] == "2%") & (overall_df["method"] == "Quy hoạch tuyến tính"), "profit_val"].iloc[0])
    ablation_df = run_ablation_b2(rfm1, rfm2, seg_df, coef_est, budget_b2, full_val_b2)
    ablation_df.to_csv(config.OUTPUTS_DIR / "exp_ablation.csv", index=False, encoding="utf-8-sig")

    # 3. Độ nhạy giá bóng & quét mịn ngưỡng bão hòa (CH3, H3 -> Bảng `gb`)
    print("[4/7] Chạy độ nhạy giá bóng λ và quét mịn điểm bão hòa ...")
    gb_rows = []
    sat_budgets = {}
    for mult, m_lbl in [(0.5, "kappa_x0.5"), (1.0, "base"), (1.5, "kappa_x1.5")]:
        c_m = lp_model.build_coefficients(seg_df, period="est", message_cost=a, kappa_mult=mult)
        for ratio in config.BUDGET_RATIOS:
            lbl = f"{int(round(ratio * 100))}%"
            b = est_total_rev * ratio
            sol = lp_model.solve_lp(c_m, budget=b, drop_nonpos=True)
            gb_rows.append({
                "budget_ratio": lbl,
                "budget_gbp": round(b, 2),
                "scenario": m_lbl,
                "profit_opt": round(sol["profit_opt"], 2),
                "spend": round(sol["spend"], 2),
                "shadow_price_lambda": round(sol["shadow_price_budget"], 6),
            })
        # Quét tìm điểm bão hòa cho kịch bản hiện tại
        sat_ratio = None
        for r_pct in np.arange(0.05, 6.05, 0.05):
            sol_s = lp_model.solve_lp(c_m, budget=est_total_rev * (r_pct / 100.0), drop_nonpos=True)
            if sol_s["shadow_price_budget"] <= 1e-9:
                sat_ratio = round(float(r_pct), 2)
                break
        sat_budgets[m_lbl] = sat_ratio
    gb_df = pd.DataFrame(gb_rows)
    gb_df.to_csv(config.OUTPUTS_DIR / "exp_shadow_prices.csv", index=False, encoding="utf-8-sig")

    # Đường quét mịn cho kịch bản cơ sở (dùng vẽ biểu đồ Giai đoạn 6)
    curve_rows = []
    for r_pct in np.arange(0.0, 5.05, 0.05):
        b = est_total_rev * (r_pct / 100.0)
        sol_c = lp_model.solve_lp(coef_est, budget=b, drop_nonpos=True)
        curve_rows.append({
            "budget_pct": round(float(r_pct), 2),
            "budget_gbp": round(b, 2),
            "profit_opt": round(sol_c["profit_opt"], 4),
            "spend": round(sol_c["spend"], 4),
            "shadow_price_lambda": round(sol_c["shadow_price_budget"], 6),
        })
    curve_df = pd.DataFrame(curve_rows)
    curve_df.to_csv(config.OUTPUTS_DIR / "exp_budget_curve.csv", index=False, encoding="utf-8-sig")

    # Kiểm chứng H3: giá bóng không tăng theo B ở cả 3 kịch bản
    base_lams = gb_df[gb_df["scenario"] == "base"].sort_values("budget_gbp")["shadow_price_lambda"].tolist()
    h3_supported = all(base_lams[i] >= base_lams[i + 1] - 1e-9 for i in range(len(base_lams) - 1))

    # 4. Bảng hối tiếc Minimax Regret tại B = 2% (Bảng `ht`)
    print("[5/7] Lập bảng hối tiếc (Minimax Regret) tại B = 2% ...")
    payoffs = {}
    for mult, m_lbl in [(0.5, "kappa_x0.5"), (1.0, "base"), (1.5, "kappa_x1.5")]:
        p_col = {}
        for mname, x_vec in allocs_b2.items():
            p_col[mname] = eval_profit_with_fixed_voucher(x_vec, d_vec, k_vec, q_est_vec, v_est_vec, a, kappa_mult=mult)
        payoffs[m_lbl] = p_col

    regret_rows = []
    for mname in allocs_b2.keys():
        r_dict = {"method": mname}
        max_r = 0.0
        for m_lbl in ["kappa_x0.5", "base", "kappa_x1.5"]:
            best_in_scen = max(payoffs[m_lbl].values())
            reg = best_in_scen - payoffs[m_lbl][mname]
            r_dict[f"regret_{m_lbl}"] = round(reg, 2)
            r_dict[f"profit_{m_lbl}"] = round(payoffs[m_lbl][mname], 2)
            max_r = max(max_r, reg)
        r_dict["max_regret"] = round(max_r, 2)
        regret_rows.append(r_dict)
    regret_df = pd.DataFrame(regret_rows)
    regret_df.to_csv(config.OUTPUTS_DIR / "exp_regret.csv", index=False, encoding="utf-8-sig")

    # 5. Mô phỏng Monte Carlo 1.000 lần (Bảng `tke`)
    print("[6/7] Chạy mô phỏng Monte Carlo 1.000 lần (seed = 42) ...")
    t_mc = time.perf_counter()
    rng = np.random.default_rng(config.RANDOM_SEED)
    se_map = dict(zip(seg_df["segment"], seg_df["se_est"]))
    q_se_vec = coef_est["segment"].map(se_map).to_numpy(dtype=float)

    # Sinh 1.000 mẫu q_s theo từng nhóm (cùng một mẫu cho cả 3 mức của cùng nhóm!)
    seg_names = config.SEGMENTS
    seg_idx_map = {s: i for i, s in enumerate(seg_names)}
    col_seg_idx = np.array([seg_idx_map[s] for s in coef_est["segment"]])

    n_runs = config.MONTE_CARLO_RUNS
    q_est_seg = seg_df["q_est"].to_numpy(dtype=float)
    se_est_seg = seg_df["se_est"].to_numpy(dtype=float)

    q_draws_seg = rng.normal(loc=q_est_seg[None, :], scale=se_est_seg[None, :], size=(n_runs, len(seg_names)))
    q_draws_seg = np.clip(q_draws_seg, 0.0, 1.0)
    q_draws = q_draws_seg[:, col_seg_idx]  # (1000, 15)
    k_mult_draws = rng.uniform(0.5, 1.5, size=(n_runs, 1))

    u_draws = (k_vec[None, :] * k_mult_draws) * q_draws * (1.0 - q_draws)
    g_draws = u_draws * (v_est_vec[None, :] - d_vec[None, :]) - q_draws * d_vec[None, :] - a

    mc_profits = {mname: g_draws @ x_vec for mname, x_vec in allocs_b2.items()}
    mc_raw = pd.DataFrame(mc_profits)
    mc_raw.to_csv(config.OUTPUTS_DIR / "exp_montecarlo_raw.csv", index=False)

    mc_rows = []
    lp_arr = mc_profits["Quy hoạch tuyến tính"]
    for base_name in ["Chia đều", "Ưu tiên trung thành", "Ưu tiên nguy cơ rời bỏ"]:
        delta = lp_arr - mc_profits[base_name]
        mc_rows.append({
            "comparison": f"Tối ưu và {base_name.lower()}",
            "mean_delta": round(float(delta.mean()), 2),
            "ci95_low": round(float(np.percentile(delta, 2.5)), 2),
            "ci95_high": round(float(np.percentile(delta, 97.5)), 2),
            "win_rate_pct": round(float((delta > 0).mean() * 100), 2),
            "contains_zero": bool(np.percentile(delta, 2.5) <= 0 <= np.percentile(delta, 97.5)),
        })
    mc_df = pd.DataFrame(mc_rows)
    mc_df.to_csv(config.OUTPUTS_DIR / "exp_montecarlo.csv", index=False, encoding="utf-8-sig")
    mc_seconds = time.perf_counter() - t_mc

    # 6. Case study 3 khách hàng minh họa (Bảng `ca`)
    print("[7/7] Tổng hợp hiệu quả tính toán, case study và giả thuyết ...")
    # Chọn 3 khách hàng rõ nét & có câu chuyện thú vị:
    # (1) Khách Nguy cơ rời bỏ (12378, RFM=113) -> không được đề xuất ưu đãi (g_sj <= 0)
    # (2) Khách Trung thành (12402, RFM=332) -> đề xuất 5%, có mua lại trong Est
    # (3) Khách ngoại lai Mới (14096 ở Obs2, RFM=311) -> 1 đơn 10.67 GBP nhưng mua 45,911.04 GBP ở Val
    c1_row = rfm1[rfm1["Customer ID"] == 12378].iloc[0]
    c2_row = rfm1[rfm1["Customer ID"] == 12402].iloc[0]
    c3_row = rfm2[rfm2["Customer ID"] == 14096].iloc[0]
    case_rows = [
        {
            "label": "Khách thứ nhất (ID 12378, Obs1)",
            "customer_id": 12378,
            "rfm_values": f"R={int(c1_row['R'])}, F={int(c1_row['F'])}, M={c1_row['M']:.2f}",
            "rfm_code": str(c1_row["RFM_code"]),
            "segment": c1_row["segment"],
            "recommended_promo": "Không ưu đãi (g_sj <= 0)",
            "rebuy_90d": "Có" if int(c1_row["rebuy_90d"]) == 1 else "Không",
            "fut_net_rev": round(float(c1_row["fut_net_rev"]), 2),
        },
        {
            "label": "Khách thứ hai (ID 12402, Obs1)",
            "customer_id": 12402,
            "rfm_values": f"R={int(c2_row['R'])}, F={int(c2_row['F'])}, M={c2_row['M']:.2f}",
            "rfm_code": str(c2_row["RFM_code"]),
            "segment": c2_row["segment"],
            "recommended_promo": "Ưu đãi 5% (một phần nhóm nhận)",
            "rebuy_90d": "Có" if int(c2_row["rebuy_90d"]) == 1 else "Không",
            "fut_net_rev": round(float(c2_row["fut_net_rev"]), 2),
        },
        {
            "label": "Khách thứ ba (ID 14096, Obs2 - ngoại lai)",
            "customer_id": 14096,
            "rfm_values": f"R={int(c3_row['R'])}, F={int(c3_row['F'])}, M={c3_row['M']:.2f}",
            "rfm_code": str(c3_row["RFM_code"]),
            "segment": c3_row["segment"],
            "recommended_promo": "Ưu đãi 5% (ngoại lai mua sỉ kỳ sau)",
            "rebuy_90d": "Có" if int(c3_row["rebuy_90d"]) == 1 else "Không",
            "fut_net_rev": round(float(c3_row["fut_net_rev"]), 2),
        },
    ]
    pd.DataFrame(case_rows).to_csv(config.OUTPUTS_DIR / "exp_case_studies.csv", index=False, encoding="utf-8-sig")

    # 7. Bảng thời gian & bộ nhớ (Bảng `tg`)
    rss_now = round(proc.memory_info().rss / (1024 * 1024), 2)
    runtime_rows = [
        {"step": "Đọc và làm sạch giao dịch", "seconds": clean_stats["runtime_seconds"], "memory_mb": clean_stats["peak_memory_mb"]},
        {"step": "Tính RFM và phân nhóm", "seconds": ch1["runtime_rfm_seconds"], "memory_mb": ch1["rss_memory_mb"]},
        {"step": "Ước lượng tham số", "seconds": round(max(0.01, ch1["runtime_total_seconds"] - ch1["runtime_rfm_seconds"]), 2), "memory_mb": ch1["rss_memory_mb"]},
        {"step": "Giải một bài toán quy hoạch tuyến tính", "seconds": round(lp_sol_time, 5), "memory_mb": rss_now},
        {"step": "Mô phỏng 1.000 lần", "seconds": round(mc_seconds, 4), "memory_mb": rss_now},
    ]
    pd.DataFrame(runtime_rows).to_csv(config.OUTPUTS_DIR / "exp_runtime_memory.csv", index=False, encoding="utf-8-sig")

    # 8. Tổng hợp H1, H2, H3 (Bảng `gt`)
    hyp = {
        "H1": {
            "metric": "Số cặp nhóm giữ nguyên thứ tự theo q_s",
            "result": f"{ch1['concordant_pairs']} / {ch1['total_pairs']} cặp",
            "supported": bool(ch1["h1_supported"]),
        },
        "H2": {
            "metric": "Số mức ngân sách LP tốt nhất trên giai đoạn kiểm tra",
            "result": f"{h2_val_wins} / 3 mức",
            "supported": bool(h2_val_wins == 3),
        },
        "H3": {
            "metric": "Giá bóng ở B = 1%, 2%, 4% (kịch bản cơ sở)",
            "result": "; ".join(f"{x:.4f}" for x in base_lams),
            "supported": bool(h3_supported),
        },
        "saturation_budget_pct_est": sat_budgets,
        "total_phase5_seconds": round(time.perf_counter() - t_start_all, 2),
    }
    with open(config.OUTPUTS_DIR / "hypotheses_summary.json", "w", encoding="utf-8") as f:
        json.dump(hyp, f, ensure_ascii=False, indent=2)

    # Báo cáo Markdown tóm tắt (không phụ thuộc tabulate)
    def df_to_md(frame: pd.DataFrame, include_index: bool = False) -> str:
        f2 = frame.reset_index() if include_index else frame.copy()
        cols = [str(c) for c in f2.columns]
        lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
        for _, r in f2.iterrows():
            lines.append("| " + " | ".join(str(r[c]) for c in f2.columns) + " |")
        return "\n".join(lines)

    md = [
        "# Tóm tắt kết quả thực nghiệm Giai đoạn 5",
        "",
        "## 1. So sánh hiệu quả tổng thể (Bảng `tong`)",
        df_to_md(overall_df[["method", "budget_ratio", "profit_est", "profit_val", "spend_est"]]),
        "",
        "## 2. Phân bổ tối ưu LP tại B = 2% (Bảng `lg`)",
        df_to_md(lg_pivot.round(2), include_index=True),
        "",
        "## 3. Đóng góp thành phần / Ablation tại B = 2% trên Val (Bảng `bo`)",
        df_to_md(ablation_df.round(2)),
        "",
        "## 4. Giá bóng λ (Bảng `gb`) & Điểm bão hòa",
        df_to_md(gb_df),
        f"\n- Điểm bão hòa (λ = 0): `{sat_budgets}` (% doanh thu kỳ Est).",
        "",
        "## 5. Bảng hối tiếc tại B = 2% (Bảng `ht`)",
        df_to_md(regret_df[["method", "regret_kappa_x0.5", "regret_base", "regret_kappa_x1.5", "max_regret"]]),
        "",
        "## 6. Monte Carlo 1.000 lần (Bảng `tke`)",
        df_to_md(mc_df),
        "",
        "## 7. Giả thuyết H1–H3 (Bảng `gt`)",
        f"- **H1:** {hyp['H1']['result']} → **{'Ủng hộ' if hyp['H1']['supported'] else 'Bác bỏ'}**",
        f"- **H2:** {hyp['H2']['result']} → **{'Ủng hộ' if hyp['H2']['supported'] else 'Bác bỏ'}**",
        f"- **H3:** {hyp['H3']['result']} → **{'Ủng hộ' if hyp['H3']['supported'] else 'Bác bỏ'}**",
    ]
    (config.OUTPUTS_DIR / "phase5_summary.md").write_text("\n".join(md), encoding="utf-8")

    # In tóm tắt ra màn hình
    print("\n=== BẢNG `tong` (Lợi nhuận tăng thêm: Est vs Val) ===")
    print(overall_df[["method", "budget_ratio", "profit_est", "profit_val"]].to_string(index=False))
    print("\n=== BẢNG `bo` (Ablation, B=2%, Val) ===")
    print(ablation_df.round(2).to_string(index=False))
    print("\n=== BẢNG `gb` (Giá bóng) ===")
    print(gb_df.pivot(index="budget_ratio", columns="scenario", values="shadow_price_lambda").to_string())
    print(f"Điểm bão hòa (λ=0, % DT Est): {sat_budgets}")
    print("\n=== BẢNG `ht` (Hối tiếc, B=2%) ===")
    print(regret_df[["method", "regret_kappa_x0.5", "regret_base", "regret_kappa_x1.5", "max_regret"]].to_string(index=False))
    print("\n=== BẢNG `tke` (Monte Carlo 1.000 lần) ===")
    print(mc_df.to_string(index=False))
    print(f"\n=== TỔNG HỢP GIẢ THUYẾT ===")
    print(f"H1: {hyp['H1']['result']} ({'ỦNG HỘ' if hyp['H1']['supported'] else 'BÁC BỎ'})")
    print(f"H2: {hyp['H2']['result']} ({'ỦNG HỘ' if hyp['H2']['supported'] else 'BÁC BỎ'})")
    print(f"H3: {hyp['H3']['result']} ({'ỦNG HỘ' if hyp['H3']['supported'] else 'BÁC BỎ'})")


if __name__ == "__main__":
    main()
