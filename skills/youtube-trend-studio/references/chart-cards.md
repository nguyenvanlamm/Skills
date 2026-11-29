# Biểu đồ và bản đồ cho video dài bằng `chart_cards.py`

Mỗi thẻ là một ảnh 1920×1080 theo màu và font của kênh, dùng làm `image` của một cảnh. Không cần viết code cho từng video: mô tả các thẻ trong `videos/<slug>/charts.json`.

```bash
.venv/bin/python $SKILL/scripts/chart_cards.py videos/<slug>            # mọi thẻ → assets/charts/<id>.png
.venv/bin/python $SKILL/scripts/chart_cards.py videos/<slug> --only gia
```

Mọi thẻ bắt buộc có `title` và `source`. Thiếu `source` thì script dừng: kênh hứa số nào cũng có nguồn, và nguồn ghi ngay trên hình. `sub` là dòng phụ dưới tiêu đề, không bắt buộc.

```json
{
 "gia": {"kind": "bars", "title": "Giá tỏi ở chợ đầu mối", "sub": "nghìn đồng mỗi ký",
         "source": "Báo X, 11/2025", "unit": "nghìn",
         "rows": [{"label": "Tỏi Trung Quốc", "value": 55, "hi": 75, "color": "orange"},
                  {"label": "Tỏi Lý Sơn", "value": 110, "color": "green"}]},
 "san-luong": {"kind": "line", "title": "Sản lượng theo năm", "source": "FAOSTAT", "unit": "triệu tấn",
               "x": [2019, 2020, 2021, 2022, 2023],
               "series": [{"name": "Trung Quốc", "values": [23, 20.5, 21, 20, 21.5]},
                          {"name": "Việt Nam", "values": [1.2, 1.1, 1.3, 1.2, 1.4]}]},
 "thue": {"kind": "stat", "title": "Thuế chống bán phá giá của Mỹ", "source": "USITC",
          "value": "376%", "caption": "áp lên tỏi Trung Quốc"},
 "quy-mo": {"kind": "compare", "title": "Hai mô hình", "source": "…",
            "items": [{"label": "Kim Hương", "value": "46.000 ha", "note": "một huyện"},
                      {"label": "Lý Sơn", "value": "330 ha", "note": "cả đảo"}]},
 "tuyen": {"kind": "map", "title": "Từ Sơn Đông tới Lạng Sơn", "source": "Natural Earth",
           "bounds": [100, 8, 125, 40], "countries": {"VNM": "red"},
           "markers": [{"at": [116.3, 35.07], "label": "Kim Hương"},
                       {"at": [106.76, 21.85], "label": "Lạng Sơn", "side": "left", "color": "yellow"}],
           "routes": [{"from": [116.3, 35.07], "to": [106.76, 21.85]}]}
}
```

| `kind` | Dùng khi | Trường |
|---|---|---|
| `bars` | So vài giá trị cùng đơn vị | `rows` `[{"label", "value", "hi", "color", "text"}]`: `hi` vẽ thêm khoảng từ `value` tới `hi`; `text` thay cho số tự ghi. `unit`, `max` |
| `line` | Một hay vài chuỗi theo thời gian | `x`, `series` `[{"name", "values", "color"}]` (`null` cho điểm thiếu), `unit`, `min`, `max` |
| `stat` | Một con số cần nhớ | `value` (chuỗi, đã định dạng), `caption`, `color` |
| `compare` | Hai con số đối nhau | `items` (2 phần tử: `label`, `value`, `note`, `color`), `versus: false` để bỏ chữ "vs" |
| `map` | Chỉ vị trí và tuyến đường | `bounds` `[kinh tây, vĩ nam, kinh đông, vĩ bắc]`, `countries` `{mã: màu}`, `markers` `[{"at", "label", "side", "color"}]`, `routes` `[{"from", "to", "color"}]` |

Thẻ `map` dùng phép chiếu trụ đơn giản cho một vùng nhỏ, chỉ để định vị. Đừng dùng nó để so kích thước các nước; việc đó thuộc về `map_short.py`, nơi mọi hình đều giữ đúng diện tích.

Số trong `value` của `bars` và `line` là số thật, script tự định dạng kiểu Việt Nam. Trục của `line` bắt đầu từ 0 khi mọi giá trị không âm, để độ dốc không bị phóng đại; chỉ đặt `min` khác khi có lý do và nói rõ điều đó trong lời đọc.

Biểu đồ cần kiểu chưa có (hình vuông diện tích, chấm đếm, lát cắt đất) thì viết riêng trong `tools/` của dự án, dùng `dtg_common.py` cho màu và font. `tools/render_toi_charts.py` là ví dụ.
