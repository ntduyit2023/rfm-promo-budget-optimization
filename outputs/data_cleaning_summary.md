# Báo cáo hồ sơ chất lượng dữ liệu & làm sạch Online Retail II

- **Thời gian chạy:** 58.0 giây | **Bộ nhớ đỉnh (Python):** 620.63 MB | **Engine:** `calamine`
- **Khoảng ngày gốc:** `2009-12-01 07:45:00` → `2011-12-09 12:50:00`
- **Chồng lấn giữa 2 sheet:** `2010-12-01 08:26:00` → `2010-12-09 20:01:00` (22,523 dòng ở Sheet 1, 22,523 dòng ở Sheet 2)

## 1. Hồ sơ dữ liệu gốc
- Tổng số dòng: **1,067,371**
- Thiếu `Customer ID`: **243,007** (22.77%)
- Thiếu `Description`: **4,382** (0.41%)
- Dòng trùng hoàn toàn: **34,335** (3.22%)
- Dòng thuộc hóa đơn hủy (`C`): **19,494** (1.83%)
- `Price == 0`: **6,202** | `Price < 0`: **5**
- `Quantity < 0` không phải hóa đơn `C`: **3,457**
- Số quốc gia: **43** (UK chiếm 981,330 dòng)

## 2. Tác động từng bước làm sạch

| Bước | Số dòng còn lại | Số dòng bỏ | % trên gốc | Số hóa đơn | Số khách hàng | Doanh thu ròng (GBP) | Thay đổi DT ròng (GBP) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0. Dữ liệu gốc (gộp 2 sheet) | 1,067,371 | 0 | 0.00% | 53,628 | 5,942 | 19,287,250.57 | 0.00 |
| 1. Bỏ dòng trùng hoàn toàn | 1,033,036 | 34,335 | 3.22% | 53,628 | 5,942 | 18,855,533.70 | -431,716.87 |
| 2. Bỏ dòng thiếu Customer ID | 797,885 | 235,151 | 22.03% | 44,876 | 5,942 | 16,289,991.29 | -2,565,542.41 |
| 3. Bỏ dòng có Price <= 0 | 797,815 | 70 | 0.01% | 44,870 | 5,939 | 16,289,991.29 | 0.00 |
| 4. Bỏ mã StockCode phi hàng hóa | 794,085 | 3,730 | 0.35% | 43,875 | 5,875 | 16,357,444.29 | 67,453.00 |

## 3. Kiểm tra sau làm sạch
- Còn lại **794,085** dòng (74.4% dữ liệu gốc).
- Số khách hàng duy nhất: **5,875** (trong đó 41 khách có tổng tiền ròng ≤ 0).
- Số hóa đơn thường: **36,594** | Số hóa đơn hủy (`C`): **7,281**.
- Dòng `Quantity < 0` nhưng không bắt đầu bằng `C`: **0**.
- Doanh thu bán hàng (không tính `C`): **17,067,382.72 GBP** | Giá trị hủy: **-709,938.43 GBP** | Doanh thu ròng: **16,357,444.29 GBP**.
- Xem thêm danh sách mã `StockCode` nghi phi hàng hóa tại: `outputs/suspect_stockcodes.csv`.