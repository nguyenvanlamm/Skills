---
name: youtube-trend-studio
description: Làm video cho kênh YouTube "Đo Thế Giới" (tiếng Việt, hiểu thế giới qua bản đồ và con số), từ tìm chủ đề đang được khán giả thưởng ở các kênh mẫu, viết kịch bản có nguồn, dựng Short bản đồ hoặc video dài giải thích theo nhận diện của kênh, tới đăng lên kênh. Dùng skill này mỗi khi người dùng muốn làm video cho Đo Thế Giới, hỏi "hôm nay làm video gì", "tìm chủ đề mới", "làm short bản đồ", "làm video tại sao X rẻ", "làm video so sánh Việt Nam với nước X", dựng lại hoặc đăng một video của kênh, xem kênh mẫu đang thắng gì, hoặc thêm kênh mẫu mới, kể cả khi họ chỉ cần một phần quy trình. Không dùng cho kênh nước ngoài (youtube-global-studio) hay kênh khác của người dùng.
compatibility: Python 3.9+, ffmpeg, Pillow, edge-tts, pyproj và shapely cho bản đồ (có sẵn trong .venv của dự án). Tìm chủ đề và đăng video cần mạng tới googleapis.com, một YouTube Data API key và một OAuth client.
---

# YouTube Trend Studio: kênh Đo Thế Giới

Skill này chỉ phục vụ một kênh: **Đo Thế Giới**, kênh tiếng Việt giải thích thế giới qua bản đồ và con số. Đọc `references/channel.md` trước khi làm bất cứ việc gì: đó là hồ sơ kênh (trụ cột nội dung, ba định dạng, kênh mẫu, nhận diện, thư mục dự án, công cụ dựng bản đồ). Kênh, thị trường, ngôn ngữ, giọng đọc và màu sắc đã chốt ở đó, nên không hỏi lại người dùng.

Một video đi qua bốn giai đoạn:

1. **Tìm chủ đề** từ những gì khán giả đang thưởng ở các kênh mẫu và ở chính kênh mình
2. **Viết** kịch bản có nguồn và storyboard theo blueprint của định dạng
3. **Dựng** video, phụ đề, thumbnail theo nhận diện kênh
4. **Đăng** lên kênh Đo Thế Giới

Người dùng có thể bước vào ở bất kỳ giai đoạn nào. "Làm short so sánh Việt Nam với Canada" bắt đầu từ giai đoạn 2; "đăng video tỏi lên" chỉ là giai đoạn 4. Làm đúng phần được nhờ. Việc tìm kênh mẫu mới và viết blueprint cho định dạng mới nằm ở mục "Mở rộng kênh mẫu" cuối file, chỉ làm khi người dùng nhờ hoặc khi các kênh mẫu hiện tại hết ý.

## Ba nguyên tắc xuyên suốt

### 1. Học công thức, không sao chép nội dung

Kênh mẫu cho biết khán giả thưởng điều gì. Kịch bản, hình ảnh, giọng đọc, tiêu đề và thumbnail đều tự làm.

| Được mượn | Không mượn |
|---|---|
| Cấu trúc video, độ dài, nhịp chuyển cảnh | Câu chữ trong kịch bản, kể cả viết lại sát ý từng câu |
| Kiểu tiêu đề, kiểu hook, tần suất đăng | Footage, ảnh, nhạc, giọng đọc của kênh mẫu |
| Chủ đề và góc nhìn chung của ngách | Thumbnail, tên kênh, logo, nhận diện |

Lý do không chỉ là phép lịch sự. Nội dung chép lại dính Content ID và gậy bản quyền (ba gậy là mất kênh). YouTube cũng không bật kiếm tiền cho nội dung hàng loạt, lặp lại hoặc tái sử dụng. Và một bản sao luôn thua bản gốc vì đến sau với cùng một lời hứa. Vì vậy mỗi chủ đề phải khác video kênh mẫu đã làm: chủ đề họ chưa đụng tới, hoặc cùng chủ đề nhưng có Việt Nam làm thước đo và có bản đồ, biểu đồ tự dựng.

### 2. Số liệu thật, có nguồn

Kênh hứa với khán giả rằng số nào cũng có nguồn, nên đây là thứ giữ kênh sống. Số liệu về kênh mẫu (sub, view) lấy từ API và ghi ngày lấy. Số liệu trong video (diện tích, giá, sản lượng) phải tra được và ghi vào `sources.md` trước khi viết kịch bản. Thiếu công cụ để tra thì nói thẳng là thiếu và đánh dấu chỗ cần người dùng kiểm tra, không điền bằng trí nhớ.

### 3. Hai điểm dừng

- **Dừng 1**, sau danh sách chủ đề: người dùng chọn chủ đề và định dạng.
- **Dừng 2**, trước khi đăng: người dùng xem video và metadata.

Nếu người dùng nói trước "cứ chạy hết, không cần hỏi", tự chọn chủ đề điểm cao nhất ở Dừng 1 và nêu lý do. Dừng 2 vẫn giữ cho mọi video công khai: Claude không nghe được âm thanh nên không thể tự phát hiện TTS đọc sai, và video đã công khai thì khó rút lại. Chỉ đăng thẳng khi người dùng đã đồng ý trước, và khi đó đăng ở chế độ riêng tư.

## Chuẩn bị

Làm việc trong thư mục dự án của kênh (xem mục 6 của `references/channel.md`) và chạy script bằng Python của dự án. Trong các lệnh dưới đây, `$SKILL` là thư mục chứa file này.

```bash
cd ~/Documents/projects/yt-faceless
ffmpeg -version | head -1
.venv/bin/python -c "import PIL, pyproj, shapely, edge_tts; print('đủ thư viện')"
curl -sS -m 8 -o /dev/null -w "%{http_code}\n" https://www.googleapis.com/youtube/v3/videos   # có mạng thì ra 4xx
[ -n "$YOUTUBE_API_KEY" ] || [ -s ~/.config/youtube-trend-studio/youtube_api_key ] && echo "có API key" || echo "chưa có API key"
[ -s ~/.config/youtube-trend-studio/token.json ] && echo "đã đăng nhập kênh" || echo "chưa đăng nhập kênh"
```

`yt_research.py` tự đọc key trong `~/.config/youtube-trend-studio/youtube_api_key`, không cần export.

- **Không ra được googleapis.com**: giai đoạn 1 và 4 không chạy được. Nói rõ ngay, vẫn làm giai đoạn 2 và 3 với chủ đề người dùng đưa, rồi giao gói file để họ tự đăng.
- **Chưa có API key hoặc OAuth client**: hướng dẫn theo `references/setup.md`.
- **Chưa đăng nhập kênh**: việc đăng cần người dùng đăng nhập Google trong trình duyệt một lần. Nói sớm, đừng để tới lúc video đã xong. Lệnh ở giai đoạn 4.

Trước khi tìm chủ đề, đọc `research/log.md` (video đã đăng) và liệt kê `videos/` (video đã làm, kể cả chưa đăng) để không lặp.

## Giai đoạn 1: Tìm chủ đề

Chủ đề tốt cho kênh là giao của ba thứ: khán giả đang thưởng nó, nó thuộc một trong bốn trụ cột, và kênh chưa làm.

Có ba nguồn, mỗi nguồn trả lời một câu hỏi khác nhau. Dùng cả ba, vì chỉ dựa vào sáu kênh mẫu thì chỉ thấy được những gì sáu kênh đó nghĩ ra.

**Bước 1. Kênh mẫu đang thắng gì?** Một lệnh cho mọi kênh trong `assets/model_channels.txt`, tốn khoảng 3 đơn vị quota mỗi kênh:

```bash
.venv/bin/python $SKILL/scripts/yt_research.py watch --out research/
```

`research/outliers.md` liệt kê video 30 ngày qua đạt từ 2 lần median của kênh, và các video thua. Từ lần chạy thứ hai, video chưa từng xuất hiện được đánh dấu **NEW**: đó là tín hiệu mới, đọc trước. Khi kênh Đo Thế Giới đã có từ 5 video công khai, thêm `@dothegioi` vào lệnh: khán giả của mình thưởng gì thì nặng ký hơn khán giả của kênh mẫu. Cần đào sâu một kênh thì chạy `analyze` trên kênh đó.

**Bước 2. Ngoài kênh mẫu, video nào đang bứt phá?** Tìm theo từ khoá của từng trụ cột, mỗi từ khoá 100 đơn vị quota (hạn mức 10.000 mỗi ngày), nên chọn 3 đến 5 từ khoá:

```bash
.venv/bin/python $SKILL/scripts/yt_research.py videos -k "so sánh diện tích các nước" -k "tại sao rẻ như cho" \
  --region VN --lang vi --published-within 60 --name video_outliers_<trụ-cột> --out research/
```

Bảng xếp theo view chia sub: video đi xa hơn tệp đăng ký của kênh nó nhiều lần là video được thuật toán đẩy vì chủ đề, không phải vì kênh lớn. Kết quả tìm kiếm lẫn nhiều video lạc đề; chỉ lấy những video thuộc bốn trụ cột. Kênh nhỏ, mới, xuất hiện với video khớp trụ cột là ứng viên kênh mẫu mới (xem "Mở rộng kênh mẫu").

**Bước 3. Người Việt đang gõ tìm gì?** Gợi ý từ ô tìm kiếm của YouTube, không cần key, không tốn quota:

```bash
.venv/bin/python $SKILL/scripts/yt_research.py suggest "nước nào" "tại sao việt nam" "bao nhiêu" --out research/
```

Đây là tín hiệu về nhu cầu, không có số lượng tìm kiếm. Dùng nó để chọn cách đặt câu hỏi trong tiêu đề và để phát hiện câu hỏi chưa kênh nào trả lời bằng bản đồ hay con số.

**Bước 4. Rút mẫu thắng.** Với mỗi outlier ở bước 1 và 2, ghi lại *mẫu* đằng sau nó ("nhét nước này vào nước kia", "hàng ngoại rẻ như cho", "vật quen có chi tiết lạ"), không ghi chủ đề cụ thể, vì thứ đem về dùng là mẫu. Một mẫu thắng ở từ hai kênh trở lên, hoặc ở cả kênh mẫu lẫn kết quả tìm kiếm, đáng tin hơn một video đơn lẻ.

**Bước 5. Sinh ứng viên.** Áp từng mẫu thắng vào chỗ kênh mẫu chưa làm:

- Đổi đối tượng: mẫu "nhét vừa" với một cặp nước khác, mẫu "rẻ như cho" với một mặt hàng khác
- Đưa Việt Nam vào: mẫu thắng ở kênh tiếng Anh mà chưa kênh Việt nào làm
- Đổi chiều: kênh mẫu làm hàng nhập vào Việt Nam thì thử hàng Việt đi ra
- Trả lời một câu hỏi ở bước 3 bằng định dạng của kênh
- Lấy từ khoảng trống đã ghi ở mục 8 của các blueprint, và từ các đề xuất cuối blueprint chưa dùng tới

Với ứng viên là Short bản đồ, viết nháp khối `map` rồi chạy `map_short.py --facts` (xem giai đoạn 3) để biết con số thật trước khi đề xuất: so sánh có lệch đủ xa để gây bất ngờ hay không là thứ quyết định, và nó tính được trong vài giây.

**Bước 6. Lọc.** Loại ứng viên nếu:

- Không qua cột "Kiểm tra trước khi nhận chủ đề" của trụ cột tương ứng trong `references/channel.md`
- Đã có trong `research/log.md` hoặc `videos/`, hoặc kênh mẫu đã làm đúng chủ đề đó với cùng góc nhìn
- Con số then chốt không tra được nguồn. Tra nhanh con số gây bất ngờ ngay ở bước này: so sánh mà kết quả hoá ra không lệch xa thì bỏ, vì đó là kiểu video đã thua ở kênh mẫu
- Giống mẫu của các video kém

**Kết quả trình bày cho người dùng** là bảng 5 chủ đề, có cả Short lẫn video dài, với các cột: tiêu đề dự kiến, định dạng, trụ cột, khớp mẫu outlier nào (kênh, video, mấy lần median hoặc view/sub, ngày lấy số), khác video kênh mẫu ở đâu, con số then chốt kèm nguồn, công dựng (nhẹ, vừa, nặng). Kết bằng 1 chủ đề đề xuất và lý do. Sau đó **Dừng 1**.

Không có API key: bước 3 vẫn chạy được; bước 1 và 2 dùng các file `research/outliers.md`, `research/channel_*.md` sẵn có và nói rõ số liệu lấy ngày nào. Số cũ quá 2 tuần thì nói thẳng là danh sách có thể đã lỗi thời.

## Giai đoạn 2: Kịch bản và storyboard

Làm trong `videos/<slug>/`. Đọc blueprint của định dạng đã chọn trong `research/` (bảng ở mục 3 của `references/channel.md` cho biết file nào) để lấy cấu trúc, độ dài và kiểu hook.

**Kiểm chứng trước khi viết.** Video sai kiến thức sẽ bị bình luận vạch ra và làm hỏng kênh mới. Ghi nguồn cho mọi số liệu và sự kiện vào `sources.md`. Diện tích, tỉ lệ, khoảng cách và số hình xếp vừa thì lấy từ `map_short.py --facts` rồi đối chiếu với một nguồn công bố; hai số lệch nhau thì ghi cả hai và nói trong video là "khoảng". Không có công cụ tìm kiếm thì đánh dấu các chi tiết cần người dùng kiểm tra lại.

**Viết cho tai nghe**, lưu vào `script.md`:

- Mở đầu theo kiểu hook của blueprint: lời hứa và sự tò mò trong 5 đến 15 giây đầu, chưa chào hỏi
- Xưng "mình" và "bạn". Số viết bằng chữ đúng như cách đọc ("mười bảy triệu ki lô mét vuông"), vì TTS đọc chữ số và đơn vị viết tắt rất hay sai
- Câu ngắn, văn nói, số làm tròn, không ngoặc đơn, không viết tắt mà TTS sẽ đọc sai
- Mỗi 30 đến 60 giây có một điểm kéo lại (câu hỏi mở, chi tiết bất ngờ, lời hứa cho phần sau)
- Ước lượng độ dài: khoảng 15 ký tự mỗi giây, tức 900 ký tự cho một phút
- Từng câu là của mình. Thấy mình đang nhớ lại câu của kênh mẫu thì viết lại từ ý

**Chuyển thành storyboard.** Đọc `references/storyboard.md` để biết các trường và layout, rồi tạo `storyboard.json` (mẫu ở `assets/storyboard.example.json`). Dùng khối `style` và giọng đọc của kênh ở mục 5 của `references/channel.md`; khung hình 1080×1920 cho Short và video dọc, 1920×1080 cho video dài. Mỗi cảnh một ý, dài 5 đến 15 giây hoặc theo nhịp chuyển cảnh trong blueprint. Chữ trên màn hình là ý chính tối đa khoảng 8 từ, không phải bản chép lời đọc.

**Hình ảnh và clip nền.** Bản đồ và biểu đồ tự dựng là thứ làm kênh khác các kênh mẫu, nên ưu tiên theo thứ tự:

- **Short bản đồ**: mỗi cảnh mang một khối `map`, `scripts/map_short.py` dựng clip động khớp thời lượng lời đọc. Đọc `references/map-short.md` để biết chín kiểu cảnh và các trường. Short bản đồ dùng 100% loại hình này
- **Biểu đồ và bản đồ định vị cho video dài**: mô tả trong `charts.json`, `scripts/chart_cards.py` dựng thành ảnh. Đọc `references/chart-cards.md`
- **Ảnh AI tả thực** cho cảnh đời thường trong video dài: viết prompt tiếng Anh vào `image_prompts.json` rồi chạy `scripts/gen_images.py videos/<slug>/image_prompts.json videos/<slug>/assets/ai`. Script tự gắn nhãn "Ảnh minh hoạ AI". Cần thông tin đăng nhập Cloudflare (mục 7 của `references/setup.md`); chưa có thì nói với người dùng và dùng biểu đồ, bản đồ cho các cảnh đó
- File người dùng cung cấp, ảnh và clip public domain hoặc CC0 có ghi nguồn

So sánh kích thước luôn đi qua `map_short.py`, nơi mọi hình giữ đúng diện tích. Dữ liệu bản đồ không có Hoàng Sa và Trường Sa, nên khi khung nhìn bao cả Biển Đông thì thêm hai nhãn theo mục 5 của `references/map-short.md`.

Ghi nguồn và giấy phép của từng file vào `assets/CREDITS.md`. Ảnh tìm trên mạng không rõ giấy phép và khung hình cắt từ video người khác thì không dùng.

## Giai đoạn 3: Dựng video

Kiểm tra bố cục trước, vì bước này chỉ mất vài giây:

```bash
.venv/bin/python $SKILL/scripts/build_video.py videos/<slug>/storyboard.json --only-frames --out videos/<slug>/build
```

Mở vài file `build/work/scene_*.png` để xem chữ có tràn, có đè lên vùng quan trọng của ảnh, dấu tiếng Việt có hiển thị đúng không. Sửa storyboard rồi mới dựng thật:

```bash
.venv/bin/python $SKILL/scripts/build_video.py videos/<slug>/storyboard.json --out videos/<slug>/build \
  --music assets/nhac-nen.mp3 --music-volume 0.08
```

Kết quả gồm `video.mp4`, `captions.srt`, `chapters.txt`, `build_report.json`.

**Giọng đọc** (`--tts`):

- `edge` (mặc định): giọng neural miễn phí. Kênh dùng `vi-VN-NamMinhNeural`; giữ một giọng cho mọi video để khán giả nhận ra kênh. Đây là cổng không chính thức, nên với kênh định kiếm tiền hãy khuyên người dùng chuyển sang TTS có giấy phép thương mại hoặc tự thu âm.
- `cmd`: bất kỳ TTS nào người dùng có, qua `--tts-cmd "lệnh {text_file} {out}"`
- `files`: file thu âm sẵn trong `--audio-dir`
- `silent`: không tiếng, để thử nhịp

Lời đọc không đổi thì không bị tạo lại, nên sửa một cảnh rồi dựng lại rất nhanh.

**Nhạc nền** chỉ dùng file người dùng có quyền (YouTube Audio Library, nhạc đã mua giấy phép). Không có thì bỏ nhạc.

**Short bản đồ** đi theo thứ tự riêng, vì mỗi clip phải dài đúng bằng lời đọc của cảnh. `map_short.py` lo cả lời đọc lẫn clip:

```bash
.venv/bin/python $SKILL/scripts/map_short.py videos/<slug> --facts    # số tính từ bản đồ, để viết lời đọc
.venv/bin/python $SKILL/scripts/map_short.py videos/<slug> --still    # lời đọc + 2 khung hình mỗi cảnh để xem
.venv/bin/python $SKILL/scripts/map_short.py videos/<slug>            # clip, và điền trường "video" cho từng cảnh
.venv/bin/python $SKILL/scripts/build_video.py videos/<slug>/storyboard.json --out videos/<slug>/build \
  --tts files --audio-dir videos/<slug>/build/tts
```

Xem các ảnh `assets/clips/*_*.png` sau bước `--still`: chữ có đè lên hình không, nước được tô có nằm trong khung không, con số trên hình có khớp lời đọc không.

**Video dài**: chạy `chart_cards.py` và `gen_images.py` trước để có đủ ảnh, rồi dựng bằng `build_video.py` như hai lệnh ở đầu giai đoạn này.

**Thumbnail**: chỉ video dài cần; Short dùng khung hình đầu, nên khung đầu của Short phải có bản đồ đã tô màu và con số chính. Tạo bằng Pillow, 1280×720, dưới 2 MB, lưu `build/thumbnail.png`, dùng màu và font của kênh. Một điểm nhấn hình ảnh, tối đa 4 từ chữ lớn, tương phản mạnh. Thu nhỏ còn 320 px ngang rồi xem lại, vì đó là kích thước khán giả thấy. Theo quy ước chung của ngách thì được, dựng lại bố cục riêng của kênh mẫu thì không.

**Tự kiểm tra trước khi đưa cho người dùng:**

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 build/video.mp4
for t in 3 30 90 150; do ffmpeg -y -loglevel error -ss $t -i build/video.mp4 -frames:v 1 build/check_$t.png; done
```

So thời lượng với mục tiêu trong blueprint, xem các khung hình đã trích, đọc lướt `captions.srt`. Ghi lại những chỗ TTS dễ đọc sai (tên riêng, số, từ nước ngoài) để người dùng nghe kỹ các đoạn đó.

## Giai đoạn 4: Đăng lên YouTube

**Soạn thông tin đăng.** Đọc `references/publish-rules.md`, rồi viết `videos/<slug>/publish.json`: định dạng, tiêu đề, một hai câu mở mô tả, danh sách nguồn ngắn, tags, hashtag, giờ đăng, khai báo ảnh AI, các đoạn cần nghe kỹ, bình luận ghim. Trước khi đặt tiêu đề, chạy `yt_research.py suggest` với cụm chính của chủ đề để biết người xem gõ tìm thế nào. Sau đó để script ráp và kiểm tra:

```bash
.venv/bin/python $SKILL/scripts/publish_check.py videos/<slug>
```

Script ghi `build/metadata.json` và `build/description.txt` (câu mở, chương từ `chapters.txt`, nguồn, ghi công bản đồ và ảnh AI, hashtag), rồi kiểm tra theo luật của kênh: mô tả có nguồn, video dài đủ chương và thumbnail, Short có `#shorts`, ảnh AI được khai báo, tiêu đề chưa từng dùng, video mới hơn storyboard, có giờ đăng. Có lỗi thì sửa `publish.json` (hoặc dựng lại video nếu lỗi là video cũ) rồi chạy lại; đừng sửa tay hai file trong `build/`, vì script đăng từ chối build đã đổi sau lần kiểm tra. Cảnh báo thì đọc và tự quyết, rồi nhắc lại cho người dùng.

- **Giờ đăng**: `"publish_at": "next"` lấy khung giờ trống kế tiếp của kênh (video dài 18:00, video dọc 19:00, Short 12:00 giờ Việt Nam). Video hẹn giờ được tải lên ở chế độ riêng tư và YouTube tự công khai đúng giờ, nên người dùng vẫn kịp nghe lại trong Studio. Người dùng muốn tự bấm công khai thì ghi `"publish": "manual"`.
- **Nội dung tổng hợp**: storyboard có ảnh trong `assets/ai/` thì script đòi `synthetic_media` kèm lý do. Ảnh AI tả thực về địa điểm có thật (chợ, ruộng, cảng) thì bật. Short bản đồ dựng bằng code và giọng TTS thông thường không thuộc diện phải khai báo.
- **Bình luận ghim**: API không ghim được. Script ghi `build/pinned_comment.txt`; đưa nội dung đó cho người dùng để dán và ghim sau khi video lên.

**Dừng 2.** Đưa cho người dùng: file video, thumbnail, tiêu đề, mô tả, danh sách đoạn cần nghe kỹ, giờ đăng, và các cảnh báo `publish_check.py` in ra. Nhờ họ xem hết video. Chờ họ đồng ý.

**Đăng nhập kênh, một lần.** Trước lần đăng đầu tiên (và mỗi khi token hết hạn), chạy bước kiểm tra. Nó mở trình duyệt để người dùng đăng nhập, in ra kênh mà token thuộc về, và không đăng gì:

```bash
.venv/bin/python $SKILL/scripts/upload_youtube.py --auth-check --expect-channel "Đo Thế Giới"
```

Một tài khoản Google thường có nhiều kênh; nếu kết quả là kênh khác, xoá token theo hướng dẫn script in ra rồi chạy lại và chọn đúng kênh. Claude không tự đăng nhập thay người dùng được.

**Đăng.** Một lệnh đẩy cả thư mục build. Chạy khô trước để bắt lỗi, rồi bỏ `--dry-run` để đăng thật:

```bash
.venv/bin/python $SKILL/scripts/upload_youtube.py --from videos/<slug>/build --log research/log.md --dry-run
```

- Script chỉ đăng build đã qua `publish_check.py` và chưa đổi từ lúc đó. `--skip-check` bỏ qua điều này; chỉ dùng khi người dùng yêu cầu rõ.
- Script lấy `video.mp4`, `description.txt`, `captions.srt`, `thumbnail.jpg` hoặc `.png` trong thư mục, còn lại theo `metadata.json`. Tham số gõ trên dòng lệnh (`--privacy`, `--publish-at`, `--title`…) được ưu tiên hơn file. Khi cần chỉ định từng file, vẫn dùng được `--file`, `--title`, `--description-file`… như cũ.
- Không có `channel` trong metadata (hoặc `--expect-channel`) thì script không đăng. Một tài khoản Google thường sở hữu nhiều kênh, và ở bước cấp quyền rất dễ chọn nhầm. Nếu token thuộc kênh khác, script dừng lại trước khi gửi file.
- Đăng xong, script ghi `upload.json` vào thư mục build. Lần chạy sau trên cùng thư mục sẽ bị từ chối để không đăng trùng. Chỉ thêm `--again` khi người dùng thật sự muốn một bản thứ hai.
- Giờ hẹn lấy từ `publish_at` trong metadata; video lên ở chế độ riêng tư cho tới giờ đó.
- `--privacy public --confirm-public` chỉ dùng khi người dùng đã xem video và nói rõ là đăng công khai ngay.
- Lần đầu chạy sẽ mở trình duyệt để người dùng đăng nhập và cấp quyền. Token lưu ở `~/.config/youtube-trend-studio/`.

Sau khi đăng, báo lại link video, link Studio, trạng thái thực tế và các cảnh báo script in ra. Nếu YouTube tự đặt video về riêng tư dù đã yêu cầu khác, đó là giới hạn của project API chưa qua audit (xem `references/setup.md`). Khi đó người dùng tải file lên thủ công trong Studio, mọi thứ đã soạn sẵn.

Không đăng được từ môi trường hiện tại thì giao gói gồm `video.mp4`, thumbnail, `captions.srt`, `description.txt`, `pinned_comment.txt` kèm tiêu đề, tags và giờ đăng để người dùng tự tải lên.

**Ghi nhật ký.** `--log research/log.md` tự thêm một dòng sau mỗi lần đăng: ngày, kênh, kênh mẫu, chủ đề, tiêu đề, link, chế độ. Đăng tay trong Studio thì tự thêm dòng đó. Lần chạy sau đọc file này để không lặp chủ đề, và sau vài tuần người dùng có dữ liệu để so video nào hiệu quả.

## Làm nhiều video

Một video không nói lên điều gì; công thức chỉ lộ ra hiệu quả sau khoảng 5 đến 10 video. Khi người dùng muốn làm hàng loạt, giữ blueprint cố định và đổi chủ đề, xen kẽ Short bản đồ với video dài, nhưng mỗi video vẫn cần nghiên cứu và góc nhìn riêng. Sản xuất hàng loạt từ một khuôn với nội dung gần như giống nhau là đúng thứ chính sách kiếm tiền của YouTube loại ra. Sau mỗi 5 video, chạy `analyze` trên chính kênh Đo Thế Giới để xem khán giả của kênh thưởng cho điều gì, rồi cập nhật blueprint và `references/channel.md` theo dữ liệu đó thay vì tiếp tục bám theo kênh mẫu.

## Mở rộng kênh mẫu

Làm khi người dùng nhờ ("tìm thêm kênh mẫu", "có định dạng nào mới không"), khi bước 2 của giai đoạn 1 làm lộ ra một kênh nhỏ đang thắng đúng trụ cột của mình, hoặc khi giai đoạn 1 không còn ra được chủ đề đạt yêu cầu.

**Tìm.** Chọn từ khoá theo bốn trụ cột của kênh, viết theo cách khán giả gõ tìm. Mỗi từ khoá tốn 100 đơn vị quota trên hạn mức 10.000 mỗi ngày:

```bash
.venv/bin/python $SKILL/scripts/yt_research.py find \
  -k "so sánh diện tích" -k "bản đồ thế giới" -k "tại sao rẻ" \
  --region VN --lang vi --max-channel-age 180 --published-within 30 --out research/vn/
```

Script lấy các video nhiều view nhất trong 30 ngày cho từng từ khoá, giữ lại kênh mới tạo, rồi lấy mẫu video gần đây của từng kênh. Kênh tiếng Anh cũng đáng tìm (`--region US --lang en --out research/us/`): mẫu thắng ở đó mà chưa kênh Việt nào làm là nguồn chủ đề tốt, như trường hợp Geo Space. Cách đọc bảng kết quả:

- **Views/sub** (median view chia số sub) trên 1 nghĩa là video đi xa hơn tệp người đăng ký, tức thuật toán đang đẩy. Đây là tín hiệu đáng tin nhất.
- **Median views** thay cho trung bình, vì một video viral đơn lẻ làm trung bình ảo.
- **Score** chỉ để sắp xếp sơ bộ.

**Chấm.** Đọc `channels.json` và chấm từng ứng viên theo thang "Claude làm được không?" trong `references/blueprint.md`, thêm một câu hỏi: định dạng này có vào được một trong bốn trụ cột của kênh không. Loại kênh reup, compilation, kênh một video viral, kênh cần gương mặt hoặc footage tự quay, tin nóng, thiếu nhi. Ghi rõ nhận định nào dựa trên video đã xem, nhận định nào suy từ tiêu đề và thumbnail.

**Giải mã.** Với kênh người dùng chọn, chạy `analyze`, xem thumbnail, và nếu lấy được transcript của 1 đến 2 outlier thì phân tích hook, cách chia đoạn, tốc độ nói. Transcript chỉ dùng để hiểu cấu trúc. Viết blueprint theo mẫu trong `references/blueprint.md`, lưu `research/blueprint_<kênh>.md`.

**Ghi nhận.** Thêm handle vào `assets/model_channels.txt` (để `watch` theo dõi) và vào bảng ở mục 4 của `references/channel.md`, thêm định dạng vào mục 3 nếu là định dạng mới, và ghi lý do vào `research/shortlist.md`.
