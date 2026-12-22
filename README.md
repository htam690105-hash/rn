# Trợ lý AI (Standalone)

Phiên bản độc lập bằng Python tái tạo lại luồng xử lý của bot **Tro ly AI** trên Coze (`AI` + `internet`), không còn phụ thuộc credit Coze và sẵn sàng đăng lên GitHub.

## Luồng hoạt động
1. Nhận câu hỏi người dùng (`USER_INPUT`).
2. Trích xuất từ khóa tìm kiếm ngắn gọn bằng LLM (`extract_search_query`).
3. Tìm kiếm web miễn phí bằng DuckDuckGo (`search_web`).
4. Tổng hợp dữ liệu và trả lời trực tiếp bằng tiếng Việt (`generate_answer`).

## Cấu trúc thư mục
```text
tro-ly-ai/
├── app.py              # Backend FastAPI + giao diện web
├── cli.py              # Chế độ chat trực tiếp trong Terminal
├── pipeline.py         # Luồng trích xuất từ khóa -> tìm web -> trả lời AI
├── static/index.html   # Giao diện chat tiếng Việt
├── requirements.txt    # Danh sách thư viện Python
├── .env.example        # Mẫu cấu hình API key
├── .gitignore
├── LICENSE
└── README.md
```

## Cài đặt & chạy thử

```bash
# 1. Tạo môi trường ảo và cài thư viện
python3 -m venv .venv
source .venv/bin/activate   # Trên Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Tạo file cấu hình môi trường
cp .env.example .env
# Mở file .env và điền GEMINI_API_KEY (hoặc OPENAI_API_KEY)

# 3. Chạy giao diện web
uvicorn app:app --reload
# Mở trình duyệt tại [http://127.0.0.1:8000](http://127.0.0.1:8000)

# Hoặc chạy chế độ Terminal
python3 cli.py
```

## Cách đăng lên GitHub

```bash
git init
git add .
git commit -m "Initial commit: Tro ly AI standalone"
git branch -M main
git remote add origin [https://github.com/](https://github.com/)<ten-cua-ban>/<ten-repo>.git
git push -u origin main
```

> Lưu ý: Không bao giờ commit file `.env` lên GitHub (file `.gitignore` đã chặn sẵn).
