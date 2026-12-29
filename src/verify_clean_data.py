"""Script tự kiểm chứng dữ liệu đã làm sạch (online_retail_II_clean.csv).

Cách chạy từ thư mục gốc dự án:
    python src/verify_clean_data.py

Script kiểm tra từng tiêu chí chất lượng với nhãn [PASS] / [WARN] / [FAIL]
và in ra các dòng mẫu để bạn tự đối chiếu bằng mắt.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config

CLEAN_PATH = config.DATA_PROCESSED_DIR / "online_retail_II_clean.csv"


def check(label: str, passed: bool, detail: str, warn_only: bool = False) -> bool:
    if passed:
        tag = "[PASS]"
    elif warn_only:
        tag = "[WARN]"
    else:
        tag = "[FAIL]"
    print(f"{tag} {label}: {detail}")
    return passed


def main() -> None:
    if not CLEAN_PATH.exists():
        print(f"Không tìm thấy file: {CLEAN_PATH}")
        sys.exit(1)

    print(f"Đang đọc {CLEAN_PATH} ...")
    df = pd.read_csv(CLEAN_PATH, parse_dates=["InvoiceDate"])
    print(f"Đã nạp: {len(df):,} dòng x {df.shape[1]} cột\n")

    print("=== A. KIỂM TRA BẮT BUỘC (PASS/FAIL) ===")
    all_ok = True

    # 1. Null values
    null_total = int(df.isna().sum().sum())
    all_ok &= check("Không có giá trị thiếu (NaN/null)", null_total == 0, f"tổng null = {null_total}")

    # 2. Exact duplicates
    key_cols = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]
    dup_exact = int(df.duplicated(subset=key_cols).sum())
    all_ok &= check("Không có dòng trùng hoàn toàn", dup_exact == 0, f"số dòng trùng = {dup_exact}")

    # 3. Price > 0
    bad_price = int((df["Price"] <= 0).sum())
    all_ok &= check("Đơn giá luôn dương (Price > 0)", bad_price == 0, f"Price <= 0: {bad_price} | min={df['Price'].min()}, max={df['Price'].max()}")

    # 4. Quantity sign matches IsCancel
    inv_is_c = df["Invoice"].astype(str).str.upper().str.startswith("C")
    mismatch_flag = int((inv_is_c != df["IsCancel"]).sum())
    all_ok &= check("Cột IsCancel khớp tiền tố 'C' của Invoice", mismatch_flag == 0, f"số dòng lệch = {mismatch_flag}")

    bad_norm_qty = int(((~df["IsCancel"]) & (df["Quantity"] <= 0)).sum())
    all_ok &= check("Hóa đơn thường luôn có Quantity > 0", bad_norm_qty == 0, f"số dòng vi phạm = {bad_norm_qty}")

    bad_cancel_qty = int(((df["IsCancel"]) & (df["Quantity"] >= 0)).sum())
    all_ok &= check("Hóa đơn hủy (C) luôn có Quantity < 0", bad_cancel_qty == 0, f"số dòng vi phạm = {bad_cancel_qty}")

    # 5. LineTotal accuracy
    max_diff = float((df["LineTotal"] - df["Quantity"] * df["Price"]).abs().max())
    all_ok &= check("LineTotal = Quantity * Price", max_diff < 1e-6, f"sai lệch tối đa = {max_diff:.2e}")

    # 6. Excluded non-product StockCodes
    sc_upper = df["StockCode"].astype(str).str.strip().str.upper()
    bad_sc = int(sc_upper.isin(config.NON_PRODUCT_CODES).sum())
    all_ok &= check("Không còn mã StockCode phi hàng hóa trong config", bad_sc == 0, f"số dòng còn sót = {bad_sc}")

    # 7. Invoice format (6 digits, optional leading C)
    bad_inv = int((~df["Invoice"].astype(str).str.replace("^C", "", regex=True).str.match(r"^\d{6}$")).sum())
    all_ok &= check("Định dạng Invoice chuẩn 6 chữ số (+C nếu hủy)", bad_inv == 0, f"số dòng sai định dạng = {bad_inv}")

    # 8. Overlap date window (2010-12-01..2010-12-09) has no dup across sheets
    ov = df[(df["InvoiceDate"] >= "2010-12-01") & (df["InvoiceDate"] < "2010-12-10")]
    ov_dup = int(ov.duplicated(subset=key_cols).sum())
    all_ok &= check("Vùng giao nhau 2 sheet (01–09/12/2010) không bị trùng", ov_dup == 0, f"{len(ov):,} dòng trong vùng giao, trùng = {ov_dup}")

    # 9. Date coverage for Phase 3 windows
    dt_min, dt_max = df["InvoiceDate"].min(), df["InvoiceDate"].max()
    obs1_ok = dt_min <= pd.Timestamp("2009-12-01 23:59:59")
    val_end = pd.Timestamp(config.T0_2) + pd.Timedelta(days=config.VAL_DAYS)
    val_ok = dt_max >= val_end
    all_ok &= check("Bao phủ đủ mốc thời gian Quan sát 1 → Kiểm tra", obs1_ok and val_ok, f"từ {dt_min} đến {dt_max} (cần >= {val_end})")

    print("\n=== B. CẢNH BÁO NGHIỆP VỤ (NÊN BIẾT KHI LÀM GIAI ĐOẠN 3) ===")
    dup_no_desc = int(df.duplicated(subset=[c for c in key_cols if c != "Description"]).sum())
    check("Dòng trùng nếu bỏ qua cột Description", dup_no_desc == 0, f"{dup_no_desc} dòng", warn_only=True)

    non_std_sc = df[~sc_upper.str.match(r"^\d{5}[A-Z]{0,2}$")]
    check(
        "Mã StockCode không theo mẫu 5 số + 0-2 chữ",
        len(non_std_sc) == 0,
        f"{len(non_std_sc)} dòng: {non_std_sc['StockCode'].value_counts().to_dict()}",
        warn_only=True,
    )

    cust_norm_inv = df[~df["IsCancel"]].groupby("Customer ID")["Invoice"].nunique()
    only_cancel_custs = sorted(set(df["Customer ID"].unique()) - set(cust_norm_inv.index))
    check(
        "Khách hàng chỉ có hóa đơn hủy (F = 0)",
        len(only_cancel_custs) == 0,
        f"{len(only_cancel_custs)} khách (ví dụ: {only_cancel_custs[:5]})",
        warn_only=True,
    )

    cust_net = df.groupby("Customer ID")["LineTotal"].sum()
    non_pos_cust = cust_net[cust_net <= 0]
    check(
        "Khách hàng có tổng tiền ròng M <= 0",
        len(non_pos_cust) == 0,
        f"{len(non_pos_cust)} khách (trong đó M < 0: {int((cust_net < 0).sum())})",
        warn_only=True,
    )

    print("\n=== C. MẪU DỮ LIỆU ĐỂ BẠN TỰ XEM BẰNG MẮT ===")
    cols_show = ["Invoice", "StockCode", "Description", "Quantity", "Price", "LineTotal", "InvoiceDate", "Customer ID", "IsCancel"]
    print("\n1) 5 dòng mua hàng thường đầu tiên:")
    print(df[~df["IsCancel"]][cols_show].head(5).to_string(index=False))

    print("\n2) 5 dòng hóa đơn hủy (C) đầu tiên:")
    print(df[df["IsCancel"]][cols_show].head(5).to_string(index=False))

    print("\n3) 5 dòng có giá trị |LineTotal| lớn nhất (kiểm tra ngoại lai mua sỉ/mua rồi hủy):")
    top_idx = df["LineTotal"].abs().nlargest(5).index
    print(df.loc[top_idx, cols_show].to_string(index=False))

    print("\n4) 5 khách hàng có tổng tiền ròng thấp nhất (âm nhiều nhất):")
    print(cust_net.nsmallest(5).round(2).to_string())

    print("\n5) Kiểm tra độ lệch khi so với dữ liệu có chứa 'Next Day Carriage' (23444):")
    desc_check = df[df["Description"].str.contains("Next Day Carriage", case=False, na=False)]
    print(f"Số dòng chứa 'Next Day Carriage': {len(desc_check)}")

    print("\n=== KẾT LUẬN ===")
    if all_ok:
        print("Tất cả kiểm tra bắt buộc đều [PASS]. Các mục [WARN] là đặc điểm nghiệp vụ thực tế của dữ liệu, đã được ghi nhận cho Giai đoạn 3.")
    else:
        print("CÓ MỤC [FAIL] — vui lòng kiểm tra lại các dòng báo lỗi ở trên.")


if __name__ == "__main__":
    main()
