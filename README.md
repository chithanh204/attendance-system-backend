# Face Recognition Attendance System Backend

Backend cho hệ thống chấm công bằng nhận diện khuôn mặt.

Stack chính:
- FastAPI
- PostgreSQL
- Qdrant
- InsightFace `buffalo_l`
- SQLAlchemy + Alembic
- JWT auth

## Chạy nhanh bằng Docker

Sau khi clone project về, chỉ cần Docker/Docker Compose. Không cần cài Python, PostgreSQL hoặc Qdrant riêng trên máy host.

```powershell
git clone <repo-url>
cd attendance-system
Copy-Item .env.example .env
docker compose up -d --build
```

Docker Compose sẽ tự tạo và chạy:
- `api`: FastAPI backend ở `http://127.0.0.1:8000`
- `postgres`: PostgreSQL database `face_recognition`
- `qdrant`: vector database

Khi container `api` khởi động, `docker-entrypoint.sh` sẽ tự chạy migration:

```powershell
python -m alembic upgrade head
```

Vì vậy khi chạy bằng Docker, không cần tự tạo database, không cần tự chạy migration và không cần tự chạy Qdrant.

## Seed dữ liệu test

Seed không tự chạy cùng server để tránh bơm dữ liệu test ngoài ý muốn. Khi cần dữ liệu mẫu, chạy:

```powershell
docker compose --profile seed run --rm seed
```

Sau đó có thể đăng nhập bằng:

```text
username: admin
password: admin123
```

Seed hiện tạo/cập nhật:
- user admin: `admin` / `admin123`
- employee users: `an`, `binh`, `chau` với password `employee123`
- employees, camera, recognition logs mẫu
- `system_settings` theo giá trị `.env`
- `face_vectors` trong PostgreSQL và point 512-d tương ứng trong Qdrant

File `scripts/seed_test_data.py` chỉ là entrypoint ngắn. Logic seed được tách trong `scripts/seed_data/`:
- `constants.py`: dữ liệu mẫu và vector seed deterministic
- `upserts.py`: helper upsert idempotent cho PostgreSQL/Qdrant
- `runner.py`: thứ tự chạy seed

Xem hướng dẫn chi tiết tại [docs/SEED_DATA.md](docs/SEED_DATA.md).

## Kiểm tra server

Health check:

```text
http://127.0.0.1:8000/health
```

Kết quả mong đợi:

```json
{"status":"ok"}
```

Xem log backend:

```powershell
docker compose logs -f api
```

Dừng container:

```powershell
docker compose down
```

Build lại sau khi đổi code hoặc `.env`:

```powershell
docker compose up -d --build
```

## Cấu hình `.env`

Copy file mẫu trước khi chạy:

```powershell
Copy-Item .env.example .env
```

Trong Docker Compose, các biến quan trọng sẽ được override để container kết nối nội bộ đúng service:
- `DATABASE_URL=postgresql+asyncpg://postgres:1@postgres:5432/face_recognition`
- `QDRANT_URL=http://qdrant:6333`
- `IMAGE_STORAGE_PATH=/app/storage/images`

Các biến thường cần chỉnh trong `.env`:
- `SECRET_KEY`
- `BACKEND_CORS_ORIGINS`
- `BACKEND_CORS_ORIGIN_REGEX`
- các ngưỡng nhận diện như `SURE_THRESHOLD`, `REVIEW_LOW`, `GAP_MIN`

### CORS khi dùng ngrok

Mặc định Docker Compose cho phép các origin local và các origin ngrok khớp regex:

```env
BACKEND_CORS_ORIGIN_REGEX=https://.*\.ngrok-free\.app|https://.*\.ngrok\.app
```

Nếu muốn khóa theo URL ngrok cụ thể, sửa `.env`:

```env
BACKEND_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,https://your-subdomain.ngrok-free.app
BACKEND_CORS_ORIGIN_REGEX=
```

Sau khi đổi `.env`, chạy lại:

```powershell
docker compose up -d --build
```

## Lần chạy đầu tiên của model

InsightFace sẽ tải model `buffalo_l` ở lần chạy đầu tiên. Vì vậy:
- máy cần có internet
- startup đầu tiên có thể chậm hơn bình thường
- model được cache trong Docker volume `insightface_cache`, các lần sau sẽ nhanh hơn

## Storage runtime

Ảnh runtime được lưu trong Docker volume `app_images`, mount vào container tại:

```text
/app/storage/images
```

Các nhóm ảnh:
- `recognition_logs`
- `vector_sources`
- `unknown_queue`
- `avatars`

Thư mục ảnh runtime không được commit vào git.

## Các file quan trọng phải có trong git

Khi người khác pull repo về, các file sau phải có sẵn:
- `requirements.txt`
- `alembic.ini`
- `db/migrations/env.py`
- toàn bộ file trong `db/migrations/versions/`
- `main.py`
- `.env.example`
- `Dockerfile`
- `docker-compose.yml`
- `docker-entrypoint.sh`
- `scripts/bootstrap_admin.py`
- `scripts/seed_test_data.py`
- toàn bộ file trong `scripts/seed_data/`

Các thứ đang bị ignore là đúng chủ ý:
- `.env`
- `.venv/`
- `storage/images/`
- `__pycache__/`

## Chạy local không dùng Docker

Docker là cách khuyến nghị. Chỉ chạy local nếu cần debug trực tiếp Python trên máy host.

Khi chạy local, máy cần có:
- Python `3.11+`
- PostgreSQL đang chạy
- Qdrant đang chạy
- Internet ở lần chạy đầu tiên để InsightFace tải model `buffalo_l`

Các lệnh cơ bản:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts\bootstrap_admin.py --username admin --password admin123 --email admin@gmail.com
$env:PYTHONIOENCODING='utf-8'
uvicorn main:app --reload
```

Nếu muốn chạy Qdrant local bằng Docker:

```powershell
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

## Tài liệu trong repo

- [docs/STRUCTURE.md](docs/STRUCTURE.md): cấu trúc dự án
- [docs/SEED_DATA.md](docs/SEED_DATA.md): cách seed dữ liệu test
- [docs/DB_SCHEMA.md](docs/DB_SCHEMA.md): schema DB hiện tại
- [docs/API_DOC.md](docs/API_DOC.md): contract API cho FE
- [docs/FE_guide.md](docs/FE_guide.md): hướng FE tách recognition mode/dashboard
- [docs/server_current.md](docs/server_current.md): map nhanh giữa page FE và API hiện có

## Lưu ý khi push repo

Trước khi push để người khác pull:
- không commit `.env`
- không commit `.venv/`
- không commit `storage/images/`
- nhớ commit các file migration mới trong `db/migrations/versions/`
- nhớ commit Docker config nếu startup/seed thay đổi
