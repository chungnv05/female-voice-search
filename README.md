# Hệ CSDL lưu trữ và tìm kiếm giọng nói phụ nữ

Nhận một file âm thanh giọng nói phụ nữ và trả về 5 file có giọng nói giống nhất trong cơ sở dữ liệu, xếp theo độ tương đồng giảm dần. Người nói trong file truy vấn có thể đã có hoặc chưa có trong cơ sở dữ liệu.

Bài tập lớn học phần Hệ CSDL đa phương tiện, Học viện Công nghệ Bưu chính Viễn thông.

## Cài đặt

Yêu cầu Python 3.12. Các lệnh dưới đây dùng PowerShell trên Windows và chạy từ thư mục gốc của project.

```powershell
git clone https://github.com/chungnv05/female-voice-search
cd female-voice-search
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Giao diện dùng `tkinter`, có sẵn trong bộ cài Python cho Windows.

## Chuẩn bị dữ liệu

Bộ dữ liệu và cơ sở dữ liệu không nằm trong repo. Đặt các file âm thanh theo cấu trúc sau, trong đó tên thư mục là mã người nói:

```
dataset/female/
├── train/<speaker_id>/<file>.wav    # đưa vào CSDL
└── test/<speaker_id>/<file>.wav     # dùng làm truy vấn khi đánh giá
```

Tên file không được trùng nhau. Sau đó trích rút đặc trưng của tập train và lưu vào CSDL:

```powershell
python extract_feature/extract_all.py
```

Lệnh này tạo hai file trong thư mục `database/`:

- `voice_search.db`: CSDL SQLite chứa thông tin file và vector đặc trưng.
- `norm_params.npz`: mean và std của tập train, dùng để chuẩn hóa file truy vấn.

Ở lần tìm kiếm đầu tiên, hệ thống huấn luyện mô hình LDA và lưu vào `database/lda_model.npz`. Khi dữ liệu trong CSDL thay đổi, mô hình được huấn luyện lại tự động.

`extract_all.py` không in tiến độ, và mỗi lần chạy sẽ trích rút lại toàn bộ tập train. File không trích rút được đặc trưng (ví dụ không có giọng nói) sẽ bị bỏ qua. Cần chạy lại lệnh này mỗi khi cách tính đặc trưng trong `extract_feature/` thay đổi.

## Sử dụng

### Giao diện

```powershell
python interface/app.py
```

Bấm **Chọn file và tìm kiếm** để chọn file truy vấn. Để nghe một file kết quả, bấm **▶ Nghe** ở đầu dòng (hoặc bấm đúp vào dòng); bấm **■ Dừng** để dừng. File truy vấn cũng có nút nghe riêng để so sánh hai giọng.

### Dòng lệnh

```powershell
python search_system/search.py                            # mở hộp thoại chọn file
python search_system/search.py duong_dan/file.wav
python search_system/search.py file.wav --top-k 10
python search_system/search.py file.wav --include-self    # giữ lại chính file truy vấn
```

Nếu file truy vấn đã có trong CSDL, mặc định nó bị loại khỏi kết quả.

### Yêu cầu với file truy vấn

- Định dạng `.wav`, `.mp3`, `.flac` hoặc `.ogg`, tối đa 2 kênh.
- Tần số lấy mẫu từ 16 000 Hz, thời lượng từ 10 giây.

File có âm lượng nhỏ, nhiều khoảng lặng hoặc bị clipping vẫn được xử lý, kèm cảnh báo.

## Cách hoạt động

1. **Kiểm tra** file truy vấn và **tiền xử lý** về WAV, mono, 16 000 Hz, PCM 16-bit.
2. **Trích rút** 4 nhóm đặc trưng, tổng cộng 117 chiều, rồi chuẩn hóa Z-score theo tập train:

   | Nhóm đặc trưng | Số chiều |
   |---|---|
   | MFCC: 24 hệ số × (trung bình, độ lệch chuẩn, độ lệch chuẩn của delta và delta-delta) | 96 |
   | F0/Pitch | 7 |
   | Spectral Centroid | 7 |
   | Spectral Rolloff | 7 |

3. **Chiếu** vector sang không gian LDA, được học để phân biệt người nói.
4. **Tính khoảng cách** tới từng file `x` và tới tâm `c` của người nói sở hữu file đó, với β = 1:

   ```
   D(q, x) = (1 − cos(q, x)) + β · (1 − cos(q, c))
   Độ tương đồng = 1 / (1 + D)
   ```

5. **Xếp hạng** theo khoảng cách tăng dần và trả về 5 file đầu tiên.

## Cấu trúc project

| Thư mục | Chức năng |
|---|---|
| `database/` | Tạo và kết nối CSDL SQLite |
| `extract_feature/` | Trích rút 4 nhóm đặc trưng, nạp tập train vào CSDL |
| `query_receiver/` | Chọn và kiểm tra file truy vấn |
| `preprocessing/` | Tiền xử lý file truy vấn |
| `query_feature/` | Trích rút và chuẩn hóa đặc trưng của file truy vấn |
| `data_retrieval/` | Lấy vector và thông tin file từ CSDL |
| `similarity/` | Mô hình LDA và công thức tính độ tương đồng |
| `ranking/` | Xếp hạng, quản lý kho âm thanh và tạo kết quả trả về |
| `search_system/` | Ghép các module thành luồng tìm kiếm, chạy từ dòng lệnh |
| `evaluation/` | Đánh giá hệ thống trên tập test |
| `interface/` | Giao diện tkinter và phát âm thanh |

## Đánh giá

```powershell
python evaluation/evaluate.py
```

Mỗi file trong tập test là một truy vấn. Một kết quả là đúng khi thuộc cùng người nói với file truy vấn. Kết quả đo với 1835 file train và 460 file test của 460 người nói nữ, lấy từ VoxCeleb1:

| Chỉ số | Giá trị | Ý nghĩa |
|---|---|---|
| P@1 | 0,691 | Tỉ lệ truy vấn có kết quả đứng đầu là đúng |
| P@5 | 0,440 | Tỉ lệ file đúng trong 5 kết quả |
| R@5 | 0,552 | Tỉ lệ file đúng trong CSDL được tìm thấy |
| Hit@5 | 0,778 | Tỉ lệ truy vấn có ít nhất 1 kết quả đúng |
| mAP@5 | 0,523 | Độ chính xác trung bình theo thứ hạng |
| nDCG@5 | 0,582 | Mức độ gần với thứ tự lý tưởng |

Mỗi người nói chỉ có khoảng 4 file trong CSDL, nên P@5 tối đa là khoảng 0,8.
