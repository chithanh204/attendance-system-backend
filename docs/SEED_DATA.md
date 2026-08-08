# Seed dữ liệu test

Tài liệu này mô tả cách tạo dữ liệu mẫu cho môi trường local/dev.

## Khi nào cần chạy seed

Chạy seed sau khi backend, PostgreSQL và Qdrant đã khởi động bằng Docker Compose.

Seed không tự chạy cùng server để tránh tạo dữ liệu test ngoài ý muốn.

## Chạy seed bằng Docker

Từ thư mục root của project:

```powershell
docker compose --profile seed run --rm seed
```

Service `seed` dùng cùng image backend và đi qua `docker-entrypoint.sh`, nên migration sẽ được chạy trước rồi mới seed.

## Tài khoản sau khi seed

Admin:

```text
username: admin
password: admin123
```

Employee mẫu:

```text
username: an
username: binh
username: chau
password: employee123
```

## Dữ liệu được tạo

Script seed hiện tạo/cập nhật:
- user admin
- employee users
- employees mẫu
- camera mẫu
- recognition logs mẫu
- unknown queue mẫu
- runtime settings từ `.env`
- metadata vector trong PostgreSQL
- point vector 512-d trong Qdrant

## Tính idempotent

Seed có thể chạy nhiều lần. Script sẽ tìm dữ liệu theo key ổn định như username, employee code, camera location, image path hoặc qdrant point id rồi cập nhật thay vì tạo trùng.

## Cấu trúc code seed

Entrypoint:
- `scripts/seed_test_data.py`

Logic chính:
- `scripts/seed_data/constants.py`: dữ liệu mẫu và vector seed deterministic
- `scripts/seed_data/upserts.py`: helper upsert idempotent cho PostgreSQL/Qdrant
- `scripts/seed_data/runner.py`: thứ tự chạy seed

Docker Compose gọi entrypoint này:

```yaml
command: python scripts/seed_test_data.py
```

## Chạy seed không dùng Docker

Chỉ dùng khi đang debug backend trực tiếp trên máy host.

Điều kiện:
- đã cài dependencies trong `.venv`
- PostgreSQL và Qdrant đang chạy
- `.env` trỏ đúng `DATABASE_URL` và `QDRANT_URL`
- migration đã được chạy

Lệnh:

```powershell
.\.venv\Scripts\python.exe scripts\seed_test_data.py
```
