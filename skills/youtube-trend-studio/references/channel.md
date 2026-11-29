# Hồ sơ kênh "Đo Thế Giới"

Mục lục: 1. Kênh là gì · 2. Bốn trụ cột nội dung · 3. Bốn định dạng · 4. Kênh mẫu đang theo dõi · 5. Nhận diện · 6. Thư mục dự án và công cụ · 7. Cam kết với khán giả

Mọi video skill này làm ra đều thuộc kênh này. Khi hồ sơ và một yêu cầu cụ thể của người dùng khác nhau, làm theo người dùng rồi hỏi họ có muốn cập nhật hồ sơ không.

## 1. Kênh là gì

- **Tên:** Đo Thế Giới. **Handle:** `@dothegioi`. **ID kênh:** `UCWtk4yL8ma-6h6cEDYjvRHg` (API trả về ngày 2026-11-29; lúc đó kênh chưa có video công khai nào).
- **Khẩu hiệu:** hiểu thế giới qua bản đồ và con số.
- **Lời hứa:** mỗi video chọn một câu hỏi tưởng đơn giản, rồi đo, so sánh và lần theo số liệu tới tận câu trả lời.
- **Khán giả:** người Việt, tiếng Việt, thị trường VN. Việt Nam là thước đo cho mọi so sánh.
- **Giọng:** xưng "mình" và "bạn", kể chậm rãi, nghiêm túc mà gần gũi, không giật gân.

## 2. Bốn trụ cột nội dung

| Trụ cột | Ví dụ | Kiểm tra trước khi nhận chủ đề |
|---|---|---|
| Bản đồ so sánh | Kích thước thật của các nước, khoảng cách, dân số | Có một biến đổi hình học mắt thấy ngay (dời, chồng, nhét vừa, ghép, kéo dài) và kết quả gây bất ngờ |
| Kinh tế đời thường | Giá cả, nông sản, chuyện tiền bạc quanh ta | Có một nghịch lý người xem thấy tận mắt ngoài chợ, và Việt Nam nằm trong câu chuyện |
| Lịch sử và bí ẩn | Chuyện xưa kể lại bằng bản đồ | Kể được bằng bản đồ hoặc sơ đồ tự dựng, không cần footage tư liệu |
| Khoa học và tâm lý | Vì sao mọi thứ vận hành như thế | Có số đo được và một điểm so sánh quen thuộc |

Chủ đề nằm ngoài bốn trụ cột thì không làm cho kênh này, dù nó đang hot. Tránh thêm: tin nóng, chính trị, tranh chấp lãnh thổ, và chủ đề chỉ là danh sách chữ không có gì để đo.

## 3. Bốn định dạng

Chi tiết và bằng chứng nằm trong các file blueprint ở `research/` của dự án. Đọc blueprint tương ứng trước khi viết kịch bản.

| | Short bản đồ | Video dài giải thích | Video dọc lịch sử | Khoa học đời thường |
|---|---|---|---|---|
| Trụ cột | Bản đồ so sánh | Kinh tế đời thường | Lịch sử và bí ẩn | Khoa học và tâm lý |
| Blueprint | `blueprint_shorts-ban-do.md` | `blueprint_xb-giai-thich.md` | `blueprint_toa-do-xua.md` | `blueprint_kr-kien-thuc.md` |
| Khung hình | 1080×1920 | 1920×1080 | 1080×1920 | 1920×1080 |
| Độ dài | 45 đến 60 giây | 9 đến 13 phút | khoảng 2 phút 30 | 8 đến 9 phút |
| Số cảnh | 6 đến 8 | 50 đến 80, khoảng 10 giây mỗi cảnh | 12 đến 15 | 45 đến 55 |
| Hook | Câu so sánh nghịch lý trong 5 giây đầu | Một con số ngoài chợ, rồi tin đồn người xem đang nghĩ | Câu hỏi "vì sao" về một công trình hay địa danh | Chỉ vào một chi tiết của vật ai cũng thấy mỗi ngày |
| Thân | 3 đến 4 con số, số lớn nhất để cuối | Tự nhiên → hệ thống → logistics → gỡ tin đồn → lật về Việt Nam | Theo blueprint | Chưa xác định; lấy phụ đề một outlier trước video đầu |
| Kết | Câu hỏi hai lựa chọn cho bình luận | Lời khuyên cho người mua, câu hỏi bình luận hai vế | Theo blueprint | Theo blueprint |
| Hình | Bản đồ động từ `map_short.py` | Ảnh AI có nhãn, xen thẻ từ `chart_cards.py` | Thẻ bản đồ, sơ đồ tự dựng, ảnh AI cho cảnh công trường | Ảnh AI có nhãn cho vật chính, xen thẻ số liệu và sơ đồ |
| Tiêu đề | "Bao Nhiêu Việt Nam Nhét Vừa [nước X]?", có cờ emoji và `#shorts` | "Tại Sao [X] Rẻ Như Cho Mà [Y] Vẫn …?", khoảng 60 ký tự | "Vì Sao [công trình] …?" | "Tại Sao [vật quen] Phải Có [chi tiết lạ]?" |

Điều đã thấy thua ở các kênh mẫu, không lặp lại: video dài của kênh chuyên Shorts, so sánh mà kết quả không bất ngờ, danh sách chữ, chủ đề văn hoá chung chung không có Việt Nam, và "khoa học lớn" ở xa đời sống (vũ trụ, đáy biển, lõi Trái Đất).

## 4. Kênh mẫu đang theo dõi

| Kênh | Định dạng học theo | Trụ cột |
|---|---|---|
| `@tconnectkhampha` | Short bản đồ, lời kể có Việt Nam | Bản đồ so sánh |
| `@geospacez` | Short bản đồ, động tác dời và nhét vừa | Bản đồ so sánh |
| `@atlastihon` | Short bản đồ tiếng Việt ("Việt Nam to hơn bạn nghĩ", 475.9K view với 4.5K sub) | Bản đồ so sánh |
| `@geocartovia` | Lịch sử qua bản đồ biến đổi | Lịch sử và bí ẩn |
| `@toadoxua` | Video dọc "Vì sao công trình…" | Lịch sử và bí ẩn |
| `@xbgiaithich` | Video dài "Tại sao X rẻ như cho" | Kinh tế đời thường |
| `@krkienthuc` | "Vật quen có chi tiết lạ để làm gì?" | Khoa học và tâm lý |

`yt_research.py watch` đọc danh sách này từ `assets/model_channels.txt`; sửa một nơi thì sửa cả hai. Sáu kênh còn lại lấy từ `research/shortlist.md` ngày 2026-11-28. `@atlastihon` thêm ngày 2026-11-29 từ `research/video_outliers_ban-do.md`: một kênh Việt nhỏ, mới (45 ngày), có Short bản đồ đi xa hơn tệp đăng ký hơn 100 lần, là bằng chứng trực tiếp rằng khán giả Việt xem dạng này. Kênh chưa có blueprint riêng và chưa được xem video; dùng blueprint Short bản đồ cho tới khi phân tích.

Đã xem và không nhận: `@bandoneunhu` (view cao nhưng là Shorts mô phỏng "các nước sinh tồn" kiểu trò chơi, không đo hay so sánh gì thật, 34 video mỗi tuần).

## 5. Nhận diện

- **Màu:** nền `#0b1020`, chữ `#f5f7fc`, chữ phụ `#a0acc8`, vàng nhấn `#ffcd00`, đỏ `#da251d`.
- **Font:** Be Vietnam Pro (SIL OFL), `assets/fonts/` của dự án. Thân chữ dùng Medium, tiêu đề dùng ExtraBold.
- **Giọng đọc:** `vi-VN-NamMinhNeural`.
- **Bản đồ:** dữ liệu Natural Earth 1:50m (public domain). Mọi so sánh diện tích dùng phép chiếu giữ đúng diện tích; Mercator làm nước gần cực phình to nên không dùng để so kích thước.
- **Logo, banner, watermark:** `branding/`, dựng lại bằng `tools/render_branding.py`.

Khối `style` cho mọi storyboard của kênh (đường dẫn font tính từ `videos/<slug>/`):

```json
{"bg": "#0b1020", "fg": "#f5f7fc", "muted": "#a0acc8", "accent": "#ffcd00",
 "font": "../../assets/fonts/BeVietnamPro-Medium.ttf",
 "font_bold": "../../assets/fonts/BeVietnamPro-ExtraBold.ttf"}
```

Video dài có ảnh nền thì thêm `"overlay": 0.6` để chữ đọc được.

## 6. Thư mục dự án và công cụ

Dự án của kênh nằm ở `~/Documents/projects/yt-faceless`. Nếu không thấy, tìm thư mục có cả `branding/` và `research/blueprint_shorts-ban-do.md`, hoặc hỏi người dùng.

```
yt-faceless/
├── .venv/        Python có edge_tts, pyproj, shapely. Chạy mọi script bằng .venv/bin/python
├── assets/fonts/ Be Vietnam Pro
├── branding/     logo, banner, watermark, mô tả và từ khoá kênh
├── data/naturalearth/ne_50m_admin_0_countries.geojson
├── research/     blueprint_*.md, channel_*.md, shortlist.md, log.md
├── tools/        công cụ dựng hình riêng của kênh
└── videos/<slug>/  script.md, sources.md, storyboard.json, assets/, build/
```

Công cụ dựng hình nằm trong `scripts/` của skill và dùng cho mọi video:

| Script của skill | Dùng cho |
|---|---|
| `map_short.py` | Short bản đồ từ khối `map` trong storyboard: lời đọc, thời lượng, clip động (`references/map-short.md`) |
| `chart_cards.py` | Thẻ biểu đồ và bản đồ định vị 1920×1080 cho video dài (`references/chart-cards.md`) |
| `gen_images.py` | Ảnh AI có nhãn "Ảnh minh hoạ AI" |
| `publish_check.py` | Ráp mô tả, kiểm tra thông tin đăng theo luật của kênh, chọn giờ đăng (`references/publish-rules.md`) |
| `dtg_common.py` | Màu, font, bản đồ giữ đúng diện tích; nhập vào khi phải viết hình riêng |

`tools/` của dự án giữ code riêng của từng video cũ (`render_russia_short.py`, `pack_vn_in_russia.py`, `render_toi_charts.py`, `geo.py`) và `render_branding.py` cho logo, banner. Đừng sửa các file đó: video cũ còn cần chúng để dựng lại. `tools/gen_images.py` là bản cũ phụ thuộc dự án m10-mixcover; dùng bản trong skill.

Chỉ viết code riêng trong `tools/` khi một cảnh cần kiểu hình mà hai script trên chưa có. Nếu kiểu đó dùng lại được cho video sau, thêm nó vào script của skill.

**Giờ đăng** (giờ Việt Nam): video dài 18:00, video dọc 19:00, Short 12:00. Căn cứ và cách đổi nằm ở mục 6 của `references/publish-rules.md`.

## 7. Cam kết với khán giả

Ba điều này ghi trong mô tả kênh, nên mọi video phải giữ:

1. Số liệu nào cũng có nguồn, ghi ở phần mô tả video.
2. Bản đồ và biểu đồ do kênh tự dựng.
3. Ảnh minh hoạ tạo bằng AI luôn có nhãn trên hình, và video có ảnh AI tả thực về địa điểm có thật thì khai báo nội dung tổng hợp khi đăng.
