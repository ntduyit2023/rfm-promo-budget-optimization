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

---

## 2026-12-30 — Hoàn tất Giai đoạn 3 (Phân khúc RFM & kiểm chứng CH1/H1)
- Chốt các biên kỹ thuật từ dữ liệu thực tế (khi bài báo không nêu chi tiết):
  - `q33(F) = 1` ở cả hai giai đoạn → dùng `F <= q33` (`F = 1`) là 1 điểm, `q33 < F < q67` là 2 điểm, `F >= q67` là 3 điểm.
  - Loại khách chỉ có đơn hủy (`F = 0`: `28` ở Obs1, `17` ở Obs2); giữ khách `F >= 1` kể cả `M <= 0` (`13` ở Obs1, `14` ở Obs2).
  - Mua lại 90 ngày = có `>= 1` hóa đơn thường; `v_s` = tổng tiền ròng 90 ngày của người mua lại × `0.30`.
- Viết và chạy `src/rfm_segmentation.py`:
  - **Bảng quyết định 27 tổ hợp** (`outputs/rfm_decision_table_27.csv`): phủ đủ **27/27** tổ hợp (`Bình thường`: 14, `Nguy cơ rời bỏ`: 5, `Trung thành`: 3, `Mới`: 3, `Không ưu tiên`: 2). Duy nhất tổ hợp `113` chạm cả Luật 2 & Luật 4, giải quyết theo thứ tự ưu tiên → *Nguy cơ rời bỏ*.
  - **Quy mô khớp 100%:** Obs1 có **4.239 khách** (`q67(F)=4, q33(M)=382,74, q67(M)=1.208,18`), Obs2 có **4.324 khách** (`q67(F)=3, q33(M)=372,80, q67(M)=1.071,32`).
  - **Kết quả 5 nhóm (Est vs Val):**
    - *Trung thành:* `n_est=900` (`21,23%` KH, `61,40%` DT) | `q_est=0,6678` | `q_val=0,8179` | `v_est=438,59` | `v_val=746,05` | `|Δq|=0,1501`
    - *Nguy cơ rời bỏ:* `n_est=241` (`5,69%` KH, `6,91%` DT) | `q_est=0,3112` | `q_val=0,5444` | `v_est=155,90` | `v_val=229,08` | `|Δq|=0,2332`
    - *Mới:* `n_est=268` (`6,32%` KH, `1,34%` DT) | `q_est=0,2239` | `q_val=0,4492` | `v_est=135,08` | `v_val=423,84` | `|Δq|=0,2253`
    - *Bình thường:* `n_est=2.075` (`48,95%` KH, `27,96%` DT) | `q_est=0,2973` | `q_val=0,5328` | `v_est=174,33` | `v_val=232,01` | `|Δq|=0,2355`
    - *Không ưu tiên:* `n_est=755` (`17,81%` KH, `2,40%` DT) | `q_est=0,0715` | `q_val=0,2403` | `v_est=128,92` | `v_val=139,66` | `|Δq|=0,1687`
  - **CH1 & H1:** `MAE(q_s) = 0,2026` (20,26 điểm % — do mùa vụ giữa Đông/sau Noel và mùa cao điểm Thu/trước Noel). **Thứ tự giữ nguyên tuyệt đối 10/10 cặp** (`Trung thành > Nguy cơ rời bỏ > Bình thường > Mới > Không ưu tiên`) → **H1 = ỦNG HỘ**.
  - Nhóm ổn định nhất: *Trung thành*; thay đổi nhiều nhất: *Bình thường*; CI 95% rộng nhất: *Nguy cơ rời bỏ*.
- **Phát hiện ngoại lai thú vị cho Case Study / Thảo luận:**
  - Khách `14096` thuộc nhóm *Mới* (`311`) ở Obs2 (`R=1, F=1, M=10,67 GBP`) nhưng trong kỳ Val (`09–11/2011`) mua `15` đơn trị giá `45.911,04 GBP` (`13.773,31 GBP` lợi nhuận gộp), kéo trung bình `v_val` của nhóm *Mới* lên `423,84 GBP` (trong khi trung vị là `110,26 GBP`).
- **Tiếp theo:** Giai đoạn 4 — xây dựng mô hình LP (Python + Excel Solver) và kiểm chứng ví dụ nhỏ tính tay đến 4 chữ số thập phân.

---

## 2026-12-30 — Hoàn tất Giai đoạn 4 (Mô hình LP & file Excel Solver)
- **Tham số đã chốt:**
  - `a = 0.0` GBP (khớp Mệnh đề 1 trong `report/main.tex`).
  - `AOV` để tính $d_j \in \{5\%, 10\%, 15\%\}$: dùng `AOV` riêng từng nhóm giai đoạn ước lượng (`avg_order_val_est`). *(Ghi chú đối chiếu: nếu dùng AOV chung `457,97 GBP`, 4/5 nhóm có `g_sj < 0` ở cả 3 mức do khách mua sỉ kéo cao trung bình.)*
  - Ngân sách $B$: tính theo tổng doanh thu ròng toàn bộ giai đoạn ước lượng (`1.453.342,43 GBP`).
- **Kiểm chứng ví dụ nhỏ tính tay (2×2, `B = 600`):**
  - `Z*`: Python = `1.547,692308` | Tính tay = `1.547,692308` (`diff = 0.00e+00`)
  - `λ*`: Python = `2,076923` | Tính tay = `2,076923` (`diff = 1.33e-15`)
- **Kết quả LP thật (15 biến, 6 ràng buộc — `9/15` cặp `g_sj > 0`, loại `6` cặp `g_sj <= 0`):**
  - **`B = 1%` (`14.533,42 GBP`):** `Z* = 2.230,6501 GBP` | chi `14.533,4243` | slack `0` | **`λ = 0,143081`** | `0,0025s`
  - **`B = 2%` (`29.066,85 GBP`):** `Z* = 4.184,2502 GBP` | chi `29.066,8486` | slack `0` | **`λ = 0,133924`** | `0,0021s`
  - **`B = 4%` (`58.133,70 GBP`):** `Z* = 4.556,0163 GBP` | chi `48.139,0125` | slack `9.994,6847` | **`λ = 0,000000`** | `0,0029s`
  - Giá bóng **không tăng** (`0,143081 → 0,133924 → 0,000000`), ủng hộ sơ bộ **H3** / Mệnh đề 2.
- **Phân bổ tối ưu tại `B = 2%`:**
  - *Bình thường (5%):* `2.075,00` khách (`1.892,03 GBP` lợi nhuận)
  - *Trung thành (5%):* `800,85` khách (`1.840,66 GBP` lợi nhuận)
  - *Mới (5%):* `268,00` khách (`251,30 GBP` lợi nhuận)
  - *Không ưu tiên (5%):* `755,00` khách (`200,25 GBP` lợi nhuận)
  - *Nguy cơ rời bỏ:* `0` khách (`g_sj <= 0` ở cả 3 mức).
- **Đã xuất Excel đối chiếu:** `excel/promo_lp_solver.xlsx` (3 sheet công thức sống: `LP_Model_Real`, `HandCheck_2x2`, `Budget_Compare`).
- **Tiếp theo:** Giai đoạn 5 — chạy toàn bộ thực nghiệm (so sánh 4 phương án, ablation, quét mịn giá bóng, hối tiếc, Monte Carlo 1.000 lần, đo thời gian/bộ nhớ, case study 3 khách hàng).

---

## 2026-12-30 — Hoàn tất Giai đoạn 5 (Chạy toàn bộ thực nghiệm)
- Viết và chạy `src/run_experiments.py` (không phụ thuộc `tabulate`), sinh đầy đủ số liệu cho cả 10 bảng trong `report/main.tex` (`outputs/phase5_summary.md` và các file `exp_*.csv`, `hypotheses_summary.json`).
- **Quy tắc 3 phương án đối sánh:** *Chia đều* (mức `10%` đều cho mọi nhóm), *Ưu tiên trung thành* (ưu tiên *Trung thành* mức `10%`, dư chia đều mức `10%`), *Ưu tiên nguy cơ rời bỏ* (ưu tiên *Nguy cơ rời bỏ* mức `10%`, dư chia đều mức `10%`).
- **Kết quả chính:**
  - **Bảng `tong` (CH2, H2):** LP thắng tuyệt đối ở cả `3/3` mức ngân sách (`1%`, `2%`, `4%`) cả trong mẫu (Est) lẫn ngoài mẫu (Val). Tại `B = 2%`:
    - Est: LP **`4.184,25`** vs Chia đều `1.077,33` (**+288,4%**), Ưu tiên trung thành `1.959,65`, Ưu tiên nguy cơ rời bỏ `746,03`.
    - Val: LP **`6.649,71`** vs Chia đều `2.770,40` (**+140,0%**), Ưu tiên trung thành `1.713,19`, Ưu tiên nguy cơ rời bỏ `2.311,91`.
  - **Bảng `gb` (CH3, H3):** giá bóng cơ sở giảm từ `0,1431` (`1%`) → `0,1339` (`2%`) → `0,0000` (`4%`). Điểm bão hòa `λ = 0`: **`3,35%` DT kỳ Est**. Kịch bản `κ×0,5` bão hòa ngay từ `0,05%` (mọi `g_sj <= 0`). Kịch bản `κ×1,5` vẫn có `λ = 0,2106` ở `B = 4%`.
  - **Bảng `ht` (Minimax Regret, `B = 2%`):** LP có hối tiếc lớn nhất **`0,00 GBP`** (Chia đều: `5.798,97`; Ưu tiên trung thành: `3.645,67`; Ưu tiên nguy cơ rời bỏ: `6.342,77`).
  - **Bảng `tke` (Monte Carlo 1.000 lần, `seed = 42`):**
    - LP vs Chia đều: `Δ̄ = +3.038,05`, CI 95% `[561,13; 5.682,40]`, thắng **`100,0%`** (không chứa 0).
    - LP vs Ưu tiên trung thành: `Δ̄ = +2.165,65`, CI 95% `[405,86; 4.178,60]`, thắng **`99,3%`** (không chứa 0).
    - LP vs Ưu tiên nguy cơ rời bỏ: `Δ̄ = +3.369,90`, CI 95% `[654,93; 6.231,05]`, thắng **`100,0%`** (không chứa 0).
  - **Bảng `bo` (Ablation, `B = 2%`, Val):**
    - Thay 5 nhóm RFM bằng 3 nhóm theo `M` giảm **`-24,84%`** (`4.997,83 GBP`).
    - *Lưu ý trung thực cho Thảo luận:* trên Val, *Bỏ phân nhóm* (`21.886,24 GBP`) và *Chỉ 1 mức 10%* (`8.552,74 GBP`) cao hơn quy trình đầy đủ (`6.649,71 GBP`) vì kỳ Val (Thu/trước Giáng sinh) có `q_val` và `v_val` tăng vọt theo mùa vụ so với kỳ Est (Đông/sau Noel), khiến các phương án chi voucher lớn hơn (`10%–15%`) tình cờ hưởng lợi đột biến từ mùa cao điểm.
  - **Bảng `tg` (Hiệu năng):** Đọc & làm sạch `58,0s` (`620,63 MB`); Tính RFM `0,32s` (`142,55 MB`); Ước lượng tham số `0,78s` (`142,55 MB`); Giải 1 bài LP **`0,00358s`** (`123,59 MB`); Monte Carlo 1.000 lần **`0,0076s`** (`123,59 MB`).
  - **Bảng `ca` (3 khách minh họa):** `12378` (*Nguy cơ rời bỏ*, `113`, không ưu đãi, không mua lại), `12402` (*Trung thành*, `332`, ưu đãi 5%, có mua lại `195,60 GBP`), `14096` (*Mới*, `311` ở Obs2, ngoại lai mua sỉ kỳ Val `45.911,04 GBP`).
  - **Bảng `gt`:** **H1** `10/10` (**Ủng hộ**) | **H2** `3/3` (**Ủng hộ**) | **H3** `0,1431; 0,1339; 0,0000` (**Ủng hộ**).
- **Tiếp theo:** Giai đoạn 6 — vẽ biểu đồ vào `figures/`, điền toàn bộ `\so{}` / `\dien{...}` vào `report/main.tex`, đồng bộ `motadetai.txt`, biên dịch XeLaTeX 2 lần và kiểm tra PDF cuối cùng.

---

## 2026-12-30 — Hoàn tất Giai đoạn 6 (Biểu đồ, hoàn thiện bài báo & biên dịch PDF)
- Viết và chạy `src/make_figures.py`, xuất 4 biểu đồ vector (`.pdf`) và xem nhanh (`.png`) vào `figures/`:
  - `fig_qs_stability.pdf/.png`
  - `fig_profit_shadow_curve.pdf/.png`
  - `fig_allocation_b2.pdf/.png`
  - `fig_montecarlo_delta.pdf/.png`
- Điền toàn bộ số liệu thực nghiệm, nhận định, thảo luận mùa vụ/ngoại lai (`14096`), thông tin cấu hình máy và link GitHub vào `report/main.tex` (đã chèn đủ 4 hình).
- Đồng bộ `motadetai.txt` khớp hoàn toàn với Tóm tắt & Abstract trong `report/main.tex`.
- Biên dịch `report/main.tex` bằng `xelatex` 2 lần:
  - Kết quả: **`report/main.pdf` (15 trang)**, **0 lỗi, 0 warning, 0 tham chiếu `??`, 0 tràn bảng**.
- Còn duy nhất dòng phân công tác giả **CRediT** (dòng 382 `report/main.tex`) để nhóm tự điền tên theo đóng góp thực tế trước khi nộp.
