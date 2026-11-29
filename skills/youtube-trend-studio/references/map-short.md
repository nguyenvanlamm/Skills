# Short bản đồ bằng `map_short.py`

Mục lục: 1. Quy trình · 2. Khối `map` · 3. Các kiểu cảnh · 4. Chữ và biến số · 5. Giới hạn

Một Short bản đồ không cần viết code: mỗi cảnh trong `storyboard.json` mang một khối `map` mô tả hình, script lo lời đọc, thời lượng và clip.

## 1. Quy trình

```bash
# 1. Viết storyboard với khối map, chưa cần lời đọc hoàn chỉnh. Lấy số trước:
.venv/bin/python $SKILL/scripts/map_short.py videos/<slug> --facts
# 2. Viết lời đọc theo đúng các số đó, rồi xem khung hình (2 ảnh mỗi cảnh, trong assets/clips/):
.venv/bin/python $SKILL/scripts/map_short.py videos/<slug> --still
# 3. Dựng clip. Script tự điền trường "video" cho từng cảnh:
.venv/bin/python $SKILL/scripts/map_short.py videos/<slug>
# 4. Ghép thành video:
.venv/bin/python $SKILL/scripts/build_video.py videos/<slug>/storyboard.json \
  --out videos/<slug>/build --tts files --audio-dir videos/<slug>/build/tts
```

`--facts` in ra diện tích, tỉ lệ, khoảng cách, số hình xếp vừa, tính từ Natural Earth. Đây là số sẽ hiện trên hình, nên lời đọc phải khớp với nó. Đối chiếu với một nguồn công bố và ghi cả hai vào `sources.md`; Natural Earth 1:50m thường lệch 1 đến 3% so với số chính thức (Việt Nam 327.848 km² so với 331.000 km²), nên trong lời đọc nói "khoảng".

Lời đọc được tạo bằng edge-tts vào `build/tts/<id>.mp3` và chỉ tạo lại khi câu chữ, giọng hoặc tốc độ đổi. Sửa lời một cảnh thì chạy lại bước 3 với `--only <id>` rồi bước 4. Có file thu âm riêng thì đặt vào `build/tts/`, tự ghi `durations.json` và thêm `--no-tts`.

## 2. Khối `map`

Khối `map` ở gốc storyboard là mặc định cho mọi cảnh; khối `map` trong từng cảnh ghi đè lên nó.

```json
{"resolution": [1080, 1920], "voice": "vi-VN-NamMinhNeural", "tts": "files",
 "map": {"shape": "VNM", "onto": "RUS", "focus": ["RUS"]},
 "scenes": [
  {"id": "hook", "layout": "caption", "narration": "…",
   "map": {"kind": "drop", "at": [37.6, 55.75], "header": ["BAO NHIÊU VIỆT NAM", "NHÉT VỪA NƯỚC NGA?"]}}
 ]}
```

| Trường chung | Ý nghĩa |
|---|---|
| `kind` | Kiểu cảnh, xem mục 3 |
| `shape` | Nước đem đi so (mã ADM0_A3: `VNM`, `RUS`, `FRA`, `USA`…). Sai mã thì script gợi ý mã đúng |
| `onto` | Nước làm nền so sánh |
| `focus` | Danh sách mã nước để đóng khung bản đồ. Thiếu thì dùng `onto` |
| `center`, `span_km` | Tự đặt tâm `[kinh độ, vĩ độ]` và bề ngang khung nhìn khi `focus` không đủ |
| `header` | Một hoặc hai dòng chữ lớn phía trên; dòng hai màu vàng |
| `sub` | Dòng chữ nhỏ dưới header |
| `footer` | `[số lớn, chú thích]` phía dưới bản đồ |

Cảnh không có khối `map` (ví dụ một cảnh ảnh) được `build_video.py` dựng như thường.

## 3. Các kiểu cảnh

| `kind` | Hình | Trường riêng | Số tính ra |
|---|---|---|---|
| `drop` | `shape` đúng tỉ lệ rơi xuống `onto` | `at` (mặc định giữa `onto`), `angle`, `label` `[tên, ghi chú]` | diện tích hai nước, tỉ lệ |
| `chain` | Các bản sao `shape` nối đuôi dọc một đường | `path` `[[kinh, vĩ], …]`, `shape_length_km` (chiều dài thật một bản sao đại diện; mặc định là trục dài nhất của hình) | chiều dài đường, số bản sao |
| `pack` | Xếp nguyên hình `shape` vào trong `onto`, đếm từng hình | `step_km` (lưới thử, mặc định theo cỡ hình) | số hình xếp vừa |
| `fill` | Tô dần `onto`, số chạy tới tỉ lệ diện tích | `after_pack` (giữ các hình của cảnh `pack` rồi mờ đi), `from`, `to` | diện tích, tỉ lệ |
| `side` | Hai nước đặt cạnh nhau cùng tỉ lệ, kèm diện tích | `parts` | diện tích, tỉ lệ |
| `highlight` | Tô màu vài nước trên bản đồ | `countries` `{"LAO": "yellow"}`, `labels` `[{"at": [kinh, vĩ], "text": "…"}]` | không |
| `distance` | Vẽ đường nối theo cung lớn, hiện số km | `lines` `[{"from": […], "to": […], "label": "…", "color": "red"}]` | km từng đường |
| `bars` | So hai dãy số bằng cột ngang, không có bản đồ | `names` `[A, B]`, `rows` `[{"label", "note", "a", "b"}]`, `colors` | không |
| `choice` | Câu hỏi hai lựa chọn để kết | `options` `[{"title", "sub", "shape"}]`, `prompt` | không |

Màu nhận tên (`red`, `yellow`, `blue`, `orange`, `green`, `white`, `muted`) hoặc mã hex.

Cảnh `pack` chỉ dùng phần đất liền lớn nhất của `shape`, vì phải xếp nguyên một khối. Kết quả được lưu ở `assets/packing_*.json`; lần chạy đầu với một nước lớn mất vài giây tới vài phút.

## 4. Chữ và biến số

Trong `header`, `sub`, `footer` có thể chèn số do script tính, viết trong ngoặc nhọn. Số hiện theo kiểu Việt Nam (chấm ngăn nghìn, phẩy thập phân).

| Biến | Có ở kiểu | Ví dụ |
|---|---|---|
| `{name_a}`, `{name_b}` | drop, pack, fill, side | Việt Nam, Nga |
| `{area_a}`, `{area_b}` | drop, pack, fill, side | 327.848 |
| `{ratio}`, `{ratio_int}` | drop, pack, fill, side | 51,7 và 51 |
| `{count}` | pack | 17 |
| `{km}`, `{unit_km}`, `{copies}` | chain | 9.170, 1.650, 5,5 |
| `{km}` | distance (đường đầu tiên) | 3.676 |

Dùng biến không có ở kiểu cảnh đó thì script dừng và liệt kê biến dùng được. Chữ quá dài tự thu nhỏ cho vừa bề ngang; vẫn nên giữ header dưới khoảng 22 ký tự mỗi dòng.

## 5. Giới hạn

- Chỉ dựng khung dọc 1080×1920. Video dài dùng `chart_cards.py`.
- Mọi bản đồ dùng phép chiếu Lambert giữ đúng diện tích, tâm đặt ở vùng `focus`. Hình dạng méo dần khi ra xa tâm, nên đừng đóng khung quá nửa địa cầu.
- Natural Earth vẽ Crimea trong Nga; script trả nó về Ukraine theo biên giới được quốc tế công nhận.
- Dữ liệu 1:50m không có Hoàng Sa và Trường Sa. Khi bản đồ đóng khung Biển Đông, thêm hai nhãn bằng `labels` của cảnh `highlight` (Hoàng Sa khoảng `[112, 16.5]`, Trường Sa khoảng `[114, 10]`).
- Kiểu cảnh chưa có (ví dụ ghép nhiều mảnh thành một nước, biên giới đổi theo thời gian) thì viết code riêng trong `tools/` của dự án, dùng `dtg_common.py` cho bản đồ và màu, rồi đưa clip vào trường `video` của cảnh. Nếu kiểu đó dùng lại được, thêm nó vào `map_short.py` thay vì để ở một video.
