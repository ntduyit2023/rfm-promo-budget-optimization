# Tối ưu phân bổ ngân sách ưu đãi theo phân khúc khách hàng RFM bằng quy hoạch tuyến tính

> **Optimal allocation of promotion budgets across RFM customer segments using linear programming**

Dự án nghiên cứu và thực nghiệm thuộc môn **Hệ trợ giúp quyết định (DSS)** — Khoa Công nghệ thông tin, **Trường Đại học Kỹ thuật -- Công nghệ Cần Thơ**.

Quy trình nối hai bước định lượng:
1. **Phân khúc khách hàng RFM theo luật** (bảng quyết định 27 tổ hợp → 5 nhóm khách hàng) và ước lượng tỷ lệ mua lại $q_s$, lợi nhuận gộp bình quân $v_s$ trên giai đoạn trước.
2. **Tối ưu phân bổ ngân sách ưu đãi bằng Quy hoạch tuyến tính (LP / Simplex LP / HiGHS)**, tách riêng khoản ưu đãi trao cho người vốn sẽ mua ($q_s d_j$), đánh giá giá bóng $\lambda$, độ nhạy, hối tiếc và mô phỏng Monte Carlo 1.000 lần.

---

## Kết quả nổi bật

Trên **1.067.371 dòng giao dịch** của bộ dữ liệu công khai **Online Retail II** (sau làm sạch còn **794.085 dòng**, **5.875 khách hàng**, doanh thu ròng **16.357.444,29 GBP**):

| Giả thuyết / Chỉ tiêu | Kết quả chính | Kết luận |
|---|---|---|
| **H1 (Độ ổn định phân khúc RFM)** | Giữ nguyên thứ tự $q_s$ ở **10 / 10 cặp nhóm** (`MAE = 0,2026` do mùa vụ Đông/Thu) | **Ủng hộ** |
| **H2 (Hiệu quả tối ưu LP)** | Thắng tuyệt đối **3 / 3 mức ngân sách** (`1%`, `2%`, `4%`) cả trong mẫu (Est) lẫn ngoài mẫu (Val) | **Ủng hộ** |
| **Lợi nhuận tại $B = 2\%$ (29.066,85 GBP)** | LP đạt **4.184,25 GBP** (Est, **+288,4%** vs chia đều) / **6.649,71 GBP** (Val, **+140,0%** vs chia đều) | — |
| **H3 (Giá bóng ngân sách $\lambda$)** | Giảm dần **0,1431** (`1%`) → **0,1339** (`2%`) → **0,0000** (`4%`); bão hòa tại **3,35%** DT kỳ Est | **Ủng hộ** |
| **Minimax Regret ($B = 2\%$)** | LP có hối tiếc lớn nhất **0,00 GBP** (Chia đều: `5.798,97`; Ưu tiên trung thành: `3.645,67`) | — |
| **Monte Carlo 1.000 lần (`seed = 42`)** | LP thắng Chia đều **100,0%** (`Δ̄ = +3.038,05 GBP`, CI 95% `[561,13; 5.682,40]`) | — |
| **Đối chiếu Python vs Excel Solver** | Ví dụ tay 2×2: sai lệch `0.00e+00` ở $Z^*$, `1.33e-15` ở $\lambda^*$ | **Đạt** |

### Trực quan hóa kết quả chính

| Tỷ lệ mua lại dự kiến vs thực tế (CI 95%) | Phân bổ khách hàng theo LP ($B = 2\%$) |
| :---: | :---: |
| ![Tỷ lệ mua lại 5 nhóm RFM](figures/fig_qs_stability.png) | ![Phân bổ khách hàng tại B=2%](figures/fig_allocation_b2.png) |

| Đường cong lợi nhuận $Z^*(B)$ & Giá bóng $\lambda(B)$ | Phân bố chênh lệch lợi nhuận Monte Carlo (1.000 lần) |
| :---: | :---: |
| ![Đường cong lợi nhuận và giá bóng](figures/fig_profit_shadow_curve.png) | ![Phân bố Monte Carlo](figures/fig_montecarlo_delta.png) |

---

## Cấu trúc thư mục

```text
rfm-promo-budget-optimization/
├── src/
│   ├── config.py                # Cấu hình trung tâm (mốc thời gian, tham số LP, mã phi hàng hóa)
│   ├── clean_data.py            # Hồ sơ chất lượng dữ liệu gốc & pipeline làm sạch 4 bước
│   ├── verify_clean_data.py     # Kiểm chứng độc lập dữ liệu sạch (11/11 [PASS])
│   ├── rfm_segmentation.py      # Phân khúc RFM, bảng quyết định 27 tổ hợp, CH1/H1
│   ├── verify_phase3.py         # Kiểm chứng độc lập RFM & vết tính tay 3 khách (22/22 [PASS])
│   ├── lp_model.py              # Mô hình LP (HiGHS), ví dụ tính tay 2×2 & xuất Excel Solver
│   ├── run_experiments.py       # Chạy toàn bộ thực nghiệm Giai đoạn 5 (10 bảng trong bài báo)
│   └── make_figures.py          # Vẽ 4 biểu đồ vector (.pdf) & xem nhanh (.png)
├── outputs/                     # Toàn bộ bảng CSV/JSON và báo cáo Markdown kết quả
├── figures/                     # 4 biểu đồ minh họa (.pdf & .png)
├── excel/
│   └── promo_lp_solver.xlsx     # File Excel công thức sống kiểm chứng Solver (Simplex LP)
├── report/
│   ├── main.tex                 # Bản thảo bài báo (XeLaTeX, biên dịch 2 lần)
│   └── main.pdf                 # Bản PDF hoàn chỉnh (15 trang, 0 lỗi)
├── motadetai.txt                # Mô tả đề tài & Tóm tắt / Abstract song ngữ
├── task.md                      # Kế hoạch chi tiết 6 giai đoạn (đã hoàn tất)
├── progress.md                  # Nhật ký tiến trình & toàn bộ số liệu kiểm chứng
└── ASSIGN.md                    # Phân công & hướng dẫn chi tiết cho các thành viên nhóm
```

> **Lưu ý về dữ liệu lớn (`.gitignore`):** `dataset/online_retail_II.xlsx` (~43,5 MB) và `data_processed/online_retail_II_clean.csv` (~78,1 MB) không được push lên GitHub. Tải dữ liệu gốc từ **UCI Machine Learning Repository — Online Retail II (ID 502, CC BY 4.0)**: https://doi.org/10.24432/C5CG6D và đặt vào `dataset/online_retail_II.xlsx`.

---

## Hướng dẫn tái lập toàn bộ kết quả (Giai đoạn 1–6)

### 1. Cài đặt môi trường
Yêu cầu **Python 3.10+** (đã kiểm chứng trên `Python 3.14.6`, Windows, CPU Intel Core i5-13420H, RAM 15,7 GB) và **XeLaTeX** (MiKTeX / TeX Live) nếu muốn biên dịch PDF:

```bash
pip install pandas numpy scipy matplotlib seaborn openpyxl python-calamine psutil
```

### 2. Chạy tuần tự pipeline
```bash
# Giai đoạn 2: Làm sạch & kiểm chứng dữ liệu
python -u src/clean_data.py
python -u src/verify_clean_data.py

# Giai đoạn 3: Phân khúc RFM, bảng quyết định 27 tổ hợp & kiểm chứng CH1/H1
python -u src/rfm_segmentation.py
python -u src/verify_phase3.py

# Giai đoạn 4: Giải mô hình LP, kiểm chứng tay 2×2 & xuất file Excel Solver
python -u src/lp_model.py

# Giai đoạn 5: Chạy toàn bộ thực nghiệm (so sánh 4 phương án, ablation, độ nhạy, hối tiếc, Monte Carlo)
python -u src/run_experiments.py

# Giai đoạn 6: Vẽ 4 biểu đồ báo cáo
python -u src/make_figures.py
```

### 3. Kiểm chứng chéo bằng Excel Solver (Simplex LP)
Mở `excel/promo_lp_solver.xlsx` → sheet `LP_Model_Real` → **Data → Solver** → `Max` ô `O22`, changing cells `N5:N19`, ràng buộc `P22 <= R22` và `B26:B30 <= D26:D30`, tích *Make Unconstrained Variables Non-Negative*, chọn **Simplex LP** → **Solve** và xuất **Sensitivity Report**. (Hướng dẫn chi tiết có trong [ASSIGN.md](ASSIGN.md).)

### 4. Biên dịch báo cáo PDF
```bash
cd report
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
```

---

## Nhóm tác giả & Phân công (CRediT)

| Thành viên | Vai trò |
|---|---|
| **Lâm Thanh Toản** *(tác giả liên hệ: `lttoan@ctuet.edu.vn`)* | Xây dựng ý tưởng và hướng dẫn |
| **Nguyễn Trường Duy** | Xử lý dữ liệu; Cài đặt và chạy thực nghiệm |
| **Châu Quốc Thắng** | Phân tích kết quả và vẽ hình |
| **Nguyễn Thế Hiển** | Kiểm tra kết quả *(Kỹ thuật & Excel Solver)* |
| **Dương Chí An** | Kiểm tra kết quả *(Số liệu & Tài liệu tham khảo)* |
| **Đoàn Thế Thuần** | Hiệu đính bản thảo |

Xem chi tiết nhiệm vụ và checklist rà soát trong [ASSIGN.md](ASSIGN.md).

---

## Nguồn dữ liệu & Giấy phép

- Bộ dữ liệu: **Online Retail II**, UCI Machine Learning Repository (ID 502), giấy phép **CC BY 4.0** — https://doi.org/10.24432/C5CG6D
