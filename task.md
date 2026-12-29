# Kế hoạch thực hiện đề tài (TASK)

**Đề tài:** Tối ưu phân bổ ngân sách ưu đãi theo phân khúc khách hàng RFM bằng quy hoạch tuyến tính  
**Dữ liệu:** `dataset/online_retail_II.xlsx` (1.067.371 dòng, 2 sheet)  
**Báo cáo:** `report/main.tex` (XeLaTeX)

---

## Giai đoạn 1: Chốt thiết kế thực nghiệm & chuẩn bị môi trường (HOÀN TẤT)
- [x] Khảo sát `report/main.tex`, `motadetai.txt` và cấu trúc `dataset/online_retail_II.xlsx`
- [x] Cài đặt gói đọc/ghi dữ liệu Excel (`openpyxl`, `python-calamine`) và `psutil`
- [x] Thiết lập cấu trúc thư mục dự án (`src/`, `outputs/`, `data_processed/`, `excel/`, `figures/`)
- [x] Ghi nhận các tham số mặc định trong `src/config.py` (chờ nhóm xác nhận lại trước Giai đoạn 4 nếu muốn điều chỉnh):
  - Chi phí gửi thông điệp `a`: mặc định `0.0` GBP (khớp Mệnh đề 1)
  - Biên lợi nhuận gộp: `30%`
  - $\kappa_j \in \{0.2, 0.4, 0.6\}$, mức ưu đãi $d_j \in \{5\%, 10\%, 15\%\}$
  - Ngân sách $B \in \{1\%, 2\%, 4\%\}$ doanh thu giai đoạn ước lượng
  - Hạt giống ngẫu nhiên Monte Carlo: `seed = 42`
  - Mốc ngày cắt: Quan sát 1 (`2009-12-01` → `2010-11-30`, $T_0^{(1)} = \text{2010-12-01}$), Ước lượng (90 ngày sau đó); Quan sát 2 (`2010-09-01` → `2011-08-31`, $T_0^{(2)} = \text{2011-09-01}$), Kiểm tra (90 ngày sau đó)

## Giai đoạn 2: Kiểm tra chất lượng & làm sạch dữ liệu (HOÀN TẤT)
- [x] Nạp toàn bộ 2 sheet của `dataset/online_retail_II.xlsx` và kiểm tra trùng lặp chồng lấn (phát hiện 22.523 dòng giao nhau giữa 2 sheet từ `2010-12-01` đến `2010-12-09`)
- [x] Lập hồ sơ chất lượng dữ liệu gốc (`outputs/data_profile_raw.json`, `outputs/suspect_stockcodes.csv`)
- [x] Xây dựng script làm sạch `src/clean_data.py` theo đúng 4 quy tắc trong `report/main.tex`
- [x] Lưu dữ liệu đã làm sạch vào `data_processed/online_retail_II_clean.csv` và báo cáo tác động từng bước vào `outputs/data_cleaning_report.csv`, `outputs/data_cleaning_summary.md`

## Giai đoạn 3: Phân khúc RFM & kiểm tra bảng quyết định
- [ ] Viết hàm tính $R, F, M$ tại thời điểm chốt $T_0$ (hóa đơn hủy trừ vào $M$, không tính vào $F$)
- [ ] Chấm điểm 1–3 cho $R, F, M$ và gán 5 nhóm theo đúng thứ tự luật ưu tiên
- [ ] Xuất và kiểm tra bảng quyết định 27 tổ hợp (đủ, không thiếu, không mâu thuẫn)
- [ ] Ước lượng $n_s, q_s, v_s$ và khoảng tin cậy 95% của $q_s$ cho 2 giai đoạn
- [ ] Đánh giá CH1 & H1 (MAE của $q_s$, số cặp nhóm giữ thứ tự / 10 cặp) — điền Bảng `nhom`

## Giai đoạn 4: Xây dựng & kiểm chứng chéo mô hình LP (Python + Excel Solver)
- [ ] Kiểm chứng ví dụ nhỏ tính tay đối chiếu Python vs Excel đến 4 chữ số thập phân
- [ ] Xây dựng mô hình LP (15 biến, 6 ràng buộc) bằng Python (`scipy.optimize.linprog` / HiGHS)
- [ ] Tạo file Excel mẫu trong `excel/` cấu hình sẵn công thức và Solver (Simplex LP) để đối chiếu nghiệm và giá bóng $\lambda$

## Giai đoạn 5: Chạy toàn bộ thực nghiệm theo bài báo
- [ ] So sánh 4 phương án tại $B \in \{1\%, 2\%, 4\%\}$ trên ước lượng & kiểm tra (CH2, H2 — Bảng `tong`, `lg`)
- [ ] Kiểm chứng tổng hợp 3 giả thuyết H1, H2, H3 (Bảng `gt`)
- [ ] Phân tích đóng góp thành phần / Ablation tại $B = 2\%$ (Bảng `bo`)
- [ ] Phân tích độ nhạy giá bóng $\lambda$ và tìm ngưỡng dừng tăng ngân sách (CH3, H3 — Bảng `gb`)
- [ ] Lập bảng hối tiếc (Minimax Regret) tại $B = 2\%$ (Bảng `ht`)
- [ ] Mô phỏng Monte Carlo 1.000 lần với seed cố định (Bảng `tke`)
- [ ] Đo thời gian (giây) & bộ nhớ đỉnh (MB) từng bước (Bảng `tg`)
- [ ] Chọn và phân tích 3 khách hàng minh họa (Bảng `ca`)

## Giai đoạn 6: Trực quan hóa, hoàn thiện `report/main.tex` & biên dịch PDF
- [ ] Vẽ bộ biểu đồ kết quả vào `figures/`
- [ ] Điền toàn bộ `\so{}` và chọn `\dien{...}` trong `report/main.tex`, đồng bộ `motadetai.txt`
- [ ] Hoàn thiện mục Tuyên bố (link mã nguồn, CRediT, kinh phí, cấu hình máy)
- [ ] Kiểm tra chéo tính nhất quán số liệu bảng – hình – văn bản
- [ ] Biên dịch `report/main.tex` bằng XeLaTeX 2 lần và kiểm tra PDF đầu ra
