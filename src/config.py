"""Cấu hình trung tâm cho dự án tối ưu phân bổ ngân sách ưu đãi theo RFM + LP."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "dataset" / "online_retail_II.xlsx"
DATA_PROCESSED_DIR = ROOT / "data_processed"
OUTPUTS_DIR = ROOT / "outputs"
EXCEL_DIR = ROOT / "excel"
FIGURES_DIR = ROOT / "figures"

# Đảm bảo thư mục tồn tại khi chạy
for _d in (DATA_PROCESSED_DIR, OUTPUTS_DIR, EXCEL_DIR, FIGURES_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Thời điểm chốt và cửa sổ thời gian (theo Bảng "Các mốc thời gian" trong report/main.tex)
OBS1_START = "2009-12-01"
T0_1 = "2010-12-01"          # Quan sát 1: [2009-12-01, 2010-12-01) -> 12/2009 - 11/2010
EST_DAYS = 90                # Ước lượng: 90 ngày sau T0_1

OBS2_START = "2010-09-01"
T0_2 = "2011-09-01"          # Quan sát 2: [2010-09-01, 2011-09-01) -> 09/2010 - 08/2011
VAL_DAYS = 90                # Kiểm tra: 90 ngày sau T0_2

# Tham số mô hình kinh tế & tối ưu (mặc định; nhóm có thể điều chỉnh trước Giai đoạn 4)
GROSS_MARGIN = 0.30          # Biên lợi nhuận gộp giả định 30%
DISCOUNT_RATES = [0.05, 0.10, 0.15]   # 5%, 10%, 15% giá trị đơn trung bình
KAPPA = [0.2, 0.4, 0.6]               # Độ nhạy xác suất mua ứng với 3 mức ưu đãi
MESSAGE_COST = 0.0                    # Chi phí gửi một thông điệp a (mặc định 0.0 để khớp Mệnh đề 1)
BUDGET_RATIOS = [0.01, 0.02, 0.04]    # 1%, 2%, 4% doanh thu giai đoạn ước lượng
SENSITIVITY_MULTIPLIERS = [0.5, 1.0, 1.5]
MONTE_CARLO_RUNS = 1000
RANDOM_SEED = 42

# Các mã StockCode phi hàng hóa phổ biến trong Online Retail II
# (sẽ được đối chiếu và xác nhận lại từ kết quả profiling thực tế)
NON_PRODUCT_CODES = {
    "POST",          # Postage (phí bưu điện)
    "DOT",           # DOTCOM POSTAGE
    "M",             # Manual (điều chỉnh thủ công)
    "BANK CHARGES",  # Phí ngân hàng
    "D",             # Discount
    "C2",            # Carriage
    "CRUK",          # CRUK Commission
    "PADS",          # PADS TO MATCH ALL CUSHIONS (cần kiểm tra khi profiling)
    "ADJUST",        # Adjustment by john on 26/01/2010
    "ADJUST2",       # Adjustment by Peter on Jun 2010
    "TEST001",       # Dòng test
    "TEST002",       # Dòng test
    "S",             # Samples
    "B",             # Adjust bad debt
    "AMAZONFEE",     # Amazon Fee
    "23444",         # Next Day Carriage (phí giao hàng nhanh dạng mã 5 số)
}

# Tên 5 phân khúc RFM theo đúng thứ tự trong report/main.tex
SEGMENTS = [
    "Trung thành",
    "Nguy cơ rời bỏ",
    "Mới",
    "Bình thường",
    "Không ưu tiên",
]
