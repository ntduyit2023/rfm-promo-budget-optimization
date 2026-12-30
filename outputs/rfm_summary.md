# Tóm tắt kết quả Giai đoạn 3: Phân khúc RFM & kiểm chứng CH1/H1

- **Thời gian tính RFM:** 0.32s | **Tổng thời gian:** 1.1s | **RAM (RSS):** 142.55 MB
- **Obs1 (`2009-12-01` → `2010-12-01`):** **4,239** khách (`F>=1`; loại `28` khách chỉ có đơn hủy; `q33(F)=1.0`, `q67(F)=4.0`, `q33(M)=382.74`, `q67(M)=1,208.18`).
- **Est 90d (`2010-12-01` → `2011-03-01`):** DT ròng toàn bộ = **1,453,342.43 GBP** | AOV (Obs1) = **457.97 GBP** | AOV (Est) = **466.07 GBP**.
- **Obs2 (`2010-09-01` → `2011-09-01`):** **4,324** khách (`F>=1`; loại `17` khách chỉ có đơn hủy; `q33(F)=1.0`, `q67(F)=3.0`, `q33(M)=372.80`, `q67(M)=1,071.32`).
- **Val 90d (`2011-09-01` → `2011-11-30`):** DT ròng toàn bộ = **2,955,572.66 GBP** | AOV (Obs2) = **459.30 GBP** | AOV (Val) = **490.84 GBP**.

## Bảng tổng hợp 5 nhóm (chuẩn bị cho Bảng `nhom`)

| Nhóm | n_est | % KH est | % DT est | q_est | CI 95% est | v_est (GBP) | n_val | q_val | v_val (GBP) | |Δq| |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Trung thành | 900 | 21.23% | 61.40% | 0.6678 | [0.637, 0.699] | 438.59 | 703 | 0.8179 | 746.05 | 0.1501 |
| Nguy cơ rời bỏ | 241 | 5.69% | 6.91% | 0.3112 | [0.253, 0.370] | 155.90 | 687 | 0.5444 | 229.08 | 0.2332 |
| Mới | 268 | 6.32% | 1.34% | 0.2239 | [0.174, 0.274] | 135.08 | 118 | 0.4492 | 423.84 | 0.2253 |
| Bình thường | 2,075 | 48.95% | 27.96% | 0.2973 | [0.278, 0.317] | 174.33 | 1,584 | 0.5328 | 232.01 | 0.2355 |
| Không ưu tiên | 755 | 17.81% | 2.40% | 0.0715 | [0.053, 0.090] | 128.92 | 1,232 | 0.2403 | 139.66 | 0.1687 |

## Kiểm chứng CH1 & H1
- **MAE của $q_s$:** **0.2026** (20.26 điểm phần trăm).
- **Số cặp nhóm giữ nguyên thứ tự theo $q_s$:** **10 / 10** cặp.
- **Thứ tự giảm dần `q_est`:** Trung thành > Nguy cơ rời bỏ > Bình thường > Mới > Không ưu tiên
- **Thứ tự giảm dần `q_val`:** Trung thành > Nguy cơ rời bỏ > Bình thường > Mới > Không ưu tiên
- **Nhóm ổn định nhất:** Trung thành | **Nhóm thay đổi nhiều nhất:** Bình thường
- **Nhóm có khoảng tin cậy 95% của $q_s$ rộng nhất (Est):** Nguy cơ rời bỏ
- **Kết luận H1:** Ủng hộ