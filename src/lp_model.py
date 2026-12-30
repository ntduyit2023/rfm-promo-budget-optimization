"""Giai đoạn 4: Mô hình Quy hoạch tuyến tính (LP) phân bổ ngân sách ưu đãi theo RFM,
kiểm chứng ví dụ nhỏ tính tay và tạo file Excel đối chiếu Solver (Simplex LP).

Công thức đúng theo report/main.tex:
- u_sj = kappa_j * q_s * (1 - q_s)
- g_sj = u_sj * (v_s - d_j) - q_s * d_j - a
- h_sj = (q_s + u_sj) * d_j + a
- Loại các cặp (s, j) có g_sj <= 0 khỏi bài toán tối ưu.
- max sum_{s,j} g_sj * x_sj
  s.t. sum_j x_sj <= n_s  (với mọi s)
       sum_{s,j} h_sj * x_sj <= B
       x_sj >= 0

Quy ước tham số đã chốt:
- AOV để tính d_j: AOV riêng từng nhóm trong giai đoạn ước lượng (avg_order_val_est).
- Chi phí gửi thông điệp a = 0.0 GBP (khớp Mệnh đề 1).
- Ngân sách B ∈ {1%, 2%, 4%} tổng doanh thu ròng giai đoạn ước lượng (1,453,342.43 GBP).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from scipy.optimize import linprog

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config


def build_coefficients(
    seg_df: pd.DataFrame,
    discount_rates: list[float] | None = None,
    kappa: list[float] | None = None,
    message_cost: float | None = None,
    kappa_mult: float = 1.0,
    period: str = "est",
    use_cannibalization: bool = True,
    aov_override: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Tính bảng 15 hệ số (u_sj, g_sj, h_sj) cho 5 nhóm x 3 mức ưu đãi."""
    d_rates = config.DISCOUNT_RATES if discount_rates is None else discount_rates
    k_vals = config.KAPPA if kappa is None else kappa
    a = config.MESSAGE_COST if message_cost is None else message_cost

    rows = []
    for _, r in seg_df.iterrows():
        s = r["segment"]
        n_s = float(r[f"n_{period}"])
        q_s = float(r[f"q_{period}"])
        v_s = float(r[f"v_{period}"])
        aov_s = float(aov_override[s]) if aov_override is not None else float(r[f"avg_order_val_{period}"])

        for j_idx, (dr, k0) in enumerate(zip(d_rates, k_vals), start=1):
            k_eff = k0 * kappa_mult
            d_j = dr * aov_s
            u_sj = k_eff * q_s * (1.0 - q_s)
            inc_benefit = u_sj * (v_s - d_j)
            cannib_cost = q_s * d_j
            g_true = inc_benefit - cannib_cost - a
            g_opt = g_true if use_cannibalization else (inc_benefit - a)
            h_sj = (q_s + u_sj) * d_j + a
            rows.append({
                "segment": s,
                "level": f"{int(round(dr * 100))}%",
                "level_idx": j_idx,
                "discount_rate": dr,
                "kappa_base": k0,
                "kappa_eff": k_eff,
                "n_s": n_s,
                "q_s": q_s,
                "v_s": v_s,
                "aov_s": aov_s,
                "d_j": d_j,
                "a": a,
                "u_sj": u_sj,
                "inc_benefit": inc_benefit,
                "cannib_cost": cannib_cost,
                "g_sj": g_opt,
                "g_sj_true": g_true,
                "h_sj": h_sj,
                "g_over_h": (g_opt / h_sj) if (h_sj > 0 and g_opt > 0) else 0.0,
                "kept_for_lp": bool(g_opt > 0),
            })
    return pd.DataFrame(rows)


def solve_lp(
    coef_df: pd.DataFrame,
    budget: float,
    drop_nonpos: bool = True,
) -> dict:
    """Giải bài toán LP bằng HiGHS và trích xuất nghiệm x_sj cùng giá bóng lambda."""
    t0 = time.perf_counter()
    df = coef_df.copy().reset_index(drop=True)
    m = len(df)
    segments = list(dict.fromkeys(df["segment"].tolist()))
    n_map = df.groupby("segment")["n_s"].first().to_dict()

    # Nếu loại cặp g_sj <= 0 thì đặt upper bound = 0 cho cặp đó (giữ nguyên chỉ số 15 biến)
    g = df["g_sj"].to_numpy(dtype=float)
    h = df["h_sj"].to_numpy(dtype=float)
    c = -g  # linprog tối thiểu hóa -> tối thiểu hóa -g^T x

    # Ràng buộc bất đẳng thức A_ub x <= b_ub:
    # (1) sum_j x_sj <= n_s cho từng nhóm s
    # (2) sum_{s,j} h_sj x_sj <= budget
    A_rows = []
    b_vals = []
    for s in segments:
        row = (df["segment"] == s).to_numpy(dtype=float)
        A_rows.append(row)
        b_vals.append(float(n_map[s]))
    A_rows.append(h)
    b_vals.append(float(budget))

    A_ub = np.vstack(A_rows)
    b_ub = np.array(b_vals, dtype=float)

    bounds = []
    for i in range(m):
        if drop_nonpos and g[i] <= 0:
            bounds.append((0.0, 0.0))
        else:
            bounds.append((0.0, None))

    res = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    elapsed = time.perf_counter() - t0
    if not res.success:
        raise RuntimeError(f"LP thất bại: {res.message}")

    x = np.maximum(0.0, res.x)
    profit_opt = float(g @ x)
    profit_true = float(df["g_sj_true"].to_numpy(dtype=float) @ x)
    spend = float(h @ x)

    # Đối với min -g^T x s.t. A_ub x <= b_ub:
    # marginals <= 0, đạo hàm d(max Z)/d(b_ub) = -marginal >= 0
    marginals = res.ineqlin.marginals
    shadow_budget = float(-marginals[-1])
    if abs(shadow_budget) < 1e-12:
        shadow_budget = 0.0
    shadow_segments = {
        s: (0.0 if abs(float(-marginals[i])) < 1e-12 else float(-marginals[i]))
        for i, s in enumerate(segments)
    }

    sol_df = df[["segment", "level", "g_sj", "g_sj_true", "h_sj", "kept_for_lp"]].copy()
    sol_df["x_opt"] = x
    sol_df["profit_contrib"] = sol_df["g_sj_true"] * x
    sol_df["spend_contrib"] = sol_df["h_sj"] * x

    return {
        "budget": float(budget),
        "status": res.message,
        "profit_opt": profit_opt,
        "profit_true": profit_true,
        "spend": spend,
        "budget_slack": float(budget - spend),
        "shadow_price_budget": shadow_budget,
        "shadow_prices_segments": shadow_segments,
        "x_vector": x,
        "solution_df": sol_df,
        "runtime_seconds": elapsed,
    }


def run_handcheck_example() -> tuple[pd.DataFrame, dict, dict]:
    """Ví dụ nhỏ 2 nhóm x 2 mức ưu đãi để tính tay và đối chiếu Python vs Excel."""
    hand_seg = pd.DataFrame([
        {"segment": "Nhóm A", "n_est": 100, "q_est": 0.50, "v_est": 200.0, "avg_order_val_est": 100.0},
        {"segment": "Nhóm B", "n_est": 100, "q_est": 0.20, "v_est": 150.0, "avg_order_val_est": 100.0},
    ])
    coef = build_coefficients(
        hand_seg,
        discount_rates=[0.05, 0.10],
        kappa=[0.2, 0.4],
        message_cost=0.0,
        period="est",
    )
    budget = 600.0
    res = solve_lp(coef, budget=budget, drop_nonpos=True)

    # Tính tay trực tiếp theo công thức:
    # Nhóm A (n=100, q=0.5, v=200, AOV=100):
    #   j=1 (5%, k=0.2, d=5):  u=0.2*0.25=0.05, g=0.05*195-0.5*5=7.25,  h=0.55*5=2.75, g/h=2.636364
    #   j=2 (10%,k=0.4, d=10): u=0.4*0.25=0.10, g=0.10*190-0.5*10=14.00,h=0.60*10=6.00, g/h=2.333333
    # Nhóm B (n=100, q=0.2, v=150, AOV=100):
    #   j=1 (5%, k=0.2, d=5):  u=0.2*0.16=0.032,g=0.032*145-0.2*5=3.64, h=0.232*5=1.16, g/h=3.137931
    #   j=2 (10%,k=0.4, d=10): u=0.4*0.16=0.064,g=0.064*140-0.2*10=6.96,h=0.264*10=2.64,g/h=2.636364
    # Greedy theo g/h (B=600):
    #   1) Nhóm B mức 5%: g/h=3.1379 cao nhất -> lấy đủ 100 khách (cost=116, profit=364, còn B=484).
    #   2) Đổi sang Nhóm B mức 10%? Lợi ích biên khi chuyển 1 khách từ B5% -> B10%:
    #      Δg = 6.96 - 3.64 = 3.32; Δh = 2.64 - 1.16 = 1.48; Δg/Δh = 2.243243.
    #   3) Nhóm A mức 5%: g/h = 2.636364 > 2.243243 -> lấy đủ 100 khách (cost=275, profit=725, còn B=209).
    #   4) So sánh nâng cấp A5% -> A10%: Δg=14-7.25=6.75, Δh=6-2.75=3.25 -> Δg/Δh=2.076923.
    #      So sánh nâng cấp B5% -> B10%: Δg/Δh=2.243243 > 2.076923!
    #      Vậy nâng cấp toàn bộ 100 khách B từ 5% lên 10% (tốn thêm 148 -> còn B=61, thêm profit=332).
    #   5) Dùng 61 còn lại nâng cấp A5% -> A10%: x_inc = 61 / 3.25 = 18.769231 khách.
    #      -> x_A5 = 81.230769, x_A10 = 18.769231, x_B5 = 0, x_B10 = 100.
    #      -> Z* = 100*6.96 + 81.230769*7.25 + 18.769231*14.00 = 1,547.692308
    #      -> lambda* = Δg/Δh của bước biên = 6.75 / 3.25 = 2.076923
    hand_expected = {
        "budget": budget,
        "x_A5": 100.0 - 61.0 / 3.25,
        "x_A10": 61.0 / 3.25,
        "x_B5": 0.0,
        "x_B10": 100.0,
        "profit_opt": 100.0 * 6.96 + (100.0 - 61.0 / 3.25) * 7.25 + (61.0 / 3.25) * 14.0,
        "shadow_price_budget": 6.75 / 3.25,
    }
    diff_z = abs(res["profit_opt"] - hand_expected["profit_opt"])
    diff_lam = abs(res["shadow_price_budget"] - hand_expected["shadow_price_budget"])
    diff_x = float(np.max(np.abs(res["x_vector"] - np.array([
        hand_expected["x_A5"], hand_expected["x_A10"], hand_expected["x_B5"], hand_expected["x_B10"]
    ]))))
    assert diff_z < 1e-6, f"Lệch mục tiêu: {diff_z}"
    assert diff_lam < 1e-6, f"Lệch giá bóng: {diff_lam}"
    assert diff_x < 1e-6, f"Lệch nghiệm x: {diff_x}"

    hand_expected["diff_z"] = diff_z
    hand_expected["diff_lam"] = diff_lam
    hand_expected["diff_x"] = diff_x
    return coef, res, hand_expected


def build_excel_workbook(
    coef_est: pd.DataFrame,
    solutions: dict[str, dict],
    hand_coef: pd.DataFrame,
    hand_res: dict,
    out_path: Path,
) -> None:
    """Tạo file Excel có sẵn công thức sống để kiểm chứng bằng Excel Solver (Simplex LP)."""
    wb = Workbook()

    # Styles
    hdr_fill = PatternFill("solid", fgColor="2F5597")
    hdr_font = Font(color="FFFFFF", bold=True, size=10)
    sub_fill = PatternFill("solid", fgColor="D9E1F2")
    var_fill = PatternFill("solid", fgColor="FFF2CC")
    obj_fill = PatternFill("solid", fgColor="E2EFDA")
    bold = Font(bold=True, size=10)
    title_font = Font(bold=True, size=13, color="1F3864")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # ===== SHEET 1: LP_Model_Real (B=2%) =====
    ws = wb.active
    ws.title = "LP_Model_Real"
    sol_b2 = solutions["2%"]

    ws["A1"] = "MÔ HÌNH LP PHÂN BỔ NGÂN SÁCH ƯU ĐÃI THEO RFM (B = 2%)"
    ws["A1"].font = title_font
    ws["A2"] = "Kiểm chứng: Data -> Solver -> Set Objective: O22 (Max), Changing Cells: N5:N19, Simplex LP, Make Unconstrained Non-Negative."

    # Tham số chung bên phải (tại cột Q-R) hoặc ngay trên bảng
    ws["A3"] = "Chi phí gửi a:"
    ws["A3"].font = bold
    ws["B3"] = config.MESSAGE_COST
    ws["D3"] = "Ngân sách B (2% DT Est):"
    ws["D3"].font = bold
    ws["E3"] = sol_b2["budget"]
    ws["E3"].number_format = "#,##0.00"
    ws["G3"] = "DT ròng kỳ Est (GBP):"
    ws["G3"].font = bold
    ws["H3"] = sol_b2["budget"] / 0.02
    ws["H3"].number_format = "#,##0.00"

    headers = [
        "Nhóm RFM", "Mức", "d_rate", "kappa", "n_s", "q_s", "v_s", "AOV_s",
        "d_j", "u_sj", "g_sj", "g_opt (>0)", "h_sj", "x_sj (Biến)", "Lợi nhuận đóng góp", "Chi phí đóng góp"
    ]
    for col, h in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = border

    x_b2 = sol_b2["x_vector"]
    for i, (_, r) in enumerate(coef_est.iterrows()):
        row = 5 + i
        ws.cell(row=row, column=1, value=r["segment"])
        ws.cell(row=row, column=2, value=r["level"])
        ws.cell(row=row, column=3, value=float(r["discount_rate"])).number_format = "0%"
        ws.cell(row=row, column=4, value=float(r["kappa_base"])).number_format = "0.00"
        ws.cell(row=row, column=5, value=float(r["n_s"])).number_format = "#,##0"
        ws.cell(row=row, column=6, value=float(r["q_s"])).number_format = "0.000000"
        ws.cell(row=row, column=7, value=float(r["v_s"])).number_format = "#,##0.0000"
        ws.cell(row=row, column=8, value=float(r["aov_s"])).number_format = "#,##0.0000"
        # Công thức sống
        ws.cell(row=row, column=9, value=f"=C{row}*H{row}").number_format = "#,##0.0000"
        ws.cell(row=row, column=10, value=f"=D{row}*F{row}*(1-F{row})").number_format = "0.000000"
        ws.cell(row=row, column=11, value=f"=J{row}*(G{row}-I{row})-F{row}*I{row}-$B$3").number_format = "#,##0.0000"
        ws.cell(row=row, column=12, value=f"=IF(K{row}>0,K{row},0)").number_format = "#,##0.0000"
        ws.cell(row=row, column=13, value=f"=(F{row}+J{row})*I{row}+$B$3").number_format = "#,##0.0000"
        # Biến quyết định (khởi tạo bằng nghiệm tối ưu Python để mở ra thấy ngay & chạy Solver kiểm lại)
        x_cell = ws.cell(row=row, column=14, value=float(x_b2[i]))
        x_cell.fill = var_fill
        x_cell.number_format = "#,##0.0000"
        ws.cell(row=row, column=15, value=f"=L{row}*N{row}").number_format = "#,##0.0000"
        ws.cell(row=row, column=16, value=f"=M{row}*N{row}").number_format = "#,##0.0000"
        for col in range(1, 17):
            ws.cell(row=row, column=col).border = border

    # Dòng tổng mục tiêu & ngân sách
    ws["A22"] = "TỔNG HỢP (HÀM MỤC TIÊU & NGÂN SÁCH)"
    ws["A22"].font = bold
    ws["N22"] = "=SUM(N5:N19)"
    ws["N22"].number_format = "#,##0.00"
    ws["O22"] = "=SUMPRODUCT(L5:L19,N5:N19)"
    ws["O22"].fill = obj_fill
    ws["O22"].font = bold
    ws["O22"].number_format = "#,##0.0000"
    ws["P22"] = "=SUMPRODUCT(M5:M19,N5:N19)"
    ws["P22"].fill = sub_fill
    ws["P22"].font = bold
    ws["P22"].number_format = "#,##0.0000"
    ws["Q22"] = "<="
    ws["R22"] = "=E3"
    ws["R22"].number_format = "#,##0.0000"
    ws["S22"] = "=R22-P22"
    ws["S22"].number_format = "#,##0.0000"
    ws["S21"] = "Chênh lệch (Slack)"
    ws["S21"].font = bold
    ws["O21"] = "Mục tiêu Z(B) (Max)"
    ws["O21"].font = bold
    ws["P21"] = "Chi phí dùng"
    ws["P21"].font = bold
    ws["R21"] = "Ngân sách B"
    ws["R21"].font = bold

    # Bảng ràng buộc quy mô 5 nhóm
    ws["A24"] = "RÀNG BUỘC QUY MÔ NHÓM"
    ws["A24"].font = title_font
    for col, h in enumerate(["Nhóm RFM", "Tổng x_sj", "Dấu", "n_s (Giới hạn)", "Slack"], start=1):
        c = ws.cell(row=25, column=col, value=h)
        c.fill = hdr_fill
        c.font = hdr_font
        c.border = border
    for idx, seg_name in enumerate(config.SEGMENTS):
        rr = 26 + idx
        n_s_val = float(coef_est.loc[coef_est["segment"] == seg_name, "n_s"].iloc[0])
        ws.cell(row=rr, column=1, value=seg_name)
        ws.cell(row=rr, column=2, value=f'=SUMIF($A$5:$A$19,A{rr},$N$5:$N$19)').number_format = "#,##0.0000"
        ws.cell(row=rr, column=3, value="<=").alignment = Alignment(horizontal="center")
        ws.cell(row=rr, column=4, value=n_s_val).number_format = "#,##0"
        ws.cell(row=rr, column=5, value=f"=D{rr}-B{rr}").number_format = "#,##0.0000"
        for col in range(1, 6):
            ws.cell(row=rr, column=col).border = border

    # Ghi kết quả tham chiếu Python (để so sánh khi chạy Solver)
    ws["A32"] = "GIÁ TRỊ THAM CHIẾU TỪ PYTHON (HiGHS) ĐỂ ĐỐI CHIẾU"
    ws["A32"].font = bold
    ws["A33"] = "Z*(B=2%) Python:"
    ws["B33"] = sol_b2["profit_opt"]
    ws["B33"].number_format = "#,##0.0000"
    ws["A34"] = "Giá bóng λ Python:"
    ws["B34"] = sol_b2["shadow_price_budget"]
    ws["B34"].number_format = "0.000000"
    ws["A35"] = "Gợi ý Solver:"
    ws["B35"] = "Bật ràng buộc B26:B30 <= D26:D30 và P22 <= R22; chọn Simplex LP; bấm Solve -> xuất Sensitivity Report để đọc Shadow Price."

    for col in range(1, 20):
        ws.column_dimensions[get_column_letter(col)].width = 16 if col <= 16 else 18
    ws.column_dimensions["A"].width = 18

    # ===== SHEET 2: HandCheck_2x2 =====
    ws2 = wb.create_sheet("HandCheck_2x2")
    ws2["A1"] = "VÍ DỤ NHỎ KIỂM CHỨNG TAY (2 NHÓM × 2 MỨC, B = 600)"
    ws2["A1"].font = title_font
    ws2["A3"] = "a ="
    ws2["B3"] = 0.0
    ws2["D3"] = "B ="
    ws2["E3"] = 600.0
    for col, h in enumerate(headers, start=1):
        c = ws2.cell(row=4, column=col, value=h)
        c.fill = hdr_fill
        c.font = hdr_font
        c.border = border
    for i, (_, r) in enumerate(hand_coef.iterrows()):
        row = 5 + i
        ws2.cell(row=row, column=1, value=r["segment"])
        ws2.cell(row=row, column=2, value=r["level"])
        ws2.cell(row=row, column=3, value=float(r["discount_rate"])).number_format = "0%"
        ws2.cell(row=row, column=4, value=float(r["kappa_base"])).number_format = "0.00"
        ws2.cell(row=row, column=5, value=float(r["n_s"])).number_format = "#,##0"
        ws2.cell(row=row, column=6, value=float(r["q_s"])).number_format = "0.0000"
        ws2.cell(row=row, column=7, value=float(r["v_s"])).number_format = "#,##0.00"
        ws2.cell(row=row, column=8, value=float(r["aov_s"])).number_format = "#,##0.00"
        ws2.cell(row=row, column=9, value=f"=C{row}*H{row}").number_format = "#,##0.0000"
        ws2.cell(row=row, column=10, value=f"=D{row}*F{row}*(1-F{row})").number_format = "0.000000"
        ws2.cell(row=row, column=11, value=f"=J{row}*(G{row}-I{row})-F{row}*I{row}-$B$3").number_format = "#,##0.0000"
        ws2.cell(row=row, column=12, value=f"=IF(K{row}>0,K{row},0)").number_format = "#,##0.0000"
        ws2.cell(row=row, column=13, value=f"=(F{row}+J{row})*I{row}+$B$3").number_format = "#,##0.0000"
        xc = ws2.cell(row=row, column=14, value=float(hand_res["x_vector"][i]))
        xc.fill = var_fill
        xc.number_format = "#,##0.000000"
        ws2.cell(row=row, column=15, value=f"=L{row}*N{row}").number_format = "#,##0.000000"
        ws2.cell(row=row, column=16, value=f"=M{row}*N{row}").number_format = "#,##0.000000"
        for col in range(1, 17):
            ws2.cell(row=row, column=col).border = border
    ws2["N10"] = "=SUM(N5:N8)"
    ws2["O10"] = "=SUMPRODUCT(L5:L8,N5:N8)"
    ws2["O10"].fill = obj_fill
    ws2["O10"].font = bold
    ws2["O10"].number_format = "#,##0.000000"
    ws2["P10"] = "=SUMPRODUCT(M5:M8,N5:N8)"
    ws2["P10"].fill = sub_fill
    ws2["P10"].font = bold
    ws2["P10"].number_format = "#,##0.000000"
    ws2["A10"] = "Kỳ vọng tính tay: Z* = 1,547.692308 | lambda* = 2.076923"
    ws2["A10"].font = bold
    for col in range(1, 17):
        ws2.column_dimensions[get_column_letter(col)].width = 16

    # ===== SHEET 3: Budget_Compare =====
    ws3 = wb.create_sheet("Budget_Compare")
    ws3["A1"] = "TỔNG HỢP NGHIỆM LP TẠI 3 MỨC NGÂN SÁCH (1%, 2%, 4% DT KỲ EST)"
    ws3["A1"].font = title_font
    for col, h in enumerate(["Mức B", "Ngân sách B (GBP)", "Lợi nhuận Z*(B)", "Chi phí dùng", "Slack", "Giá bóng λ", "Thời gian giải (s)"], start=1):
        c = ws3.cell(row=3, column=col, value=h)
        c.fill = hdr_fill
        c.font = hdr_font
        c.border = border
    for idx, (label, sol) in enumerate(solutions.items()):
        rr = 4 + idx
        ws3.cell(row=rr, column=1, value=label)
        ws3.cell(row=rr, column=2, value=sol["budget"]).number_format = "#,##0.00"
        ws3.cell(row=rr, column=3, value=sol["profit_opt"]).number_format = "#,##0.0000"
        ws3.cell(row=rr, column=4, value=sol["spend"]).number_format = "#,##0.0000"
        ws3.cell(row=rr, column=5, value=sol["budget_slack"]).number_format = "#,##0.0000"
        ws3.cell(row=rr, column=6, value=sol["shadow_price_budget"]).number_format = "0.000000"
        ws3.cell(row=rr, column=7, value=sol["runtime_seconds"]).number_format = "0.00000"
        for col in range(1, 8):
            ws3.cell(row=rr, column=col).border = border
    for col in range(1, 8):
        ws3.column_dimensions[get_column_letter(col)].width = 20

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


def main() -> None:
    print("[1/4] Kiểm chứng ví dụ nhỏ tính tay (2 nhóm × 2 mức, B=600) ...")
    hand_coef, hand_res, hand_exp = run_handcheck_example()
    print(f"      OK! Python Z*={hand_res['profit_opt']:.6f} vs Tay={hand_exp['profit_opt']:.6f} (diff={hand_exp['diff_z']:.2e})")
    print(f"      OK! Python λ*={hand_res['shadow_price_budget']:.6f} vs Tay={hand_exp['shadow_price_budget']:.6f} (diff={hand_exp['diff_lam']:.2e})")

    print("[2/4] Đọc tham số từ Giai đoạn 3 & tính ma trận 15 hệ số LP ...")
    seg = pd.read_csv(config.OUTPUTS_DIR / "rfm_segment_summary.csv")
    with open(config.OUTPUTS_DIR / "ch1_h1_results.json", encoding="utf-8") as f:
        ch1 = json.load(f)
    est_total_rev = float(ch1["meta_obs1_est"]["total_fut_net_rev_all_customers"])

    coef_est = build_coefficients(seg, period="est", message_cost=config.MESSAGE_COST)
    coef_est.to_csv(config.OUTPUTS_DIR / "lp_coefficients_est.csv", index=False, encoding="utf-8-sig")

    dropped = coef_est[~coef_est["kept_for_lp"]][["segment", "level", "g_sj"]].to_dict("records")
    print(f"      Số cặp g_sj > 0: {int(coef_est['kept_for_lp'].sum())}/15 | Bị loại (g_sj <= 0): {len(dropped)}")

    print("[3/4] Giải bài toán LP tại B = 1%, 2%, 4% doanh thu kỳ Est ...")
    solutions: dict[str, dict] = {}
    summary_rows = []
    alloc_rows = []
    for ratio in config.BUDGET_RATIOS:
        label = f"{int(round(ratio * 100))}%"
        b = est_total_rev * ratio
        sol = solve_lp(coef_est, budget=b, drop_nonpos=True)
        solutions[label] = sol
        summary_rows.append({
            "budget_ratio": label,
            "budget_gbp": round(b, 2),
            "profit_opt_est": round(sol["profit_opt"], 4),
            "spend_est": round(sol["spend"], 4),
            "slack_est": round(sol["budget_slack"], 4),
            "shadow_price_lambda": round(sol["shadow_price_budget"], 6),
            "runtime_seconds": round(sol["runtime_seconds"], 6),
        })
        sdf = sol["solution_df"].copy()
        sdf.insert(0, "budget_ratio", label)
        alloc_rows.append(sdf)

    pd.DataFrame(summary_rows).to_csv(config.OUTPUTS_DIR / "lp_summary_b1_b2_b4.csv", index=False, encoding="utf-8-sig")
    pd.concat(alloc_rows, ignore_index=True).to_csv(config.OUTPUTS_DIR / "lp_solution_est_b1_b2_b4.csv", index=False, encoding="utf-8-sig")

    # Lưu báo cáo kiểm chứng tay
    hc_lines = [
        "# Báo cáo kiểm chứng ví dụ nhỏ tính tay vs Python (Giai đoạn 4)",
        "",
        "## 1. Dữ liệu ví dụ (2 nhóm × 2 mức ưu đãi, $a = 0$, $B = 600$)",
        "| Nhóm | Mức | $d_j$ | $u_{sj}$ | $g_{sj}$ | $h_{sj}$ | $g_{sj}/h_{sj}$ |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for _, r in hand_coef.iterrows():
        hc_lines.append(
            f"| {r['segment']} | {r['level']} | {r['d_j']:.2f} | {r['u_sj']:.4f} | {r['g_sj']:.4f} | {r['h_sj']:.4f} | {r['g_over_h']:.6f} |"
        )
    hc_lines.extend([
        "",
        "## 2. Đối chiếu nghiệm tối ưu (Python HiGHS vs Tính tay)",
        f"- **Giá trị mục tiêu $Z^*$:** Python = `{hand_res['profit_opt']:.6f}` | Tính tay = `{hand_exp['profit_opt']:.6f}` | Sai lệch = `{hand_exp['diff_z']:.2e}` (**ĐẠT**)",
        f"- **Giá bóng $\\lambda^*$:** Python = `{hand_res['shadow_price_budget']:.6f}` | Tính tay = `{hand_exp['shadow_price_budget']:.6f}` | Sai lệch = `{hand_exp['diff_lam']:.2e}` (**ĐẠT**)",
        f"- **Sai lệch lớn nhất biến quyết định $x_{{sj}}$:** `{hand_exp['diff_x']:.2e}` (**ĐẠT**)",
        f"- **Nghiệm:** `A-5% = {hand_res['x_vector'][0]:.6f}`, `A-10% = {hand_res['x_vector'][1]:.6f}`, `B-5% = {hand_res['x_vector'][2]:.6f}`, `B-10% = {hand_res['x_vector'][3]:.6f}`",
        "",
        "*(Xem sheet `HandCheck_2x2` và `LP_Model_Real` trong `excel/promo_lp_solver.xlsx` để kiểm chứng bằng Excel Solver Simplex LP.)*",
    ])
    (config.OUTPUTS_DIR / "lp_handcheck_verification.md").write_text("\n".join(hc_lines), encoding="utf-8")

    print("[4/4] Đang xuất file Excel đối chiếu Solver (excel/promo_lp_solver.xlsx) ...")
    excel_path = config.EXCEL_DIR / "promo_lp_solver.xlsx"
    build_excel_workbook(coef_est, solutions, hand_coef, hand_res, excel_path)

    print("\n=== TÓM TẮT KẾT QUẢ LP (GIAI ĐOẠN 4) ===")
    print(pd.DataFrame(summary_rows).to_string(index=False))
    print("\n--- Phân bổ tối ưu tại B = 2% ---")
    b2_df = solutions["2%"]["solution_df"]
    print(b2_df[b2_df["x_opt"] > 1e-6][["segment", "level", "g_sj", "h_sj", "x_opt", "profit_contrib", "spend_contrib"]].round(4).to_string(index=False))
    print(f"\nĐã xuất Excel: {excel_path}")


if __name__ == "__main__":
    main()
