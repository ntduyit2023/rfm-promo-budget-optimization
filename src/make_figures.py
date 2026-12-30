"""Giai đoạn 6: Vẽ 4 biểu đồ chất lượng cao cho bài báo (report/main.tex).

Bảng màu đồng bộ với report/main.tex:
- UBBlue: RGB(83, 121, 170)  -> #5379AA
- UBRed:  RGB(200, 40, 50)   -> #C82832
Xuất cả .pdf (vector cho LaTeX) và .png (xem nhanh) vào figures/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

# Cấu hình font & style gọn đẹp cho bài báo khoa học
mpl.rcParams.update({
    "font.family": "DejaVu Serif",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
})

UB_BLUE = "#5379AA"
UB_RED = "#C82832"
UB_TEAL = "#2E8B8B"
UB_AMBER = "#D9822B"
UB_GRAY = "#7F8C8D"


def save_both(fig: plt.Figure, stem: str) -> None:
    pdf_path = config.FIGURES_DIR / f"{stem}.pdf"
    png_path = config.FIGURES_DIR / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight")
    fig.savefig(png_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"  Đã lưu: {pdf_path.name} & {png_path.name}")


def fig_qs_stability() -> None:
    seg = pd.read_csv(config.OUTPUTS_DIR / "rfm_segment_summary.csv")
    # Sắp xếp giảm dần theo q_est
    seg = seg.sort_values("q_est", ascending=True).reset_index(drop=True)
    y = np.arange(len(seg))
    h = 0.34

    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    err_est = 1.96 * seg["se_est"].to_numpy()
    err_val = 1.96 * seg["se_val"].to_numpy()

    ax.barh(y - h / 2, seg["q_est"] * 100, height=h, color=UB_BLUE, label="Dự kiến (Est: 12/2010–02/2011)", xerr=err_est * 100, capsize=3, error_kw={"lw": 1.0, "ecolor": "#2C3E50"})
    ax.barh(y + h / 2, seg["q_val"] * 100, height=h, color=UB_RED, alpha=0.85, label="Thực tế (Val: 09–11/2011)", xerr=err_val * 100, capsize=3, error_kw={"lw": 1.0, "ecolor": "#641E16"})

    for i, r in seg.iterrows():
        ax.text(r["q_est"] * 100 + err_est[i] * 100 + 1.2, i - h / 2, f"{r['q_est']*100:.1f}%", va="center", fontsize=8.0, color="#2C3E50")
        ax.text(r["q_val"] * 100 + err_val[i] * 100 + 1.2, i + h / 2, f"{r['q_val']*100:.1f}%", va="center", fontsize=8.0, color="#641E16")

    ax.set_yticks(y)
    ax.set_yticklabels(seg["segment"])
    ax.set_xlabel("Tỷ lệ mua lại trong 90 ngày (%) — kèm thanh sai số CI 95%")
    ax.set_title("So sánh tỷ lệ mua lại dự kiến và thực tế của năm nhóm RFM")
    ax.set_xlim(0, 98)
    ax.grid(axis="x")
    ax.legend(loc="lower right", frameon=True, fontsize=8.3)
    save_both(fig, "fig_qs_stability")


def fig_profit_shadow_curve() -> None:
    curve = pd.read_csv(config.OUTPUTS_DIR / "exp_budget_curve.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.2), sharex=True)

    # Panel 1: Z(B)
    ax1.plot(curve["budget_pct"], curve["profit_opt"], color=UB_BLUE, lw=2.0)
    for bp in [1.0, 2.0, 4.0]:
        row = curve[np.isclose(curve["budget_pct"], bp)].iloc[0]
        ax1.scatter([bp], [row["profit_opt"]], color=UB_RED, zorder=5, s=36)
        ax1.annotate(f"B={int(bp)}%\n{row['profit_opt']:,.0f}", xy=(bp, row["profit_opt"]),
                     xytext=(0, -24 if bp == 4.0 else 8), textcoords="offset points",
                     ha="center", fontsize=7.6, color="#333333")
    ax1.axvline(3.35, color=UB_GRAY, ls=":", lw=1.2)
    ax1.set_title("Lợi nhuận tăng thêm Z*(B)")
    ax1.set_xlabel("Ngân sách B (% doanh thu kỳ Est)")
    ax1.set_ylabel("Lợi nhuận tăng thêm (GBP)")
    ax1.set_ylim(0, 5300)
    ax1.grid(True)

    # Panel 2: lambda(B)
    ax2.step(curve["budget_pct"], curve["shadow_price_lambda"], where="post", color=UB_RED, lw=2.0)
    ax2.axvline(3.35, color=UB_GRAY, ls=":", lw=1.2, label="Điểm bão hòa (3,35%)")
    ax2.set_title("Giá bóng của ngân sách λ(B)")
    ax2.set_xlabel("Ngân sách B (% doanh thu kỳ Est)")
    ax2.set_ylabel("Giá bóng λ (GBP lợi nhuận / GBP ngân sách)")
    ax2.set_ylim(-0.01, 0.18)
    ax2.grid(True)
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True)

    fig.tight_layout(w_pad=2.0)
    save_both(fig, "fig_profit_shadow_curve")


def fig_allocation_b2() -> None:
    lg = pd.read_csv(config.OUTPUTS_DIR / "exp_allocation_b2.csv").set_index("segment")
    seg = pd.read_csv(config.OUTPUTS_DIR / "rfm_segment_summary.csv").set_index("segment")
    order = config.SEGMENTS[::-1]
    lg = lg.reindex(order)
    n_tot = seg.reindex(order)["n_est"].to_numpy()
    y = np.arange(len(order))

    x5 = lg["5%"].to_numpy()
    x10 = lg["10%"].to_numpy()
    x15 = lg["15%"].to_numpy()
    x_none = np.maximum(0.0, n_tot - (x5 + x10 + x15))

    fig, ax = plt.subplots(figsize=(6.8, 3.3))
    ax.barh(y, x5, color=UB_BLUE, label="Mức ưu đãi 5%")
    ax.barh(y, x10, left=x5, color=UB_TEAL, label="Mức ưu đãi 10%")
    ax.barh(y, x15, left=x5 + x10, color=UB_AMBER, label="Mức ưu đãi 15%")
    ax.barh(y, x_none, left=x5 + x10 + x15, color="#D5D8DC", label="Không nhận ưu đãi")

    for i, total in enumerate(n_tot):
        pct_treated = (x5[i] + x10[i] + x15[i]) / total * 100
        ax.text(total + 30, i, f"{int(round(x5[i]+x10[i]+x15[i])):,}/{int(total):,} ({pct_treated:.0f}%)",
                va="center", fontsize=8.0, color="#2C3E50")

    ax.set_yticks(y)
    ax.set_yticklabels(order)
    ax.set_xlabel("Số lượng khách hàng")
    ax.set_title("Phân bổ khách hàng theo lời giải tối ưu LP (B = 2% doanh thu)")
    ax.set_xlim(0, 2650)
    ax.grid(axis="x")
    ax.legend(loc="lower right", frameon=True, fontsize=8.2)
    save_both(fig, "fig_allocation_b2")


def fig_montecarlo_delta() -> None:
    raw = pd.read_csv(config.OUTPUTS_DIR / "exp_montecarlo_raw.csv")
    lp = raw["Quy hoạch tuyến tính"]

    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    series = [
        ("LP − Chia đều", lp - raw["Chia đều"], UB_BLUE),
        ("LP − Ưu tiên trung thành", lp - raw["Ưu tiên trung thành"], UB_TEAL),
        ("LP − Ưu tiên nguy cơ rời bỏ", lp - raw["Ưu tiên nguy cơ rời bỏ"], UB_RED),
    ]
    for label, vals, color in series:
        ax.hist(vals, bins=32, density=True, alpha=0.45, color=color, edgecolor=color, lw=0.7, label=f"{label} (TB = +{vals.mean():,.0f})")

    ax.axvline(0, color="black", ls="--", lw=1.2, label="Hòa vốn (Δ = 0)")
    ax.set_xlabel("Chênh lệch lợi nhuận tăng thêm Δ (GBP)")
    ax.set_ylabel("Mật độ xác suất")
    ax.set_title("Phân bố chênh lệch lợi nhuận của LP trong 1.000 lần mô phỏng Monte Carlo")
    ax.grid(True)
    ax.legend(loc="upper right", frameon=True, fontsize=7.9)
    save_both(fig, "fig_montecarlo_delta")


def main() -> None:
    print("Đang vẽ 4 biểu đồ vào figures/ ...")
    fig_qs_stability()
    fig_profit_shadow_curve()
    fig_allocation_b2()
    fig_montecarlo_delta()
    print("Hoàn tất vẽ biểu đồ.")


if __name__ == "__main__":
    main()
