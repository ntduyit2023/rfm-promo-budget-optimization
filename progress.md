# Nhật ký tiến trình (PROGRESS)

File này lưu vết chi tiết từng bước thực hiện, quyết định thiết kế và các số liệu kiểm chứng của đề tài.

---

## 2026-12-29 — Khởi tạo & Khảo sát ban đầu
- Đã đọc và phân tích 3 tài liệu gốc:
  - `report/main.tex` (388 dòng, bản khung XeLaTeX, 10 bảng kết quả cần điền số liệu từ `tong` đến `ca`)
  - `motadetai.txt` (mô tả đề tài & Tóm tắt/Abstract song ngữ)
  - `dataset/online_retail_II.xlsx` (45.622.278 bytes, 2 sheet: `Year 2009-2010` có 525.461 dòng dữ liệu, `Year 2010-2011` có 541.910 dòng dữ liệu; tổng đúng **1.067.371** dòng).
- Ghi nhận môi trường máy:
  - OS: Windows
  - CPU: 13th Gen Intel(R) Core(TM) i5-13420H
  - RAM: 15,7 GB
  - Python: 3.14.6 (`pandas`, `numpy`, `scipy`, `matplotlib`, `seaborn` đã có; `xelatex` MiKTeX đã có)
- Tạo `task.md` và `progress.md`.
- **Tiếp theo:** Triển khai Giai đoạn 1 (cài `openpyxl`, `python-calamine`, tạo cấu trúc thư mục & `src/config.py`) và Giai đoạn 2 (khảo sát chất lượng dữ liệu gốc & chạy pipeline làm sạch).

---

## 2026-12-29 — Hoàn tất Giai đoạn 1 (Môi trường & cấu hình)
- Cài đặt thành công `openpyxl`, `python-calamine`, `psutil` (`pyarrow` chưa cài, lưu dữ liệu sạch dạng CSV).
- Tạo cấu trúc thư mục: `src/`, `data_processed/`, `outputs/`, `excel/`, `figures/`.
- Tạo `src/config.py` lưu toàn bộ tham số mặc định (mốc ngày cắt $T_0^{(1)} = \text{2010-12-01}$, $T_0^{(2)} = \text{2011-09-01}$, biên lợi nhuận gộp 30%, $\kappa_j \in \{0.2, 0.4, 0.6\}$, $d_j \in \{5\%, 10\%, 15\%\}$, $a = 0.0$, $B \in \{1\%, 2\%, 4\%\}$, `seed = 42`, danh sách mã `StockCode` phi hàng hóa).

---

## 2026-12-29 — Hoàn tất Giai đoạn 2 (Hồ sơ chất lượng & làm sạch dữ liệu)
- Viết và chạy `src/clean_data.py` (engine `calamine`, thời gian chạy **64,18 giây**, bộ nhớ RSS **621,54 MB**).
  - *Lưu ý kỹ thuật:* lần chạy đầu dùng `tracemalloc` quá chậm nên đã chuyển sang `psutil.Process().memory_info().rss` và chạy unbuffered (`python -u`).
- Phát hiện quan trọng trong dữ liệu gốc (`1.067.371` dòng, `2009-12-01 07:45` → `2011-12-09 12:50`):
  - **2 sheet chồng lấn hoàn toàn** từ `2010-12-01 08:26` đến `2010-12-09 20:01` (`22.523` dòng ở mỗi sheet).
  - Thiếu `Customer ID`: `243.007` dòng (`22,77%`).
  - Thiếu `Description`: `4.382` dòng (`0,41%`).
  - Dòng trùng hoàn toàn: `34.335` dòng (`3,22%`).
  - Hóa đơn hủy (`C`): `19.494` dòng (`1,83%`).
  - `Price == 0`: `6.202` dòng; `Price < 0`: `5` dòng; `Quantity < 0` không phải hóa đơn `C`: `3.457` dòng.
  - 43 quốc gia (UK chiếm `981.330` dòng).
- Kết quả từng bước làm sạch (`outputs/data_cleaning_report.csv`):
  - `0. Dữ liệu gốc (gộp 2 sheet)`: `1.067.371` dòng | DT ròng `19.287.250,57` GBP
  - `1. Bỏ dòng trùng hoàn toàn`: `1.033.036` dòng (`-34.335`, `-3,22%`) | DT ròng `18.855.533,70` GBP (`-431.716,87`)
  - `2. Bỏ dòng thiếu Customer ID`: `797.885` dòng (`-235.151`, `-22,03%`) | DT ròng `16.289.991,29` GBP (`-2.565.542,41`)
  - `3. Bỏ dòng có Price <= 0`: `797.815` dòng (`-70`, `-0,01%`) | DT ròng `16.289.991,29` GBP (`0,00`)
  - `4. Bỏ mã StockCode phi hàng hóa`: `794.165` dòng (`-3.650`, `-0,34%`) | DT ròng `16.358.629,29` GBP (`+68.638,00`)
- Sau làm sạch (`data_processed/online_retail_II_clean.csv`):
  - **794.165 dòng** (`74,4%` dữ liệu gốc), **5.875 khách hàng** (trong đó `40` khách có tổng tiền ròng ≤ 0).
  - **36.594 hóa đơn thường**, **7.282 hóa đơn hủy (`C`)**, **0 dòng** `Quantity < 0` không bắt đầu bằng `C`.
  - Doanh thu bán hàng (không tính `C`): `17.068.582,72` GBP | Giá trị hủy: `-709.953,43` GBP | Doanh thu ròng: `16.358.629,29` GBP.
- Lưu ý cần rà soát nếu muốn tinh chỉnh:
  - Mã `GIFT_0001_*` (gift voucher, ~100 dòng) hiện chưa đưa vào danh sách loại trừ; `PADS` (19 dòng) đã đưa vào loại trừ. Chi tiết xem `outputs/suspect_stockcodes.csv`.
- **Tiếp theo:** Giai đoạn 3 — tính RFM, kiểm tra bảng quyết định 27 tổ hợp, ước lượng $n_s, q_s, v_s$ và kiểm chứng CH1/H1.

---

## 2026-12-29 — Audit sâu & tinh chỉnh làm sạch (loại `23444`)
- Audit toàn diện `online_retail_II_clean.csv` xác nhận:
  - 0 giá trị null, 0 dòng trùng hoàn toàn (2 dòng trùng nếu bỏ `Description`).
  - 0 `Price <= 0`, 0 hóa đơn thường có `Quantity <= 0`, 0 hóa đơn hủy có `Quantity >= 0`.
  - 0 mã hóa đơn sai chuẩn 6 chữ số (bỏ tiền tố `C`); chuỗi thời gian liên tục 25 tháng (`2009-12` → `2011-12-09`).
- Phát hiện và bổ sung loại bỏ **`StockCode = 23444` (`Next Day Carriage`, 80 dòng)** vào `NON_PRODUCT_CODES` trong `src/config.py`.
- Chạy lại `src/clean_data.py` (**58,0 giây**, RAM RSS **620,63 MB**):
  - Dữ liệu sạch cuối cùng: **794.085 dòng** (`74,4%` gốc), **5.875 khách hàng**, **36.594 hóa đơn thường**, **7.281 hóa đơn hủy**, doanh thu ròng **16.357.444,29 GBP** (giảm 80 dòng và 1.185,00 GBP so với trước khi bỏ `23444`).
- Các đặc điểm nghiệp vụ được giữ nguyên và ghi nhận để xử lý/kiểm tra ở Giai đoạn 3:
  - 23 khách chỉ có hóa đơn hủy (`F = 0`), 41 khách có tổng tiền ròng `M <= 0` (trong đó 30 khách `M < 0`).
  - Khách mua sỉ & cặp mua–hủy cực lớn (`16446`, `12346`, top 10 khách chiếm 16,26% DT ròng).
- **Trạng thái:** Tạm dừng sau Giai đoạn 2, chờ xác nhận để bắt đầu Giai đoạn 3.
