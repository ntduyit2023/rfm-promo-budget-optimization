# Báo cáo kiểm chứng ví dụ nhỏ tính tay vs Python (Giai đoạn 4)

## 1. Dữ liệu ví dụ (2 nhóm × 2 mức ưu đãi, $a = 0$, $B = 600$)
| Nhóm | Mức | $d_j$ | $u_{sj}$ | $g_{sj}$ | $h_{sj}$ | $g_{sj}/h_{sj}$ |
|---|---|---:|---:|---:|---:|---:|
| Nhóm A | 5% | 5.00 | 0.0500 | 7.2500 | 2.7500 | 2.636364 |
| Nhóm A | 10% | 10.00 | 0.1000 | 14.0000 | 6.0000 | 2.333333 |
| Nhóm B | 5% | 5.00 | 0.0320 | 3.6400 | 1.1600 | 3.137931 |
| Nhóm B | 10% | 10.00 | 0.0640 | 6.9600 | 2.6400 | 2.636364 |

## 2. Đối chiếu nghiệm tối ưu (Python HiGHS vs Tính tay)
- **Giá trị mục tiêu $Z^*$:** Python = `1547.692308` | Tính tay = `1547.692308` | Sai lệch = `0.00e+00` (**ĐẠT**)
- **Giá bóng $\lambda^*$:** Python = `2.076923` | Tính tay = `2.076923` | Sai lệch = `1.33e-15` (**ĐẠT**)
- **Sai lệch lớn nhất biến quyết định $x_{sj}$:** `2.84e-14` (**ĐẠT**)
- **Nghiệm:** `A-5% = 81.230769`, `A-10% = 18.769231`, `B-5% = 0.000000`, `B-10% = 100.000000`

*(Xem sheet `HandCheck_2x2` và `LP_Model_Real` trong `excel/promo_lp_solver.xlsx` để kiểm chứng bằng Excel Solver Simplex LP.)*