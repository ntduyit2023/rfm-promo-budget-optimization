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

### Các điểm cần người dùng / nhóm chốt trước khi chạy Giai đoạn 3–4
- [ ] **Chi phí gửi thông điệp $a$:** giữ `0.0` GBP hay đặt một mức dương (vd `0.05` / `0.10` GBP)?
- [ ] **Cơ sở tính $d_j$ (`5%, 10%, 15%`):** theo giá trị đơn trung bình **chung toàn bộ** hay **từng nhóm**?
- [ ] **Quy tắc 3 phương án đối sánh (*Chia đều*, *Ưu tiên trung thành*, *Ưu tiên nguy cơ rời bỏ*):** áp cố định mức ưu đãi `10%` hay tự chọn mức tốt nhất trong `{5%, 10%, 15%}`, và có chuyển phần ngân sách dư sang nhóm khác không?
- [ ] **Cách chia phân vị 33%/67% cho $F, M$:** cố định phương pháp xử lý đồng hạng (tie-breaking) vì $F$ là biến nguyên rời rạc.
- [ ] **Xử lý khách ngoại lai & `F = 0` / `M <= 0`:** giữ nguyên khách mua sỉ (trung thực dữ liệu gốc) nhưng chỉ đưa vào phân khúc tại mỗi $T_0$ những khách có $F \ge 1$ trong cửa sổ quan sát; kiểm tra lại nếu có khách có $v_s \le 0$.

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

## Giai đoạn 3: Phân khúc RFM & Ước lượng tham số nhóm

- **Input:** `data_processed/online_retail_II_clean.csv`, `src/config.py`
- **Script cần tạo:** `src/rfm_segmentation.py`
- **Output dự kiến:**
  - `outputs/rfm_decision_table_27.csv` (bảng quyết định 27 tổ hợp $3 \times 3 \times 3$)
  - `outputs/rfm_customers_obs1.csv` & `outputs/rfm_customers_obs2.csv` (bảng $R, F, M$, điểm 1–3, nhóm, cờ mua lại 90 ngày, doanh thu 90 ngày của từng khách)
  - `outputs/rfm_segment_summary.csv` ($n_s$, tỷ trọng khách, tỷ trọng doanh thu, $q_s$ ước lượng, $\text{SE}_s$, CI 95%, $q_s$ thực tế, $v_s$ ước lượng, $v_s$ thực tế)
  - `outputs/ch1_h1_results.json` (MAE của $q_s$, số cặp nhóm giữ nguyên thứ tự / 10 cặp, nhóm ổn định nhất / thay đổi nhiều nhất)
- **Công việc cụ thể:**
  - [ ] Cài đặt hàm `compute_rfm(df, obs_start, t0)` chỉ lấy khách có ít nhất 1 hóa đơn thường ($F \ge 1$):
    - $R$: số ngày từ lần mua thường gần nhất đến $T_0$
    - $F$: số hóa đơn thường duy nhất (`~IsCancel`)
    - $M$: tổng `LineTotal` (gồm cả hóa đơn hủy `C` để trừ vào $M$, không tính `C` vào $F$)
  - [ ] Chấm điểm 1–3:
    - $R$: `< 30` → 3đ | `30–90` → 2đ | `> 90` → 1đ
    - $F, M$: theo phân vị 33% và 67% của cửa sổ quan sát tương ứng
  - [ ] Áp luật phân 5 nhóm theo đúng thứ tự ưu tiên trong `report/main.tex`:
    1. `R=3 & F=3` → *Trung thành*
    2. `R=1 & (F=3 | M=3)` → *Nguy cơ rời bỏ*
    3. `R=3 & F=1` → *Mới*
    4. `R=1 & F=1` → *Không ưu tiên*
    5. Còn lại → *Bình thường*
  - [ ] Sinh và kiểm tra tự động **bảng quyết định 27 tổ hợp** (đủ 27/27, không thiếu, không trùng/mâu thuẫn)
  - [ ] Ước lượng `n_s`, `q_s`, `SE_s`, `CI95`, `v_s` (trên 90 ngày sau $T_0$, nhân biên lợi nhuận `0.30`) cho cả Cặp 1 (Ước lượng) và Cặp 2 (Kiểm tra)
  - [ ] Kiểm tra các cặp mua–hủy lớn (`16446`, `12346`) và khách có `M <= 0` có ảnh hưởng bất thường đến `v_s` hay không
  - [ ] Đánh giá **CH1 & H1** (MAE của $q_s$, đếm số cặp giữ nguyên thứ tự trên 10 cặp) — chuẩn bị dữ liệu điền **Bảng `nhom`** và dòng H1 của **Bảng `gt`**
- **Tiêu chí hoàn thành:**
  - Tổng $n_s$ của 5 nhóm khớp 100% số khách $F \ge 1$ ở mỗi $T_0$.
  - Bảng 27 tổ hợp phủ đủ 27/27 dòng hợp lệ.
  - Mọi $q_s \in [0, 1]$ và được kiểm tra thủ công với 2–3 khách hàng mẫu.

---

## Giai đoạn 4: Xây dựng & kiểm chứng chéo mô hình LP (Python + Excel Solver)

- **Input:** `outputs/rfm_segment_summary.csv`, `src/config.py`
- **Script & File cần tạo:**
  - `src/lp_model.py` (module tính hệ số, giải LP, đọc giá bóng $\lambda$, và chạy kiểm chứng ví dụ nhỏ)
  - `outputs/lp_handcheck_verification.md` (báo cáo kiểm chứng ví dụ nhỏ tính tay vs Python)
  - `excel/promo_lp_solver.xlsx` (file Excel có sẵn công thức $u_{sj}, g_{sj}, h_{sj}$, `SUMPRODUCT`, ràng buộc và hướng dẫn cấu hình **Solver / Simplex LP**)
- **Công thức bắt buộc (theo `report/main.tex`):**
  - $u_{sj} = \kappa_j\, q_s(1-q_s)$
  - $g_{sj} = u_{sj}(v_s - d_j) - q_s d_j - a$ *(tách riêng lợi ích mua thêm và ưu đãi trao cho người vốn sẽ mua)*
  - $h_{sj} = (q_s + u_{sj}) d_j + a$
  - Loại các cặp $(s, j)$ có $g_{sj} \le 0$ (ghi rõ cặp nào bị loại)
  - LP: $\max \sum_{s,j} g_{sj} x_{sj}$ với $\sum_j x_{sj} \le n_s\ \forall s$, $\sum_{s,j} h_{sj} x_{sj} \le B$, $x_{sj} \ge 0$
- **Công việc cụ thể:**
  - [ ] Viết ví dụ nhỏ (2–3 nhóm giả định) tính tay $u_{sj}, g_{sj}, h_{sj}$ và nghiệm LP; đối chiếu Python khớp đến **4 chữ số thập phân**
  - [ ] Cài đặt solver bằng `scipy.optimize.linprog(..., method="highs")`, trích xuất $x_{sj}$, $Z(B)$, chi phí sử dụng và giá bóng $\lambda$ từ `res.ineqlin.marginals` (kiểm tra kỹ dấu giá bóng vì `linprog` là bài toán `min -c^T x`)
  - [ ] Tạo `excel/promo_lp_solver.xlsx` sẵn công thức để nhóm mở Excel bấm Solver (Simplex LP) đối chiếu: mục tiêu, $x_{sj}$ và $\lambda$ khớp Python đến **4 chữ số thập phân**
  - [ ] Ghi lại kết quả đối chiếu Python vs Excel Solver vào `progress.md`
- **Tiêu chí hoàn thành:**
  - Ví dụ nhỏ tính tay khớp Python & Excel đến 4 chữ số thập phân.
  - Bài toán thật (15 biến, 6 ràng buộc) cho cùng giá trị mục tiêu trên Python và Excel Solver.
  - Tổng $x_{sj}$ từng nhóm $\le n_s$ và tổng chi phí $\le B$ (sai số số học $< 10^{-6}$).

---

## Giai đoạn 5: Chạy toàn bộ thực nghiệm theo bài báo

- **Input:** `outputs/rfm_segment_summary.csv`, `outputs/rfm_customers_obs1.csv`, `outputs/rfm_customers_obs2.csv`, `src/lp_model.py`
- **Script cần tạo:** `src/run_experiments.py`
- **Các thực nghiệm bắt buộc & ánh xạ bảng trong `report/main.tex`:**
  - [ ] **So sánh tổng thể (CH2, H2) → `outputs/exp_overall.csv`, `outputs/exp_allocation_b2.csv` (Bảng `tong`, `lg`):**
    - 4 phương án (*Chia đều*, *Ưu tiên trung thành*, *Ưu tiên nguy cơ rời bỏ*, *LP*) tại $B \in \{1\%, 2\%, 4\%\}$ doanh thu giai đoạn ước lượng.
    - Đánh giá trên **cả ước lượng** lẫn **kiểm tra** (cố định $x_{sj}$ từ Cặp 1, tính lại lợi nhuận bằng $q_s, v_s$ của Cặp 2).
    - Xuất chi tiết bảng phân bổ $x_{sj}$ của LP ở $B = 2\%$ (Bảng `lg`).
  - [ ] **Đóng góp thành phần / Ablation tại $B = 2\%$ → `outputs/exp_ablation.csv` (Bảng `bo`):**
    - Quy trình đầy đủ
    - Bỏ phân nhóm (mọi khách dùng chung $q, v$)
    - Bỏ khoản $q_s d_j$ khỏi hàm mục tiêu khi tối ưu (rồi đánh giá lợi nhuận thật có $q_s d_j$)
    - Chỉ dùng 1 mức ưu đãi `10%`
    - Thay 5 nhóm RFM bằng 3 nhóm chỉ theo điểm $M$
  - [ ] **Độ nhạy giá bóng (CH3, H3) → `outputs/exp_shadow_prices.csv` + đường quét mịn `outputs/exp_budget_curve.csv` (Bảng `gb`):**
    - Tính $\lambda$ tại $B \in \{1\%, 2\%, 4\%\}$ và $\kappa \times \{0.5, 1.0, 1.5\}$.
    - Quét mịn ngân sách để tìm chính xác ngưỡng $B$ mà $\lambda = 0$ (ngân sách bắt đầu dư).
    - Xác nhận tính không tăng của $\lambda$ theo $B$ (Mệnh đề 2 / H3).
  - [ ] **Bảng hối tiếc (Minimax Regret) tại $B = 2\%$ → `outputs/exp_regret.csv` (Bảng `ht`):**
    - 4 phương án × 3 kịch bản ($\kappa \times 0.5$, cơ sở, $\kappa \times 1.5$), tính hối tiếc từng ô và hối tiếc lớn nhất từng dòng.
  - [ ] **Mô phỏng Monte Carlo 1.000 lần (`seed = 42`) → `outputs/exp_montecarlo.csv`, `outputs/exp_montecarlo_raw.csv` (Bảng `tke`):**
    - So sánh LP với từng phương án đối sánh: báo cáo $\bar{\Delta}$, khoảng 95% (phân vị 2,5%–97,5%), tỷ lệ thắng (%).
  - [ ] **Hiệu quả tính toán → `outputs/exp_runtime_memory.csv` (Bảng `tg`):**
    - Đo riêng 5 bước: đọc & làm sạch, tính RFM & phân nhóm, ước lượng tham số, giải 1 bài toán LP, mô phỏng 1.000 lần (thời gian giây + RAM MB).
  - [ ] **Phân tích trường hợp (Case study) → `outputs/exp_case_studies.csv` (Bảng `ca`):**
    - Chọn 3 khách hàng minh họa (vd: 1 khách *Trung thành* không nhận ưu đãi, 1 khách nhận ưu đãi, 1 khách ngoại lai mua sỉ) kèm `R, F, M`, nhóm, ưu đãi đề xuất và thực tế có mua trong 90 ngày sau không.
  - [ ] **Tổng hợp kiểm chứng giả thuyết → `outputs/hypotheses_summary.json` (Bảng `gt`):**
    - Chốt kết luận `ủng hộ` / `bác bỏ` cho H1, H2, H3 dựa trên số liệu thực tế.
- **Tiêu chí hoàn thành:**
  - Mọi script chạy lại tất định với `seed = 42`.
  - Tất cả 10 bảng trong `report/main.tex` đều có file CSV/JSON tương ứng trong `outputs/`.
  - Kiểm tra tự động: LP không bao giờ thấp hơn 3 phương án cơ sở khi đánh giá *trong mẫu* cùng ràng buộc.

---

## Giai đoạn 6: Trực quan hóa, hoàn thiện `report/main.tex` & biên dịch PDF

- **Script cần tạo:** `src/make_figures.py`
- **Biểu đồ đề xuất (`figures/`):**
  - [ ] `fig_qs_stability.pdf` / `.png`: So sánh $q_s$ dự kiến vs thực tế (có thanh sai số CI 95%)
  - [ ] `fig_profit_shadow_curve.pdf` / `.png`: Đường lợi nhuận tối ưu $Z(B)$ và giá bóng $\lambda(B)$ đánh dấu điểm bão hòa
  - [ ] `fig_allocation_b2.pdf` / `.png`: Cơ cấu số khách nhận ưu đãi theo nhóm và mức ưu đãi tại $B = 2\%$
  - [ ] `fig_montecarlo_delta.pdf` / `.png`: Phân bố chênh lệch lợi nhuận $\Delta$ từ 1.000 lần mô phỏng Monte Carlo
- **Hoàn thiện bản thảo:**
  - [ ] Điền **toàn bộ** `\so{}` và chọn đúng phương án `\dien{...}` trong `report/main.tex`
  - [ ] Đồng bộ số liệu giữa **Tóm tắt**, **Abstract**, **Kết luận**, các bảng, biểu đồ và file `motadetai.txt`
  - [ ] Đồng nhất định dạng số thập phân tiếng Việt (`,`) trong văn bản & bảng tiếng Việt (và `.` trong Abstract tiếng Anh)
  - [ ] Điền mục **Tuyên bố**: link GitHub, phân công CRediT cho 6 tác giả, kinh phí, cấu hình máy (`Intel Core i5-13420H`, `15,7 GB RAM`, `Windows`, `Python 3.14.6`)
  - [ ] Chèn các hình từ `figures/` vào `report/main.tex` bằng `\includegraphics` kèm `\caption` và `\label`
  - [ ] Biên dịch bằng `xelatex` **2 lần** trong `report/`: kiểm tra log không còn tham chiếu `??`, lỗi font hay tràn bảng (`Overfull \hbox`)
  - [ ] Commit & push toàn bộ mã nguồn, kết quả `outputs/`, `figures/`, `excel/` và `report/main.tex` lên GitHub

---

## Quy tắc cập nhật dành cho Agent / Thành viên nhóm
1. **Không sửa tay số liệu trong `report/main.tex`** nếu chưa có file kết quả sinh ra từ script trong `outputs/`.
2. **Không commit/push** `dataset/*.xlsx`, `dataset/*.csv` và `data_processed/` (giữ đúng `.gitignore`).
3. **Sau mỗi giai đoạn**, cập nhật `[x]` trong `task.md`, ghi tóm tắt kết quả + thời gian chạy + quyết định phát sinh vào `progress.md`, rồi mới commit lên GitHub.
