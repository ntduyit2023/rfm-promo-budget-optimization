# Kế hoạch thực hiện đề tài (TASK)

> **Hướng dẫn cho người / IDE Agent tiếp nhận:** Đọc file này cùng `progress.md` và `report/main.tex` trước khi triển khai. Mọi số liệu đầu ra phải được sinh từ script trong `src/`, lưu vào `outputs/` hoặc `figures/`, rồi mới điền vào `report/main.tex`. Sau mỗi giai đoạn, cập nhật trạng thái `[x]` tại đây và ghi nhật ký kết quả vào `progress.md`.

---

## 0. Thông tin chung & bối cảnh nhanh

- **Tên đề tài:** Tối ưu phân bổ ngân sách ưu đãi theo phân khúc khách hàng RFM bằng quy hoạch tuyến tính
- **Repository:** `https://github.com/ntduyit2023/rfm-promo-budget-optimization` (nhánh `main`)
- **Dữ liệu gốc:** `dataset/online_retail_II.xlsx` (UCI ID 502, CC BY 4.0, ~43,51 MB, 1.067.371 dòng, 2 sheet) — *không push lên GitHub (`.gitignore`)*
- **Dữ liệu sạch:** `data_processed/online_retail_II_clean.csv` (~78,14 MB, 794.085 dòng) — *không push lên GitHub; tự tái lập bằng `python -u src/clean_data.py`*
- **Báo cáo LaTeX:** `report/main.tex` (biên dịch bằng **XeLaTeX** chạy 2 lần; bản mẫu có 10 bảng kết quả cần điền `\so{}` và `\dien{...}`)
- **Mô tả & Tóm tắt:** `motadetai.txt` (cần đồng bộ lại với `report/main.tex` sau khi có số liệu)
- **Môi trường máy đã ghi nhận:** Windows | CPU `Intel Core i5-13420H` | RAM `15,7 GB` | `Python 3.14.6` | `MiKTeX xelatex`
- **Thư viện Python:** `pandas`, `numpy`, `scipy` (HiGHS qua `scipy.optimize.linprog`), `matplotlib`, `seaborn`, `openpyxl`, `python-calamine`, `psutil`
- **Bản chất bài toán:** **Không train model ML/DL** — dùng Rule-based RFM + ước lượng thống kê mô tả + tối ưu Quy hoạch tuyến tính (LP / Simplex / HiGHS).

### Các tham số cốt lõi (`src/config.py`)

| Tham số | Giá trị mặc định | Ghi chú |
|---|---|---|
| Quan sát 1 → Ước lượng | `[2009-12-01, 2010-12-01)` → 90 ngày sau | $T_0^{(1)} = \text{2010-12-01}$ (`2010-12-01` → `2011-02-28`) |
| Quan sát 2 → Kiểm tra | `[2010-09-01, 2011-09-01)` → 90 ngày sau | $T_0^{(2)} = \text{2011-09-01}$ (`2011-09-01` → `2011-11-29`) |
| Biên lợi nhuận gộp | `0.30` (30%) | Áp dụng chung mọi mặt hàng |
| Mức ưu đãi $d_j$ | `5%`, `10%`, `15%` giá trị đơn trung bình | Xem mục "Điểm cần chốt" bên dưới |
| Độ nhạy $\kappa_j$ | `0.2`, `0.4`, `0.6` | Ứng với 3 mức ưu đãi; what-if nhân `{0.5, 1.0, 1.5}` |
| Chi phí gửi thông điệp $a$ | `0.0` GBP | Mặc định khớp Mệnh đề 1 (có thể chốt lại nếu muốn) |
| Ngân sách $B$ | `1%`, `2%`, `4%` doanh thu giai đoạn ước lượng | Cần quét mịn thêm để tìm điểm bão hòa $\lambda = 0$ |
| Monte Carlo | `1.000` lần, `seed = 42` | $q_s \sim \mathcal{N}(\hat{q}_s, \text{SE}_s^2)$ cắt `[0, 1]`, nhân $\kappa \sim U(0.5, 1.5)$ |

### Các điểm đã chốt cho Giai đoạn 3–4
- [x] **Chi phí gửi thông điệp $a$:** `0.0` GBP (khớp Mệnh đề 1 trong `report/main.tex`).
- [x] **Cơ sở tính $d_j$ (`5%, 10%, 15%`):** theo `AOV` riêng từng nhóm giai đoạn ước lượng (`avg_order_val_est`), vì AOV chung (`457,97 GBP`) bị khách mua sỉ kéo cao làm 4/5 nhóm có $g_{sj} < 0$.
- [x] **Ngân sách $B$:** theo tổng doanh thu ròng toàn bộ giai đoạn ước lượng (`1.453.342,43 GBP` → `B=1%: 14.533,42`, `B=2%: 29.066,85`, `B=4%: 58.133,70` GBP).
- [x] **Cách chia phân vị `F, M` & xử lý `F = 0` / `M <= 0`:** `F <= q33` (`F = 1`) → 1đ; loại khách chỉ có đơn hủy (`F = 0`), giữ `F >= 1` kể cả `M <= 0`.
- [ ] **Quy tắc 3 phương án đối sánh (*Chia đều*, *Ưu tiên trung thành*, *Ưu tiên nguy cơ rời bỏ*):** cần chốt khi bắt đầu Giai đoạn 5 (mặc định: áp mức ưu đãi cố định `10%` hoặc mức tốt nhất trong `{5%, 10%, 15%}`).

---

## Giai đoạn 1: Chốt thiết kế thực nghiệm & chuẩn bị môi trường (HOÀN TẤT)
- [x] Khảo sát `report/main.tex`, `motadetai.txt` và cấu trúc `dataset/online_retail_II.xlsx`
- [x] Cài đặt gói đọc/ghi dữ liệu Excel (`openpyxl`, `python-calamine`) và `psutil`
- [x] Thiết lập cấu trúc thư mục (`src/`, `outputs/`, `data_processed/`, `excel/`, `figures/`)
- [x] Tạo `src/config.py` lưu toàn bộ tham số mặc định và danh sách `NON_PRODUCT_CODES`
- [x] Tạo `.gitignore`, `README.md` và push lên GitHub (commit `0a49439`)

---

## Giai đoạn 2: Kiểm tra chất lượng & làm sạch dữ liệu (HOÀN TẤT)
- [x] Nạp 2 sheet `online_retail_II.xlsx` bằng engine `calamine` (tổng 1.067.371 dòng)
- [x] Phát hiện & loại trùng lặp vùng giao nhau `2010-12-01` → `2010-12-09` (22.523 dòng ở mỗi sheet)
- [x] Lập hồ sơ chất lượng dữ liệu gốc (`outputs/data_profile_raw.json`, `outputs/suspect_stockcodes.csv`)
- [x] Viết & chạy `src/clean_data.py` theo 4 quy tắc làm sạch (đã bổ sung loại `23444` — `Next Day Carriage`, 80 dòng)
- [x] Xuất dữ liệu sạch `data_processed/online_retail_II_clean.csv` (**794.085 dòng**, 74,4% gốc, **5.875 khách hàng**, **36.594 hóa đơn thường**, **7.281 hóa đơn hủy**, DT ròng **16.357.444,29 GBP**)
- [x] Xuất báo cáo tác động từng bước (`outputs/data_cleaning_report.csv`, `outputs/data_cleaning_summary.md`)
- [x] Viết script tự kiểm chứng `src/verify_clean_data.py` — **11/11 `[PASS]`**, 4 `[WARN]` nghiệp vụ đã ghi nhận

> **Lưu ý:** `src/verify_clean_data.py` hiện chưa commit/push lên GitHub — có thể commit cùng Giai đoạn 3.

---

## Giai đoạn 3: Phân khúc RFM & Ước lượng tham số nhóm (HOÀN TẤT)

- **Input:** `data_processed/online_retail_II_clean.csv`, `src/config.py`
- **Script đã tạo:** `src/rfm_segmentation.py`
- **Output đã tạo:**
  - `outputs/rfm_decision_table_27.csv` (bảng quyết định 27 tổ hợp $3 \times 3 \times 3$)
  - `outputs/rfm_customers_obs1.csv` & `outputs/rfm_customers_obs2.csv` (bảng $R, F, M$, điểm 1–3, nhóm, cờ mua lại 90 ngày, doanh thu 90 ngày của từng khách)
  - `outputs/rfm_segment_summary.csv` ($n_s$, tỷ trọng khách, tỷ trọng doanh thu, $q_s$ ước lượng, $\text{SE}_s$, CI 95%, $q_s$ thực tế, $v_s$ ước lượng, $v_s$ thực tế)
  - `outputs/ch1_h1_results.json` & `outputs/rfm_summary.md`
- **Công việc cụ thể:**
  - [x] Cài đặt hàm `compute_rfm_period` chỉ lấy khách có $F \ge 1$ (loại 28 khách chỉ có đơn hủy ở Obs1, 17 khách ở Obs2; giữ khách $F \ge 1$ kể cả $M \le 0$)
  - [x] Chấm điểm 1–3 (`R < 30 -> 3`, `30..90 -> 2`, `> 90 -> 1`; `F <= q33 -> 1` do `q33(F) = 1`; `M < q33 -> 1`)
  - [x] Áp luật phân 5 nhóm theo đúng thứ tự ưu tiên trong `report/main.tex`
  - [x] Sinh và kiểm tra tự động bảng quyết định **27/27 tổ hợp** (duy nhất tổ hợp `113` chạm Luật 2 & Luật 4, giải quyết theo thứ tự ưu tiên → *Nguy cơ rời bỏ*)
  - [x] Ước lượng `n_s`, `q_s`, `SE_s`, `CI95`, `v_s` cho cả Cặp 1 (Ước lượng) và Cặp 2 (Kiểm tra)
  - [x] Kiểm tra ngoại lai: `12346` tự triệt tiêu về `0`, `16446` ngoài cửa sổ; phát hiện khách `14096` (nhóm *Mới* ở Obs2 với 1 đơn 10,67 GBP nhưng mua 15 đơn = 45.911,04 GBP trong Val) kéo `v_val` của *Mới* lên 423,84 GBP (trung vị 110,26 GBP)
  - [x] Đánh giá **CH1 & H1**: `MAE(q_s) = 0,2026`, giữ nguyên thứ tự **10/10 cặp** → **H1 = ỦNG HỘ**
- **Tiêu chí hoàn thành:**
  - [x] Tổng $n_s$ khớp 100%: Obs1 = `4.239`, Obs2 = `4.324`
  - [x] Bảng 27 tổ hợp phủ đủ 27/27 dòng hợp lệ
  - [x] Mọi $q_s \in [0, 1]$ và đã kiểm tra mẫu khách hàng thủ công

---

## Giai đoạn 4: Xây dựng & kiểm chứng chéo mô hình LP (Python + Excel Solver) (HOÀN TẤT)

- **Input:** `outputs/rfm_segment_summary.csv`, `outputs/ch1_h1_results.json`, `src/config.py`
- **Script & File đã tạo:**
  - `src/lp_model.py` (tính 15 hệ số, giải LP HiGHS, trích giá bóng $\lambda$, kiểm chứng ví dụ nhỏ tính tay)
  - `outputs/lp_handcheck_verification.md` (báo cáo kiểm chứng 2×2 tính tay vs Python: `diff_Z = 0.00e+00`, `diff_λ = 1.33e-15`)
  - `outputs/lp_coefficients_est.csv` (ma trận 15 biến: **9/15 cặp `g_sj > 0`**, **6 cặp bị loại**)
  - `outputs/lp_summary_b1_b2_b4.csv` & `outputs/lp_solution_est_b1_b2_b4.csv`
  - `excel/promo_lp_solver.xlsx` (3 sheet có công thức sống: `LP_Model_Real`, `HandCheck_2x2`, `Budget_Compare`)
- **Công việc cụ thể:**
  - [x] Ví dụ nhỏ tính tay (2 nhóm × 2 mức, `B = 600`) khớp Python đến tuyệt đối (`Z* = 1.547,692308`, `λ* = 2,076923`)
  - [x] Giải LP thật (15 biến, 6 ràng buộc) bằng `scipy.optimize.linprog(..., method="highs")`, trích xuất `x_sj`, `Z(B)` và giá bóng $\lambda$
  - [x] Xuất `excel/promo_lp_solver.xlsx` sẵn công thức sống (`SUMPRODUCT`, `SUMIF`, `IF`) và hướng dẫn cấu hình **Excel Solver (Simplex LP)**
  - [x] Xác nhận ràng buộc không vi phạm (`max_seg_over = 0`) và tính không tăng của giá bóng (`0,143081 → 0,133924 → 0,000000`)
- **Tiêu chí hoàn thành:**
  - [x] Ví dụ nhỏ tính tay khớp Python đến `0.00e+00` (vượt yêu cầu 4 chữ số thập phân)
  - [x] File Excel đã sẵn sàng để mở chạy Solver Simplex LP đối chiếu trực tiếp trên máy có Excel
  - [x] Ràng buộc nhóm và ngân sách thỏa mãn chặt ở cả 3 mức `1%`, `2%`, `4%`

---

## Giai đoạn 5: Chạy toàn bộ thực nghiệm theo bài báo (HOÀN TẤT)

- **Input:** `outputs/rfm_segment_summary.csv`, `outputs/rfm_customers_obs1.csv`, `outputs/rfm_customers_obs2.csv`, `src/lp_model.py`
- **Script đã tạo:** `src/run_experiments.py`
- **Các thực nghiệm đã hoàn tất & file kết quả:**
  - [x] **So sánh tổng thể (CH2, H2) → `outputs/exp_overall.csv`, `outputs/exp_allocation_b2.csv` (Bảng `tong`, `lg`):**
    - Tại `B = 2%`: LP đạt **`4.184,25 GBP` (Est)** / **`6.649,71 GBP` (Val)**, cao hơn Chia đều **`+288,4%` (Est)** / **`+140,0%` (Val)**. Thắng cả `3/3` mức ngân sách trên Val.
  - [x] **Đóng góp thành phần / Ablation tại `B = 2%` → `outputs/exp_ablation.csv` (Bảng `bo`):**
    - Thay 5 nhóm RFM bằng 3 nhóm theo `M` làm giảm **`-24,84%`**. Hai biến thể *Bỏ phân nhóm* và *Chỉ 1 mức 10%* cho số cao bất thường trên Val do chênh lệch mùa vụ Đông/Thu (giải thích rõ trong `progress.md` & bài báo).
  - [x] **Độ nhạy giá bóng (CH3, H3) → `outputs/exp_shadow_prices.csv`, `outputs/exp_budget_curve.csv` (Bảng `gb`):**
    - Cơ sở: `0,1431` (`1%`) → `0,1339` (`2%`) → `0,0000` (`4%`). Điểm bão hòa chính xác: **`3,35%` DT kỳ Est**. `κ × 0,5`: `λ = 0` ngay từ `0,05%`.
  - [x] **Bảng hối tiếc (Minimax Regret) tại `B = 2%` → `outputs/exp_regret.csv` (Bảng `ht`):**
    - LP có hối tiếc lớn nhất **`0,00 GBP`** (thấp nhất trong 4 phương án).
  - [x] **Mô phỏng Monte Carlo 1.000 lần (`seed = 42`) → `outputs/exp_montecarlo.csv`, `outputs/exp_montecarlo_raw.csv` (Bảng `tke`):**
    - LP vs Chia đều: `Δ̄ = +3.038,05`, CI 95% `[561,13; 5.682,40]`, thắng **`100,0%`**.
    - LP vs Ưu tiên trung thành: `Δ̄ = +2.165,65`, CI 95% `[405,86; 4.178,60]`, thắng **`99,3%`**.
    - LP vs Ưu tiên nguy cơ rời bỏ: `Δ̄ = +3.369,90`, CI 95% `[654,93; 6.231,05]`, thắng **`100,0%`**.
  - [x] **Hiệu quả tính toán → `outputs/exp_runtime_memory.csv` (Bảng `tg`):**
    - Nặng nhất: Đọc & làm sạch (`58,0s`, `620,63 MB`). Giải 1 bài LP: **`0,00358s`**. Monte Carlo 1.000 lần: **`0,0076s`**.
  - [x] **Phân tích trường hợp (Case study) → `outputs/exp_case_studies.csv` (Bảng `ca`):**
    - 3 khách minh họa: `12378` (*Nguy cơ rời bỏ*, `113`), `12402` (*Trung thành*, `332`), `14096` (*Mới*, `311`, ngoại lai mua sỉ kỳ Val).
  - [x] **Tổng hợp kiểm chứng giả thuyết → `outputs/hypotheses_summary.json` (Bảng `gt`):**
    - **H1:** `10/10` cặp (**Ủng hộ**) | **H2:** `3/3` mức (**Ủng hộ**) | **H3:** `0,1431; 0,1339; 0,0000` (**Ủng hộ**).
- **Tiêu chí hoàn thành:**
  - [x] Mọi script chạy tất định với `seed = 42`.
  - [x] Tất cả 10 bảng trong `report/main.tex` đã có file CSV/JSON tương ứng trong `outputs/`.
  - [x] LP không bao giờ thấp hơn 3 phương án cơ sở khi đánh giá trong mẫu (cả ngoài mẫu Val cũng thắng 3/3 mức).

---

## Giai đoạn 6: Trực quan hóa, hoàn thiện `report/main.tex` & biên dịch PDF (HOÀN TẤT)

- **Script đã tạo:** `src/make_figures.py`
- **Biểu đồ đã xuất (`figures/`, cả `.pdf` vector & `.png`):**
  - [x] `fig_qs_stability.pdf` / `.png`: So sánh $q_s$ dự kiến vs thực tế (có thanh sai số CI 95%)
  - [x] `fig_profit_shadow_curve.pdf` / `.png`: Đường lợi nhuận tối ưu $Z^*(B)$ và giá bóng $\lambda(B)$ đánh dấu điểm bão hòa `3,35%`
  - [x] `fig_allocation_b2.pdf` / `.png`: Cơ cấu số khách nhận ưu đãi theo nhóm và mức ưu đãi tại $B = 2\%$
  - [x] `fig_montecarlo_delta.pdf` / `.png`: Phân bố chênh lệch lợi nhuận $\Delta$ từ 1.000 lần mô phỏng Monte Carlo
- **Hoàn thiện bản thảo:**
  - [x] Điền toàn bộ `\so{}` số liệu và chọn đúng phương án `\dien{...}` trong `report/main.tex` *(chỉ còn mục CRediT dòng 382 để nhóm tự phân công tên thành viên)*
  - [x] Đồng bộ số liệu giữa **Tóm tắt**, **Abstract**, **Kết luận**, 10 bảng, 4 biểu đồ và file `motadetai.txt`
  - [x] Đồng nhất định dạng số thập phân tiếng Việt (`,`) trong văn bản & bảng tiếng Việt (và `.` trong Abstract tiếng Anh)
  - [x] Điền mục **Tuyên bố**: link GitHub, kinh phí, cấu hình máy (`Intel Core i5-13420H`, `15,7 GB RAM`, `Windows`, `Python 3.14.6`)
  - [x] Chèn 4 hình từ `figures/` vào `report/main.tex`
  - [x] Biên dịch bằng `xelatex` **2 lần** trong `report/`: **`Output written on main.pdf (15 pages).`** — `0` lỗi, `0` warning, `0` `??`
  - [ ] *(Tùy chọn)* Nhóm tự điền tên phân công CRediT (dòng 382 `report/main.tex`), biên dịch lại lần cuối và push toàn bộ lên GitHub

---

## Quy tắc cập nhật dành cho Agent / Thành viên nhóm
1. **Không sửa tay số liệu trong `report/main.tex`** nếu chưa có file kết quả sinh ra từ script trong `outputs/`.
2. **Không commit/push** `dataset/*.xlsx`, `dataset/*.csv` và `data_processed/` (giữ đúng `.gitignore`).
3. **Sau mỗi giai đoạn**, cập nhật `[x]` trong `task.md`, ghi tóm tắt kết quả + thời gian chạy + quyết định phát sinh vào `progress.md`, rồi mới commit lên GitHub.
