# Thông tin đăng: `publish.json` và các luật `publish_check.py` kiểm tra

Mục lục: 1. Chia việc · 2. `publish.json` · 3. Mô tả được ráp thế nào · 4. Luật cứng · 5. Cảnh báo · 6. Giờ đăng · 7. Viết cho tốt

## 1. Chia việc

Claude viết phần cần suy nghĩ vào `videos/<slug>/publish.json`. Script ráp phần còn lại và kiểm tra:

```bash
.venv/bin/python $SKILL/scripts/publish_check.py videos/<slug>
```

Kết quả nằm trong `build/`: `metadata.json`, `description.txt`, `pinned_comment.txt` (nếu có) và `publish_check.json`. `upload_youtube.py --from` chỉ đăng khi `publish_check.json` ghi là đạt và ba file `video.mp4`, `metadata.json`, `description.txt` không đổi sau lần kiểm tra. Vì vậy đừng sửa tay hai file trong `build/`: sửa `publish.json` rồi chạy lại.

Video cũ có `metadata.json` và `description.txt` viết tay thì chạy `publish_check.py videos/<slug> --check-only`: không ráp lại, chỉ kiểm tra.

## 2. `publish.json`

```json
{
 "format": "long",
 "title": "Tại Sao Tỏi Trung Quốc Rẻ Như Cho Mà Tỏi Lý Sơn Vẫn Đắt Gấp Đôi?",
 "intro": ["Tỏi nhập từ Trung Quốc bán ở chợ đầu mối khoảng 55–75 nghìn đồng/kg, tỏi Lý Sơn khoảng 110 nghìn. Vì sao?",
           "Video đi qua quy mô của \"thủ đô tỏi\" Kim Hương, kho lạnh, cách trồng tỏi trên cát và chuyện tỏi giả."],
 "sources": ["Giá tỏi chợ đầu mối 11/2025 (Báo X)", "Sản lượng tỏi Trung Quốc (FAOSTAT)"],
 "tags": ["tỏi lý sơn", "tỏi trung quốc", "giá tỏi", "nông sản việt nam", "giải thích kinh tế"],
 "hashtags": ["kinhte", "nongsan", "kienthuc"],
 "publish_at": "next",
 "synthetic_media": true,
 "synthetic_reason": "Ảnh AI tả thực về ruộng tỏi Lý Sơn và chợ đầu mối có thể bị nhầm là ảnh thật",
 "listen_closely": ["0:00 'năm mươi lăm đến bảy mươi lăm nghìn'", "s14 'Tài Tân'"],
 "pinned_comment": "Nhà bạn đang dùng tỏi nào, và giá bao nhiêu một ký?",
 "model_channel": "XB Giải Thích",
 "topic": "Vì sao tỏi Trung Quốc rẻ, tỏi Lý Sơn đắt"
}
```

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `format` | có | `short` (Short bản đồ), `vertical` (video dọc dài hơn), `long` (1920×1080) |
| `title` | có | Tối đa 100 ký tự. Short phải có `#shorts` |
| `intro` | có | Một hoặc hai câu: video trả lời câu hỏi gì, bằng con số nào. Không lặp lại tiêu đề |
| `sources` | có | Mỗi nguồn một dòng ngắn "dữ kiện (nơi công bố)", rút từ `sources.md`. Không dán URL dài; bản đầy đủ nằm trong `sources.md` |
| `tags` | có | 5 đến 12 cụm, tổng dưới 500 ký tự |
| `hashtags` | nên có | 2 đến 3, một từ liền không dấu cách, không cần gõ `#` |
| `publish_at` | có, trừ khi `publish` là `manual` | `"next"` để lấy khung giờ trống tiếp theo, hoặc giờ ISO có múi giờ |
| `publish` | | `"manual"` khi chủ kênh sẽ tự bấm công khai trong Studio |
| `privacy` | | Mặc định `private`. Có `publish_at` thì phải là `private` |
| `synthetic_media`, `synthetic_reason` | khi video có ảnh AI | Xem luật ảnh AI ở mục 4 |
| `listen_closely` | nên có | Các chỗ TTS dễ đọc sai, để người dùng nghe lại trước khi công khai |
| `pinned_comment` | | Câu hỏi cuối video. API không ghim được bình luận; script ghi ra file để người dùng dán và ghim trong Studio |
| `notes` | | Các dòng thêm vào cuối mô tả, ví dụ giải thích một con số do kênh tự tính |
| `maps` | | `true` nếu video dùng bản đồ của kênh mà storyboard không có khối `map` (bản đồ dựng bằng code riêng) |
| `model_channel`, `topic` | nên có | Đi vào `research/log.md` để lần sau không lặp chủ đề |

Script tự đặt `channel` là "Đo Thế Giới", `language` là `vi`, `made_for_kids` là `false`, `category` là 27. Đổi `category` bằng trường cùng tên nếu cần.

## 3. Mô tả được ráp thế nào

Theo thứ tự, mỗi khối cách nhau một dòng trống:

1. `intro`
2. `Chương:` và các mốc từ `build/chapters.txt` (chỉ video `long`)
3. `Nguồn số liệu:` và các dòng `sources`
4. Dòng ghi công: Natural Earth nếu video có bản đồ của kênh, câu về ảnh AI nếu storyboard dùng ảnh trong `assets/ai/`, rồi `notes`
5. Hashtag

Chương lấy từ trường `chapter` của các cảnh trong storyboard, nên muốn đổi tên chương thì sửa storyboard và dựng lại.

## 4. Luật cứng

Sai một điều là không đăng được.

| Nhóm | Luật |
|---|---|
| Kênh | `channel` là "Đo Thế Giới", `language` là `vi`, `made_for_kids` tắt |
| Độ mới | `video.mp4` phải mới hơn `storyboard.json` và `charts.json`; có `captions.srt` |
| Tiêu đề | 1 đến 100 ký tự, không có `<` `>`; Short có `#shorts`; không trùng tiêu đề nào trong `research/log.md` hay video khác của kênh |
| Mô tả | Tối đa 5.000 byte; mở đầu bằng câu tóm tắt chứ không phải hashtag hay tiêu đề; có mục "Nguồn" với ít nhất một dòng nguồn; ghi công Natural Earth khi có bản đồ; tối đa 15 hashtag, mỗi hashtag một từ liền |
| Tags | 5 đến 12, không trùng, tổng không quá 500 ký tự |
| Khung hình | `short` và `vertical` là 1080×1920, `long` là 1920×1080; Short không quá 3 phút |
| Video dài | Ít nhất 3 chương, chương đầu ở 00:00, mỗi chương từ 10 giây; có thumbnail 1280×720 dưới 2 MB |
| Ảnh AI | Storyboard dùng ảnh trong `assets/ai/` thì phải có `synthetic_media` (đúng hoặc sai) kèm `synthetic_reason`, và mô tả phải nói video có ảnh AI |
| Giờ đăng | Có `publish_at` hợp lệ ở tương lai, hoặc `publish` là `manual`, hoặc `privacy` là `public` |

**Ảnh AI và khai báo của YouTube.** Bật `synthetic_media` khi ảnh AI tả thực có thể bị nhầm là ảnh thật về một địa điểm, người hay sự kiện có thật (ruộng tỏi Lý Sơn, một khu chợ cụ thể). Ảnh minh hoạ một vật chung chung (một củ tỏi, một nắp cống) thì có thể để `false` và ghi lý do. Phân vân thì bật: theo YouTube, nhãn này không hạn chế phân phối hay kiếm tiền, còn bỏ sót nhiều lần thì có thể bị xử lý.

## 5. Cảnh báo

Script in ra nhưng vẫn cho đăng. Đọc từng cái rồi quyết định, và nhắc lại cho người dùng ở Dừng 2:

- Tiêu đề video dài trên 70 ký tự, không phải câu hỏi, viết hoa toàn bộ, hoặc có hashtag
- Dòng đầu mô tả dài trên 220 ký tự
- Không có hashtag, hoặc hơn 5
- Short dài hơn 61 giây; video dài ngắn hơn 4 phút
- Giờ hẹn lệch khung giờ của kênh, hoặc trùng giờ với video khác
- `privacy` là `public`: video lên sóng ngay khi tải xong, trước khi có ai nghe lại trên YouTube
- Thiếu `listen_closely`, `topic` hoặc `model_channel`

## 6. Giờ đăng

| Định dạng | Khung giờ (giờ Việt Nam) | Căn cứ, API ngày 2026-11-28 |
|---|---|---|
| `long` | 18:00 | XB Giải Thích đăng 27/30 video lúc 18 giờ; Kr Kiến Thức 27/30 video lúc 17 đến 18 giờ |
| `vertical` | 19:00 | Tọa Độ Xưa đăng 13/30 video lúc 19 giờ |
| `short` | 12:00 | Căn cứ yếu: các kênh Shorts mẫu đăng rải rác (T Connect 9, 12, 16 giờ; Geo Space 13, 18 giờ). Chọn giờ nghỉ trưa để không trùng khung của video dài |

`"publish_at": "next"` lấy khung giờ kế tiếp của định dạng đó, cách hiện tại ít nhất 3 tiếng và chưa có video nào của kênh giữ chỗ. Xem trước bằng `publish_check.py videos/<slug> --slot --format short`.

Đây là điểm xuất phát mượn từ kênh mẫu. Khi kênh có từ 10 video công khai, xem giờ khán giả của kênh hoạt động trong YouTube Studio và sửa `SLOT_HOUR` trong `scripts/publish_check.py` cùng bảng này.

## 7. Viết cho tốt

- **Tiêu đề** theo khuôn của blueprint định dạng. Lời hứa trong tiêu đề phải được video thực hiện; con số trong tiêu đề phải có trong `sources.md`.
- **Từ khoá**: chạy `yt_research.py suggest` với cụm chính của chủ đề và đưa cách người xem gõ tìm vào tiêu đề, câu mở mô tả và tags. Không nhồi: mỗi cụm xuất hiện một lần ở mỗi nơi.
- **Câu mở mô tả** là thứ hiện dưới video trong kết quả tìm kiếm. Đặt con số gây bất ngờ vào đó.
- **Tags** đi từ hẹp tới rộng: chủ thể của video, biến thể cách gõ, rồi trụ cột (`bản đồ`, `địa lý`, `giải thích kinh tế`), cuối cùng là `kiến thức thú vị`.
- **Hashtag** không dấu, viết liền (`#bando`, `#diali`, `#kinhte`). Ba cái đầu hiện phía trên tiêu đề.
