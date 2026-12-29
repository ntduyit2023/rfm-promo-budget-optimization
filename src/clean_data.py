"""Khảo sát chất lượng dữ liệu gốc và làm sạch bộ dữ liệu Online Retail II.

Thực hiện đúng 4 quy tắc làm sạch trong report/main.tex (Mục 4.1.2):
1. Bỏ dòng không có mã khách hàng (Customer ID).
2. Bỏ dòng trùng hoàn toàn và dòng có đơn giá không dương (Price <= 0).
3. Hóa đơn hủy (Invoice bắt đầu bằng 'C') được giữ lại để trừ vào M, không tính vào F.
4. Bỏ các mã không phải hàng hóa (phí bưu điện, điều chỉnh thủ công, v.v.).

Đầu ra:
- data_processed/online_retail_II_clean.csv (dữ liệu đã làm sạch, sẵn sàng cho các bước sau)
- outputs/data_profile_raw.json (thống kê chi tiết trước khi làm sạch)
- outputs/data_cleaning_report.csv (tác động từng bước lên số dòng, số khách, hóa đơn và doanh thu)
- outputs/data_cleaning_summary.md (báo cáo tóm tắt dễ đọc cho báo cáo/kiểm tra)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

# Cho phép chạy trực tiếp `python src/clean_data.py` từ thư mục gốc
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config


def load_raw_excel(path: Path) -> tuple[pd.DataFrame, dict]:
    """Đọc cả 2 sheet của Online Retail II bằng calamine (nhanh) hoặc openpyxl."""
    try:
        import python_calamine  # noqa: F401
        engine = "calamine"
    except ImportError:
        engine = "openpyxl"

    t0 = time.perf_counter()
    sheets = pd.read_excel(path, sheet_name=None, engine=engine)
    elapsed = time.perf_counter() - t0

    meta = {"engine": engine, "load_seconds": round(elapsed, 2), "sheets": {}}
    frames = []
    for name, df in sheets.items():
        # Chuẩn hóa tên cột phòng trường hợp thừa khoảng trắng
        df.columns = [str(c).strip() for c in df.columns]
        dt_min = pd.to_datetime(df["InvoiceDate"]).min()
        dt_max = pd.to_datetime(df["InvoiceDate"]).max()
        meta["sheets"][name] = {
            "rows": int(len(df)),
            "cols": int(df.shape[1]),
            "columns": list(df.columns),
            "date_min": str(dt_min),
            "date_max": str(dt_max),
        }
        df["_source_sheet"] = name
        frames.append(df)

    raw = pd.concat(frames, ignore_index=True)
    return raw, meta


def compute_metrics(df: pd.DataFrame) -> dict:
    """Tính các chỉ số chất lượng và doanh thu cho một trạng thái bảng dữ liệu."""
    line_total = df["Quantity"] * df["Price"]
    is_cancel = df["Invoice"].astype(str).str.strip().str.upper().str.startswith("C")
    gross_rev = line_total[~is_cancel].sum()
    cancel_rev = line_total[is_cancel].sum()
    net_rev = line_total.sum()
    return {
        "rows": int(len(df)),
        "unique_invoices": int(df["Invoice"].nunique(dropna=True)),
        "unique_customers": int(df["Customer ID"].nunique(dropna=True)),
        "missing_customer_id": int(df["Customer ID"].isna().sum()),
        "cancel_rows": int(is_cancel.sum()),
        "nonpos_price_rows": int((df["Price"] <= 0).sum()),
        "gross_revenue": float(gross_rev),
        "cancel_revenue": float(cancel_rev),
        "net_revenue": float(net_rev),
    }


def detect_non_product_codes(df: pd.DataFrame) -> pd.DataFrame:
    """Tìm các mã StockCode có vẻ không phải hàng hóa (không theo chuẩn 5 chữ số + tùy chọn chữ cái)."""
    sc = df["StockCode"].astype(str).str.strip().str.upper()
    # Chuẩn hàng hóa thông thường ở Online Retail II: 5 chữ số, theo sau bởi 0-2 chữ cái
    is_normal = sc.str.match(r"^\d{5}[A-Z]{0,2}$")
    suspects = df[~is_normal].copy()
    suspects["_sc_upper"] = sc[~is_normal]
    summary = (
        suspects.groupby("_sc_upper", dropna=False)
        .agg(
            rows=("Invoice", "count"),
            sample_desc=("Description", lambda s: s.dropna().astype(str).iloc[0] if s.notna().any() else ""),
            net_revenue=("LineTotal", "sum"),
        )
        .reset_index()
        .rename(columns={"_sc_upper": "StockCode"})
        .sort_values("rows", ascending=False)
    )
    return summary


def main() -> None:
    proc = psutil.Process()
    t_total_start = time.perf_counter()

    print(f"[1/4] Đang đọc {config.DATASET_PATH} ...")
    raw, meta = load_raw_excel(config.DATASET_PATH)
    print(f"      Xong sau {meta['load_seconds']}s (engine={meta['engine']}), tổng {len(raw):,} dòng.")

    # Chuẩn hóa kiểu dữ liệu cơ bản
    raw["Invoice"] = raw["Invoice"].astype(str).str.strip()
    raw["StockCode"] = raw["StockCode"].astype(str).str.strip()
    raw["InvoiceDate"] = pd.to_datetime(raw["InvoiceDate"])
    raw["Quantity"] = pd.to_numeric(raw["Quantity"], errors="coerce")
    raw["Price"] = pd.to_numeric(raw["Price"], errors="coerce")
    raw["Customer ID"] = pd.to_numeric(raw["Customer ID"], errors="coerce")
    raw["LineTotal"] = raw["Quantity"] * raw["Price"]

    # Kiểm tra trùng lặp giữa 2 sheet (đặc biệt đoạn giao nhau tháng 12/2010)
    data_cols = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]
    dup_all_mask = raw.duplicated(subset=data_cols, keep="first")
    dup_cross_sheet = raw[dup_all_mask]["_source_sheet"].value_counts().to_dict()

    # Khoảng ngày chồng lấn giữa 2 sheet
    s1 = raw[raw["_source_sheet"] == "Year 2009-2010"]["InvoiceDate"]
    s2 = raw[raw["_source_sheet"] == "Year 2010-2011"]["InvoiceDate"]
    overlap_start = max(s1.min(), s2.min())
    overlap_end = min(s1.max(), s2.max())
    overlap_rows_s1 = int(((raw["_source_sheet"] == "Year 2009-2010") & (raw["InvoiceDate"] >= overlap_start) & (raw["InvoiceDate"] <= overlap_end)).sum())
    overlap_rows_s2 = int(((raw["_source_sheet"] == "Year 2010-2011") & (raw["InvoiceDate"] >= overlap_start) & (raw["InvoiceDate"] <= overlap_end)).sum())

    # Profiling dữ liệu gốc
    print("[2/4] Đang lập hồ sơ chất lượng dữ liệu gốc ...")
    is_cancel_raw = raw["Invoice"].str.upper().str.startswith("C")
    suspect_codes_df = detect_non_product_codes(raw)
    suspect_codes_path = config.OUTPUTS_DIR / "suspect_stockcodes.csv"
    suspect_codes_df.to_csv(suspect_codes_path, index=False, encoding="utf-8-sig")

    raw_profile = {
        "meta": meta,
        "date_min": str(raw["InvoiceDate"].min()),
        "date_max": str(raw["InvoiceDate"].max()),
        "sheet_overlap": {
            "start": str(overlap_start),
            "end": str(overlap_end),
            "rows_in_sheet1": overlap_rows_s1,
            "rows_in_sheet2": overlap_rows_s2,
        },
        "total_rows": int(len(raw)),
        "missing_values": {c: int(raw[c].isna().sum()) for c in data_cols},
        "missing_pct": {c: round(float(raw[c].isna().mean() * 100), 4) for c in data_cols},
        "exact_duplicate_rows": int(dup_all_mask.sum()),
        "exact_duplicate_pct": round(float(dup_all_mask.mean() * 100), 4),
        "exact_duplicates_by_sheet": {k: int(v) for k, v in dup_cross_sheet.items()},
        "cancel_invoice_rows": int(is_cancel_raw.sum()),
        "cancel_invoice_pct": round(float(is_cancel_raw.mean() * 100), 4),
        "price_zero_rows": int((raw["Price"] == 0).sum()),
        "price_negative_rows": int((raw["Price"] < 0).sum()),
        "qty_negative_rows": int((raw["Quantity"] < 0).sum()),
        "qty_negative_non_cancel_rows": int(((raw["Quantity"] < 0) & (~is_cancel_raw)).sum()),
        "non_product_code_rows_in_config": int(raw["StockCode"].str.upper().isin(config.NON_PRODUCT_CODES).sum()),
        "unique_countries": int(raw["Country"].nunique(dropna=True)),
        "top_5_countries_by_rows": {k: int(v) for k, v in raw["Country"].value_counts().head(5).items()},
        "raw_metrics": compute_metrics(raw),
    }

    profile_path = config.OUTPUTS_DIR / "data_profile_raw.json"
    with open(profile_path, "w", encoding="utf-8") as f:
        json.dump(raw_profile, f, ensure_ascii=False, indent=2)

    # Làm sạch theo từng bước và ghi nhận tác động
    print("[3/4] Đang chạy pipeline làm sạch 4 bước ...")
    steps = []
    df = raw[data_cols].copy()

    def record_step(step_name: str, cur_df: pd.DataFrame, prev_metrics: dict | None) -> dict:
        m = compute_metrics(cur_df)
        dropped_rows = 0 if prev_metrics is None else prev_metrics["rows"] - m["rows"]
        dropped_pct = 0.0 if prev_metrics is None else (dropped_rows / raw_profile["total_rows"] * 100)
        rev_change = 0.0 if prev_metrics is None else m["net_revenue"] - prev_metrics["net_revenue"]
        steps.append({
            "step": step_name,
            "rows_remaining": m["rows"],
            "rows_dropped": dropped_rows,
            "rows_dropped_pct_of_raw": round(dropped_pct, 4),
            "unique_invoices": m["unique_invoices"],
            "unique_customers": m["unique_customers"],
            "cancel_rows": m["cancel_rows"],
            "gross_revenue": round(m["gross_revenue"], 2),
            "cancel_revenue": round(m["cancel_revenue"], 2),
            "net_revenue": round(m["net_revenue"], 2),
            "net_revenue_change": round(rev_change, 2),
        })
        return m

    m_prev = record_step("0. Dữ liệu gốc (gộp 2 sheet)", df, None)

    # Bước 1: Bỏ dòng trùng hoàn toàn (loại cả trùng do giao nhau giữa 2 sheet)
    df = df.drop_duplicates(subset=data_cols, keep="first").copy()
    m_prev = record_step("1. Bỏ dòng trùng hoàn toàn", df, m_prev)

    # Bước 2: Bỏ dòng không có Customer ID
    df = df[df["Customer ID"].notna()].copy()
    df["Customer ID"] = df["Customer ID"].astype("int64")
    m_prev = record_step("2. Bỏ dòng thiếu Customer ID", df, m_prev)

    # Bước 3: Bỏ dòng có đơn giá không dương (Price <= 0)
    df = df[df["Price"] > 0].copy()
    m_prev = record_step("3. Bỏ dòng có Price <= 0", df, m_prev)

    # Bước 4: Bỏ mã StockCode phi hàng hóa
    sc_upper = df["StockCode"].str.upper()
    df = df[~sc_upper.isin(config.NON_PRODUCT_CODES)].copy()
    m_prev = record_step("4. Bỏ mã StockCode phi hàng hóa", df, m_prev)

    # Kiểm tra các dòng Quantity < 0 nhưng không phải hóa đơn hủy (C) sau làm sạch
    is_cancel_clean = df["Invoice"].str.upper().str.startswith("C")
    qty_neg_non_cancel_clean = int(((df["Quantity"] < 0) & (~is_cancel_clean)).sum())
    df["IsCancel"] = is_cancel_clean
    df["LineTotal"] = df["Quantity"] * df["Price"]

    # Sắp xếp và lưu dữ liệu đã làm sạch
    print("[4/4] Đang lưu dữ liệu đã làm sạch và báo cáo ...")
    df = df.sort_values(["InvoiceDate", "Invoice", "StockCode"]).reset_index(drop=True)
    clean_csv_path = config.DATA_PROCESSED_DIR / "online_retail_II_clean.csv"
    df.to_csv(clean_csv_path, index=False, encoding="utf-8")

    # Lưu báo cáo các bước làm sạch
    report_df = pd.DataFrame(steps)
    report_csv_path = config.OUTPUTS_DIR / "data_cleaning_report.csv"
    report_df.to_csv(report_csv_path, index=False, encoding="utf-8-sig")

    # Thống kê thêm về phân khúc hóa đơn/khách hàng sau làm sạch
    cust_net = df.groupby("Customer ID")["LineTotal"].sum()
    non_pos_cust = int((cust_net <= 0).sum())
    clean_stats = {
        "rows_clean": int(len(df)),
        "rows_kept_pct": round(len(df) / len(raw) * 100, 2),
        "unique_customers_clean": int(df["Customer ID"].nunique()),
        "unique_invoices_clean": int(df["Invoice"].nunique()),
        "unique_normal_invoices_clean": int(df.loc[~df["IsCancel"], "Invoice"].nunique()),
        "unique_cancel_invoices_clean": int(df.loc[df["IsCancel"], "Invoice"].nunique()),
        "qty_neg_non_cancel_after_clean": qty_neg_non_cancel_clean,
        "customers_with_net_rev_le_zero": non_pos_cust,
        "date_min_clean": str(df["InvoiceDate"].min()),
        "date_max_clean": str(df["InvoiceDate"].max()),
        "net_revenue_clean": round(float(df["LineTotal"].sum()), 2),
        "gross_revenue_clean": round(float(df.loc[~df["IsCancel"], "LineTotal"].sum()), 2),
        "cancel_revenue_clean": round(float(df.loc[df["IsCancel"], "LineTotal"].sum()), 2),
    }

    # Lưu file JSON tổng hợp kết quả làm sạch
    rss_mb = proc.memory_info().rss / (1024 * 1024)
    total_elapsed = time.perf_counter() - t_total_start
    clean_stats["runtime_seconds"] = round(total_elapsed, 2)
    clean_stats["peak_memory_mb"] = round(rss_mb, 2)

    with open(config.OUTPUTS_DIR / "data_cleaning_stats.json", "w", encoding="utf-8") as f:
        json.dump(clean_stats, f, ensure_ascii=False, indent=2)

    # Tạo báo cáo Markdown dễ đọc
    md_lines = [
        "# Báo cáo hồ sơ chất lượng dữ liệu & làm sạch Online Retail II",
        "",
        f"- **Thời gian chạy:** {clean_stats['runtime_seconds']} giây | **Bộ nhớ đỉnh (Python):** {clean_stats['peak_memory_mb']} MB | **Engine:** `{meta['engine']}`",
        f"- **Khoảng ngày gốc:** `{raw_profile['date_min']}` → `{raw_profile['date_max']}`",
        f"- **Chồng lấn giữa 2 sheet:** `{overlap_start}` → `{overlap_end}` ({overlap_rows_s1:,} dòng ở Sheet 1, {overlap_rows_s2:,} dòng ở Sheet 2)",
        "",
        "## 1. Hồ sơ dữ liệu gốc",
        f"- Tổng số dòng: **{raw_profile['total_rows']:,}**",
        f"- Thiếu `Customer ID`: **{raw_profile['missing_values']['Customer ID']:,}** ({raw_profile['missing_pct']['Customer ID']:.2f}%)",
        f"- Thiếu `Description`: **{raw_profile['missing_values']['Description']:,}** ({raw_profile['missing_pct']['Description']:.2f}%)",
        f"- Dòng trùng hoàn toàn: **{raw_profile['exact_duplicate_rows']:,}** ({raw_profile['exact_duplicate_pct']:.2f}%)",
        f"- Dòng thuộc hóa đơn hủy (`C`): **{raw_profile['cancel_invoice_rows']:,}** ({raw_profile['cancel_invoice_pct']:.2f}%)",
        f"- `Price == 0`: **{raw_profile['price_zero_rows']:,}** | `Price < 0`: **{raw_profile['price_negative_rows']:,}**",
        f"- `Quantity < 0` không phải hóa đơn `C`: **{raw_profile['qty_negative_non_cancel_rows']:,}**",
        f"- Số quốc gia: **{raw_profile['unique_countries']}** (UK chiếm {raw_profile['top_5_countries_by_rows'].get('United Kingdom', 0):,} dòng)",
        "",
        "## 2. Tác động từng bước làm sạch",
        "",
        "| Bước | Số dòng còn lại | Số dòng bỏ | % trên gốc | Số hóa đơn | Số khách hàng | Doanh thu ròng (GBP) | Thay đổi DT ròng (GBP) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in steps:
        md_lines.append(
            f"| {s['step']} | {s['rows_remaining']:,} | {s['rows_dropped']:,} | {s['rows_dropped_pct_of_raw']:.2f}% | "
            f"{s['unique_invoices']:,} | {s['unique_customers']:,} | {s['net_revenue']:,.2f} | {s['net_revenue_change']:,.2f} |"
        )
    md_lines.extend([
        "",
        "## 3. Kiểm tra sau làm sạch",
        f"- Còn lại **{clean_stats['rows_clean']:,}** dòng ({clean_stats['rows_kept_pct']}% dữ liệu gốc).",
        f"- Số khách hàng duy nhất: **{clean_stats['unique_customers_clean']:,}** (trong đó {clean_stats['customers_with_net_rev_le_zero']} khách có tổng tiền ròng ≤ 0).",
        f"- Số hóa đơn thường: **{clean_stats['unique_normal_invoices_clean']:,}** | Số hóa đơn hủy (`C`): **{clean_stats['unique_cancel_invoices_clean']:,}**.",
        f"- Dòng `Quantity < 0` nhưng không bắt đầu bằng `C`: **{clean_stats['qty_neg_non_cancel_after_clean']}**.",
        f"- Doanh thu bán hàng (không tính `C`): **{clean_stats['gross_revenue_clean']:,.2f} GBP** | Giá trị hủy: **{clean_stats['cancel_revenue_clean']:,.2f} GBP** | Doanh thu ròng: **{clean_stats['net_revenue_clean']:,.2f} GBP**.",
        f"- Xem thêm danh sách mã `StockCode` nghi phi hàng hóa tại: `outputs/suspect_stockcodes.csv`.",
    ])
    md_path = config.OUTPUTS_DIR / "data_cleaning_summary.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    print("\n=== TÓM TẮT KẾT QUẢ ===")
    print(f"Gốc: {raw_profile['total_rows']:,} dòng | Sạch: {clean_stats['rows_clean']:,} dòng ({clean_stats['rows_kept_pct']}%)")
    print(f"Khách hàng sạch: {clean_stats['unique_customers_clean']:,} | Hóa đơn thường: {clean_stats['unique_normal_invoices_clean']:,} | Hóa đơn hủy: {clean_stats['unique_cancel_invoices_clean']:,}")
    print(f"Doanh thu ròng sạch: {clean_stats['net_revenue_clean']:,.2f} GBP")
    print(f"Thời gian: {clean_stats['runtime_seconds']}s | RAM đỉnh: {clean_stats['peak_memory_mb']} MB")
    print(f"Đã lưu:\n - {clean_csv_path}\n - {report_csv_path}\n - {profile_path}\n - {suspect_codes_path}\n - {md_path}")


if __name__ == "__main__":
    main()
