# Phân công công việc nhóm (ASSIGN)

**Đề tài:** Tối ưu phân bổ ngân sách ưu đãi theo phân khúc khách hàng RFM bằng quy hoạch tuyến tính  
**Repository:** `https://github.com/ntduyit2023/rfm-promo-budget-optimization`  
**Bản thảo cần rà soát:** `report/main.tex` → `report/main.pdf` (15 trang, XeLaTeX)

> **Lưu ý:** Bảng dưới đây phân công **3 nhóm công việc còn lại** cho **4 thành viên** (ngoài phần đã hoàn tất của Nguyễn Trường Duy và phần hướng dẫn của GV Lâm Thanh Toản). Nhóm có thể đổi chéo tên nếu muốn, chỉ cần cập nhật lại đúng dòng CRediT (dòng 382 trong `report/main.tex`).

---

## Tổng quan phân công

| Thành viên | Vai trò (CRediT) | Trọng tâm chính |
|---|---|---|
| **Lâm Thanh Toản** | Xây dựng ý tưởng và hướng dẫn | Định hướng bài toán, góp ý chuyên môn và duyệt bản thảo *(GV)* |
| **Nguyễn Trường Duy** | Xử lý dữ liệu; Cài đặt và chạy thực nghiệm | Đã hoàn tất Giai đoạn 1–6: pipeline làm sạch, RFM, LP, thực nghiệm, tạo biểu đồ & biên dịch PDF |
| **Châu Quốc Thắng** | **Phân tích kết quả và vẽ hình** | Đọc sâu kết quả, rà/tinh chỉnh 4 biểu đồ và nhận xét kinh doanh |
| **Nguyễn Thế Hiển** | **Kiểm tra kết quả** *(Kỹ thuật & Excel Solver)* | Chạy lại script kiểm chứng và đối chiếu chéo Excel Solver (`Simplex LP`) vs Python |
| **Dương Chí An** | **Kiểm tra kết quả** *(Số liệu & Tài liệu tham khảo)* | Đối chiếu chéo số liệu 10 bảng trong bài với file `outputs/*.csv` và kiểm tra DOI trích dẫn |
| **Đoàn Thế Thuần** | **Hiệu đính bản thảo** | Đọc soát toàn bộ 15 trang PDF, sửa câu chữ/chính tả, kiểm tra bố cục LaTeX & biên dịch lại |

---

## Chi tiết công việc & hướng dẫn thực hiện

### 1. Châu Quốc Thắng — Phân tích kết quả và vẽ hình

**File cần làm việc:**
- Đọc kết quả: `outputs/rfm_summary.md`, `outputs/phase5_summary.md`, `outputs/exp_ablation.csv`, `outputs/exp_case_studies.csv`
- Code vẽ & biểu đồ: `src/make_figures.py`, thư mục `figures/` (`fig_qs_stability`, `fig_allocation_b2`, `fig_profit_shadow_curve`, `fig_montecarlo_delta` — cả `.pdf` và `.png`)
- Phần nội dung liên quan: `report/main.tex` (Mục 4.2 → 4.9)

**Hướng dẫn từng bước:**
1. Mở `outputs/rfm_summary.md` và `outputs/phase5_summary.md`, nắm rõ 4 câu chuyện chính của kết quả:
   - Nhóm *Trung thành* chỉ chiếm `21,23%` khách nhưng tạo `61,40%` doanh thu; thứ tự `q_s` giữ nguyên `10/10` cặp nhưng `q_val` tăng đồng loạt do mùa vụ (Đông/sau Noel vs Thu/trước Giáng sinh).
   - Ở `B = 2%`, *Bình thường* nhận ưu đãi nhiều nhất theo số khách (`2.075` khách, mức `5%`), *Nguy cơ rời bỏ* = `0` vì `g_sj <= 0`; lên `B = 4%` nhóm *Trung thành* nâng cấp lên `10%`.
   - Nghịch lý mùa vụ ở Bảng `bo` (Ablation): giải thích rõ vì sao *Bỏ phân nhóm* (`+229,13%`) và *Chỉ 1 mức 10%* (`+28,62%`) cao hơn trên Val, trong khi *3 nhóm theo M* giảm `-24,84%`.
   - Ngoại lai khách `14096` (Obs2 chỉ 1 đơn `10,67 GBP`, Val mua 15 đơn `45.911,04 GBP`).
2. Mở xem trực tiếp cả 4 ảnh `.png` trong `figures/` và kiểm tra:
   - Có chữ/nhãn nào bị đè, cắt mép, quá nhỏ khi chèn vào PDF không?
   - Chú thích (legend), đơn vị (GBP, %), tiêu đề và màu sắc đã nhất quán và dễ đọc chưa?
   - *(Khuyến nghị điểm cộng)* Sửa `src/make_figures.py` nếu muốn đổi dấu chấm `.` trên trục/nhãn sang dấu phẩy `,` cho đồng nhất tiếng Việt, rồi chạy lại:
     ```powershell
     python -u src\make_figures.py
     ```
3. Soát lại các đoạn nhận xét bên dưới 4 hình và Bảng `bo`, `ca`, Mục 4.9 trong `report/main.tex` — đề xuất chỉnh sửa câu chữ nếu thấy chỗ nào diễn giải chưa sâu hoặc chưa rõ ý.

**Đầu ra bàn giao:**
- [ ] 4 file `.pdf`/`.png` trong `figures/` đạt chuẩn (không đè/cắt chữ)
- [ ] Danh sách góp ý diễn giải (hoặc bản sửa trực tiếp) cho Mục 4.2–4.9 trong `report/main.tex`

---

### 2. Nguyễn Thế Hiển — Kiểm tra kết quả (Kỹ thuật & Excel Solver)

**File cần làm việc:**
- Script kiểm chứng: `src/verify_clean_data.py`, `src/verify_phase3.py`
- File Excel Solver: `excel/promo_lp_solver.xlsx`
- Báo cáo tính tay: `outputs/lp_handcheck_verification.md`
- Tham chiếu: `outputs/lp_summary_b1_b2_b4.csv`, `outputs/lp_solution_est_b1_b2_b4.csv`

**Hướng dẫn từng bước:**
1. Chạy lại hai script kiểm chứng độc lập trên máy (nếu máy có `data_processed/online_retail_II_clean.csv`; nếu chưa có thì chạy `python -u src\clean_data.py` trước):
   ```powershell
   python -u src\verify_clean_data.py
   python -u src\verify_phase3.py
   ```
   Xác nhận:
   - `verify_clean_data.py`: **11/11 `[PASS]`** (và ghi nhận đúng 4 `[WARN]`).
   - `verify_phase3.py`: **22/22 `[PASS]`** (kèm 3 vết tính tay `12402`, `12378`, `14096`).
2. **Kiểm chứng chéo Excel Solver (`Simplex LP`)** trên `excel/promo_lp_solver.xlsx`:
   - Bật **Solver Add-in**: *File → Options → Add-ins → Excel Add-ins → Go → tích `Solver Add-in` → OK*.
   - Ở sheet **`LP_Model_Real`**:
     1. Chọn `N5:N19`, gõ `0`, nhấn `Ctrl + Enter` (để Excel tự giải lại từ đầu).
     2. Vào **Data → Solver**:
        - **Set Objective:** `$O$22` → chọn **Max**
        - **By Changing Variable Cells:** `$N$5:$N$19`
        - **Subject to the Constraints:** `$P$22 <= $R$22` và `$B$26:$B$30 <= $D$26:$D$30`
        - Tích **Make Unconstrained Variables Non-Negative**
        - **Solving Method:** `Simplex LP`
     3. Bấm **Solve** → chọn **Keep Solver Solution** và xuất report **Sensitivity** → bấm **OK**.
     4. Xác nhận khớp Python ≥ 4 chữ số thập phân ở `B = 2%`:
        - `Z*(B=2%)` ô `O22` = **`4,184.2502`** (khớp `B33`)
        - `λ` trong `Sensitivity Report 1` (dòng `P22`) = **`0.133924`** (khớp `B34`)
        - `Trung thành - 5%` ≈ `800.8460`, `Mới - 5%` = `268`, `Bình thường - 5%` = `2,075`, `Không ưu tiên - 5%` = `755`.
   - Thử đổi ô `E3` sang `14533.42` (`B = 1%`) và `58133.70` (`B = 4%`), bấm **Solve** lại để xác nhận:
     - `B = 1%`: `Z* ≈ 2,230.65`, `λ ≈ 0.1431`
     - `B = 4%`: `Z* ≈ 4,556.02`, `λ = 0`
   - Trả ô `E3` về lại `29066.85` (`B = 2%`), bấm **Solve** lại và **Save** file (kèm `Sensitivity Report 1`).
3. Kiểm tra `outputs/lp_handcheck_verification.md`: tự soát lại phép tính tay 2×2 (`Z* = 1.547,692308`, `λ* = 2,076923`).

**Đầu ra bàn giao:**
- [ ] Ảnh chụp/log xác nhận `verify_clean_data.py` & `verify_phase3.py` đều `[PASS]`
- [ ] File `excel/promo_lp_solver.xlsx` đã lưu kèm sheet `Sensitivity Report 1` khớp Python ở `B = 2%`
- [ ] Biên bản ngắn (5–10 dòng) xác nhận đã kiểm tra đủ `B = 1%, 2%, 4%` và ví dụ tay 2×2

---

### 3. Dương Chí An — Kiểm tra kết quả (Số liệu & Tài liệu tham khảo)

**File cần làm việc:**
- Nguồn số liệu gốc: tất cả file trong `outputs/` (`data_cleaning_summary.md`, `rfm_segment_summary.csv`, `ch1_h1_results.json`, `exp_*.csv`, `hypotheses_summary.json`)
- File đối chiếu: `report/main.tex`, `report/main.pdf`, `motadetai.txt`

**Hướng dẫn từng bước:**
1. **Đối chiếu từng con số của 10 bảng trong `report/main.pdf` với `outputs/`:**
   - Bảng `tong` ↔ `outputs/exp_overall.csv`
   - Bảng `lg` ↔ `outputs/exp_allocation_b2.csv`
   - Bảng `nhom` ↔ `outputs/rfm_segment_summary.csv`
   - Bảng `gt` ↔ `outputs/hypotheses_summary.json`
   - Bảng `bo` ↔ `outputs/exp_ablation.csv`
   - Bảng `gb` ↔ `outputs/exp_shadow_prices.csv` (và điểm bão hòa `3,35%` trong `exp_budget_curve.csv`)
   - Bảng `ht` ↔ `outputs/exp_regret.csv`
   - Bảng `tke` ↔ `outputs/exp_montecarlo.csv`
   - Bảng `tg` ↔ `outputs/exp_runtime_memory.csv`
   - Bảng `ca` ↔ `outputs/exp_case_studies.csv`
2. **Kiểm tra nhất quán nội bộ trong văn bản:**
   - Tóm tắt tiếng Việt (`main.tex`) khớp **100%** với `motadetai.txt` (tiếng Việt).
   - Abstract tiếng Anh (`main.tex`) khớp **100%** với `motadetai.txt` (tiếng Anh).
   - Các số trong **Tóm tắt / Abstract / Kết luận** (`4.184,25`, `6.649,71`, `288,4%`, `140,0%`, `0,1339`, `2.075`, `3,35%`, `10/10`) khớp hoàn toàn với bảng kết quả.
   - Quy ước dấu thập phân: tiếng Việt dùng dấu phẩy (`,`), phần Abstract tiếng Anh dùng dấu chấm (`.`).
3. **Kiểm tra 7 tài liệu tham khảo cuối `report/main.tex`:**
   - Mở kiểm tra từng link DOI (`chen`, `ho`, `kumar`, `fader`, `d3` UCI ID 502) xem có truy cập được không, tên tác giả / năm / tạp chí / tập / trang có chính xác không.
   - Kiểm tra mọi `\cite{...}` trong thân bài đều trỏ đúng mục tương ứng.

**Đầu ra bàn giao:**
- [ ] Checklist 10 bảng (bảng nào khớp, bảng nào sai số/làm tròn lệch nếu có)
- [ ] Xác nhận đồng bộ `main.tex` ↔ `motadetai.txt`
- [ ] Xác nhận kiểm tra đủ 7 tài liệu tham khảo & link DOI

---

### 4. Đoàn Thế Thuần — Hiệu đính bản thảo & hoàn thiện bố cục PDF

**File cần làm việc:**
- `report/main.tex`
- `report/main.pdf`
- `motadetai.txt`

**Hướng dẫn từng bước:**
1. **Đọc soát toàn bộ 15 trang `report/main.pdf`:**
   - Lỗi chính tả, dấu câu, khoảng trắng thừa, lặp từ, thuật ngữ không đồng nhất (ví dụ: *ưu đãi / giảm giá / chiết khấu*, *bình thường / thường*, *nguy cơ rời bỏ / có nguy cơ rời bỏ*).
   - Kiểm tra câu văn **Abstract tiếng Anh** (ngữ pháp, tính tự nhiên học thuật).
   - Kiểm tra phần **Tuyên bố** (trang cuối): link GitHub `https://github.com/ntduyit2023/rfm-promo-budget-optimization`, kinh phí, xung đột lợi ích, tuyên bố AI.
2. **Kiểm tra bố cục LaTeX/PDF:**
   - Xem từng trang PDF: bảng/hình có bị tràn lề, nhảy sang trang quá xa khỏi đoạn văn giải thích, hoặc để khoảng trắng lớn bất thường không?
   - Kiểm tra không còn chữ màu đỏ `....` hay `[...]` ở bất kỳ đâu (ngoài mục CRediT trước khi chốt tên).
   - Kiểm tra không còn tham chiếu `??` (ví dụ `Bảng ??`, `Hình ??`, `[?]`).
3. **Cập nhật dòng CRediT (dòng 382 `report/main.tex`) & biên dịch lại lần cuối:**
   Sau khi các thành viên xác nhận xong phần của mình, thay dòng 382 bằng:
   ```latex
   \noindent\textbf{Đóng góp của các tác giả (CRediT).} Xử lý dữ liệu: Nguyễn Trường Duy. Cài đặt và chạy thực nghiệm: Nguyễn Trường Duy. Phân tích kết quả và vẽ hình: Châu Quốc Thắng. Kiểm tra kết quả: Nguyễn Thế Hiển, Dương Chí An. Hiệu đính bản thảo: Đoàn Thế Thuần. Xây dựng ý tưởng và hướng dẫn: Lâm Thanh Toản.\par
   ```
   Sau đó biên dịch lại PDF bằng **2 lần XeLaTeX**:
   ```powershell
   cd report
   xelatex -interaction=nonstopmode main.tex
   xelatex -interaction=nonstopmode main.tex
   ```
   Xác nhận log không có lỗi, không `Undefined`, không `Overfull`.

**Đầu ra bàn giao:**
- [ ] Danh sách các lỗi câu chữ/bố cục đã sửa (hoặc PR/commit trực tiếp trên `report/main.tex`)
- [ ] Bản `report/main.pdf` hoàn chỉnh cuối cùng (không còn `\so`, không còn `??`, sạch lỗi hiển thị)

---

## Quy trình nộp & đồng bộ GitHub
1. Ai sửa file nào thì commit rõ ràng (ví dụ: `Fix figure decimal commas`, `Add Excel Solver Sensitivity Report`, `Proofread main.tex and update CRediT`).
2. **Không commit** thư mục `dataset/` và `data_processed/` (đã có `.gitignore`).
3. Sau khi 4 bạn xác nhận xong checklist của mình, báo lại cho **Nguyễn Trường Duy** kiểm tra tổng lần cuối và tag bản nộp chính thức.
