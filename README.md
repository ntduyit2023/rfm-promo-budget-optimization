# Tối ưu phân bổ ngân sách ưu đãi theo phân khúc khách hàng RFM bằng quy hoạch tuyến tính

Kho lưu trữ mã nguồn, kết quả thực nghiệm và bản thảo bài báo của đề tài môn Hệ trợ giúp quyết định (DSS), Khoa Công nghệ thông tin, Trường Đại học Kỹ thuật -- Công nghệ Cần Thơ.

## Cấu trúc thư mục

- `report/main.tex` — Bản thảo bài báo (biên dịch bằng XeLaTeX 2 lần).
- `motadetai.txt` — Mô tả đề tài và Tóm tắt/Abstract song ngữ.
- `task.md` & `progress.md` — Kế hoạch các giai đoạn và nhật ký tiến trình thực hiện.
- `src/` — Mã nguồn Python:
  - `config.py` — Cấu hình trung tâm (mốc thời gian, tham số mô hình, mã `StockCode` phi hàng hóa).
  - `clean_data.py` — Lập hồ sơ chất lượng dữ liệu gốc và pipeline làm sạch.
- `outputs/` — Báo cáo hồ sơ chất lượng dữ liệu, thống kê từng bước làm sạch và danh sách mã nghi phi hàng hóa.
- `dataset/` *(không push lên GitHub do dung lượng ~43,5 MB)* — Đặt file `online_retail_II.xlsx` tải từ UCI Machine Learning Repository: Online Retail II (ID 502, CC BY 4.0, https://doi.org/10.24432/C5CG6D).
- `data_processed/` *(không push lên GitHub do dung lượng ~78 MB, tự sinh khi chạy `clean_data.py`)*.

## Tái lập Giai đoạn 1–2

```bash
pip install pandas numpy scipy matplotlib seaborn openpyxl python-calamine psutil
python -u src/clean_data.py
```

Kết quả làm sạch sẽ được lưu vào `data_processed/online_retail_II_clean.csv` và các báo cáo tổng hợp trong `outputs/`.
