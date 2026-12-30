# Tóm tắt kết quả thực nghiệm Giai đoạn 5

## 1. So sánh hiệu quả tổng thể (Bảng `tong`)
| method | budget_ratio | profit_est | profit_val | spend_est |
|---|---|---|---|---|
| Chia đều | 1% | 538.67 | 1385.2 | 14533.42 |
| Ưu tiên trung thành | 1% | 979.82 | 856.6 | 14533.42 |
| Ưu tiên nguy cơ rời bỏ | 1% | 92.42 | 767.63 | 14533.42 |
| Quy hoạch tuyến tính | 1% | 2230.65 | 5139.67 | 14533.42 |
| Chia đều | 2% | 1077.33 | 2770.4 | 29066.85 |
| Ưu tiên trung thành | 2% | 1959.65 | 1713.19 | 29066.85 |
| Ưu tiên nguy cơ rời bỏ | 2% | 746.03 | 2311.91 | 29066.85 |
| Quy hoạch tuyến tính | 2% | 4184.25 | 6649.71 | 29066.85 |
| Chia đều | 4% | 2154.66 | 5540.8 | 58133.7 |
| Ưu tiên trung thành | 4% | 2489.5 | 5139.59 | 58133.7 |
| Ưu tiên nguy cơ rời bỏ | 4% | 2053.27 | 5400.48 | 58133.7 |
| Quy hoạch tuyến tính | 4% | 4556.02 | 7148.51 | 48139.01 |

## 2. Phân bổ tối ưu LP tại B = 2% (Bảng `lg`)
| segment | 5% | 10% | 15% |
|---|---|---|---|
| Trung thành | 800.85 | 0.0 | 0.0 |
| Nguy cơ rời bỏ | 0.0 | 0.0 | 0.0 |
| Mới | 268.0 | 0.0 | 0.0 |
| Bình thường | 2075.0 | 0.0 | 0.0 |
| Không ưu tiên | 755.0 | 0.0 | 0.0 |

## 3. Đóng góp thành phần / Ablation tại B = 2% trên Val (Bảng `bo`)
| variant | profit_val | change_pct |
|---|---|---|
| Quy trình đầy đủ | 6649.71 | 0.0 |
| Bỏ phân nhóm (dùng chung q, v) | 21886.24 | 229.13 |
| Bỏ khoản q_s*d_j khỏi hàm mục tiêu | 6666.48 | 0.25 |
| Chỉ dùng một mức ưu đãi 10% | 8552.74 | 28.62 |
| Thay 5 nhóm RFM bằng 3 nhóm theo M | 4997.83 | -24.84 |

## 4. Giá bóng λ (Bảng `gb`) & Điểm bão hòa
| budget_ratio | budget_gbp | scenario | profit_opt | spend | shadow_price_lambda |
|---|---|---|---|---|---|
| 1% | 14533.42 | kappa_x0.5 | 0.0 | 0.0 | 0.0 |
| 2% | 29066.85 | kappa_x0.5 | 0.0 | 0.0 | 0.0 |
| 4% | 58133.7 | kappa_x0.5 | 0.0 | 0.0 | 0.0 |
| 1% | 14533.42 | base | 2230.65 | 14533.42 | 0.143081 |
| 2% | 29066.85 | base | 4184.25 | 29066.85 | 0.133924 |
| 4% | 58133.7 | base | 4556.02 | 48139.01 | 0.0 |
| 1% | 14533.42 | kappa_x1.5 | 9554.33 | 14533.42 | 0.6495 |
| 2% | 29066.85 | kappa_x1.5 | 18615.4 | 29066.85 | 0.615119 |
| 4% | 58133.7 | kappa_x1.5 | 29945.2 | 58133.7 | 0.210612 |

- Điểm bão hòa (λ = 0): `{'kappa_x0.5': 0.05, 'base': 3.35, 'kappa_x1.5': None}` (% doanh thu kỳ Est).

## 5. Bảng hối tiếc tại B = 2% (Bảng `ht`)
| method | regret_kappa_x0.5 | regret_base | regret_kappa_x1.5 | max_regret |
|---|---|---|---|---|
| Chia đều | 414.86 | 3106.92 | 5798.97 | 5798.97 |
| Ưu tiên trung thành | 803.53 | 2224.6 | 3645.67 | 3645.67 |
| Ưu tiên nguy cơ rời bỏ | 533.67 | 3438.22 | 6342.77 | 6342.77 |
| Quy hoạch tuyến tính | 0.0 | 0.0 | 0.0 | 0.0 |

## 6. Monte Carlo 1.000 lần (Bảng `tke`)
| comparison | mean_delta | ci95_low | ci95_high | win_rate_pct | contains_zero |
|---|---|---|---|---|---|
| Tối ưu và chia đều | 3038.05 | 561.13 | 5682.4 | 100.0 | False |
| Tối ưu và ưu tiên trung thành | 2165.65 | 405.86 | 4178.6 | 99.3 | False |
| Tối ưu và ưu tiên nguy cơ rời bỏ | 3369.9 | 654.93 | 6231.05 | 100.0 | False |

## 7. Giả thuyết H1–H3 (Bảng `gt`)
- **H1:** 10 / 10 cặp → **Ủng hộ**
- **H2:** 3 / 3 mức → **Ủng hộ**
- **H3:** 0.1431; 0.1339; 0.0000 → **Ủng hộ**