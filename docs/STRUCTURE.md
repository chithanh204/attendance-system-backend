# Cấu trúc dự án

Tài liệu này mô tả cấu trúc backend đang chạy thực tế ở thời điểm hiện tại. Mục tiêu là phản ánh đúng code `as-is`, không phải cấu trúc mục tiêu cuối cùng trong `docs/module_plan.md`.

## Tổng quan runtime

Luồng backend hiện tại:
- `main.py` khởi tạo FastAPI, mount static files, chạy startup checks và cleanup job định kỳ
- `api/router.py` include router trực tiếp từ `modules/*/routes.py`
- `modules/*` là route layer, service layer và phần lớn repository/query layer đang chạy thật
- `infrastructure/*` là nơi chứa implementation thật cho session, Qdrant, runtime settings, startup checks, cleanup, ORM models
- `ai_server/*` là AI/runtime layer thật cho detect face, embedding, quality scoring
- `db/*`, `api/*` là compatibility layer để rollback

## Sơ đồ thư mục đang chạy

```text
Attendance System/
├── main.py
├── api/
│   ├── router.py                    # Router tổng, include trực tiếp router theo module
│   ├── deps.py                      # Auth dependency và role guard
│   └── __init__.py
├── modules/
│   ├── admin/
│   │   └── schemas.py
│   ├── auth/
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── attendance/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── dashboard/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── export/
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── recognition/
│   │   ├── orchestrator.py          # Recognition runtime chính
│   │   ├── routes.py
│   │   ├── runtime_store.py         # Temp state trong RAM giữa recognize và confirm
│   │   ├── schemas.py
│   │   ├── scorer.py
│   │   ├── service.py
│   │   ├── sure_handler.py
│   │   ├── review_handler.py
│   │   └── unknown_handler.py
│   ├── me/
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── meetings/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── employees/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   ├── service.py
│   │   └── support.py
│   ├── users/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   └── service.py
│   ├── unknown_queue/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   └── service.py
│   ├── notifications/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── recognition_logs/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   └── service.py
│   ├── settings/
│   │   ├── repository.py
│   │   ├── routes.py
│   │   └── service.py
│   └── cleanup/
│       ├── routes.py
│       └── service.py
├── infrastructure/
│   ├── cleanup.py                   # Cleanup runtime chính
│   ├── startup_checks.py            # Startup checks runtime chính
│   ├── database/
│   │   ├── session.py               # Session/runtime DB chính
│   │   └── models/
│   │       ├── base.py
│   │       ├── camera.py
│   │       ├── attendance_record.py
│   │       ├── employee.py
│   │       ├── user.py
│   │       ├── face_vector.py
│   │       ├── recognition_log.py
│   │       ├── notification.py
│   │       ├── work_schedule.py
│   │       ├── meeting.py
│   │       ├── meeting_participant.py
│   │       ├── unknown_queue.py
│   │       ├── system_setting.py
│   │       ├── admin_log.py
│   │       └── __init__.py
│   ├── settings/
│   │   └── runtime_settings.py      # Runtime settings implementation thật
│   └── vector_db/
│       └── qdrant_client.py         # Qdrant client implementation thật
├── db/
│   ├── session.py                   # Compatibility layer -> infrastructure.database.session
│   ├── models.py                    # Compatibility layer re-export ORM models
│   ├── admin_repository.py          # Legacy query layer, không còn là data path chính
│   ├── qdrant_client.py             # Compatibility layer -> infrastructure.vector_db.qdrant_client
│   ├── __init__.py
│   └── migrations/
├── core/
│   ├── config.py
│   └── security.py
├── ai_server/
│   ├── __init__.py
│   ├── embedder.py                  # Detect face, embedding, face_quality (Buffalo_L model)
│   └── utils.py
├── storage/
│   ├── image_store.py               # File storage thật đang dùng
│   ├── cleanup.py                   # Compatibility layer -> infrastructure.cleanup
│   └── __init__.py
└── docs/
```

## Route layer đang hoạt động

- `main.py` include `api.router` tại prefix `/api`
- `api/router.py` hiện include trực tiếp:
  - `modules.auth.routes` tại `/api/auth/*`
  - `modules.attendance.routes` tại `/api/attendance/*` và `/api/me/attendance`
  - `modules.recognition.routes` tại `/api/recognition` và `/api/recognition/confirm`
  - `modules.me.routes` tại `/api/me/*`
  - `modules.notifications.routes` tại `/api/me/notifications/*`
  - `modules.meetings.routes` tại `/api/meetings/*`
  - `modules.unknown_queue.routes` tại `/api/unknown-queue/*`
  - `modules.employees.routes` tại `/api/employees/*`
  - `modules.users.routes` tại `/api/users/*` và `/api/employees/{emp_id}/account`
  - `modules.recognition_logs.routes` tại `/api/recognition-logs`
  - `modules.settings.routes` tại `/api/settings/*`
  - `modules.cleanup.routes` tại `/api/cleanup/run`
  - `modules.dashboard.routes` tại `/api/dashboard/*`
  - `modules.export.routes` tại `/api/export/*`

Các file `api/auth.py`, `api/me.py`, `api/recognize.py`, `api/confirm.py`, `api/admin.py` không còn nằm trong flow route chính.

## Service và repository đang hoạt động

Các route domain hiện gọi trực tiếp service domain:
- `modules.auth.routes` xử lý login
- `modules.attendance.routes` gọi `modules.attendance.service`
- `modules.recognition.routes` gọi `modules.recognition.service`
- `modules.me.routes` gọi `modules.me.service`
- `modules.notifications.routes` gọi `modules.notifications.service`
- `modules.meetings.routes` gọi `modules.meetings.service`
- `modules.employees.routes` gọi `modules.employees.service`
- `modules.users.routes` gọi `modules.users.service`
- `modules.unknown_queue.routes` gọi `modules.unknown_queue.service`
- `modules.settings.routes` gọi `modules.settings.service`
- `modules.cleanup.routes` gọi `modules.cleanup.service`
- `modules.recognition_logs.routes` gọi `modules.recognition_logs.service`
- `modules.dashboard.routes` gọi `modules.dashboard.service`
- `modules.export.routes` gọi `modules.export.service`

Repository/query layer đang chạy thật:
- `modules.employees.repository`
- `modules.users.repository`
- `modules.meetings.repository`
- `modules.unknown_queue.repository`
- `modules.recognition_logs.repository`
- `modules.settings.repository`
- `modules.attendance.repository`
- `modules.notifications.repository`
- `modules.dashboard.repository`

`db/admin_repository.py` hiện chỉ còn là legacy query layer để rollback, không còn là data path chính của service mới.

## Recognition flow hiện tại

Recognition flow thật hiện nay:
1. `modules.recognition.routes` → endpoint handler
2. `modules.recognition.service` → business logic
3. `modules.recognition.orchestrator` → orchestration
4. `ai_server.embedder` → detect face, extract embedding, compute quality
5. `modules.recognition.sure_handler` hoặc `modules.recognition.review_handler` hoặc `modules.recognition.unknown_handler` → handle result dựa trên confidence
6. `modules.recognition.runtime_store` → giữ `temp_vectors` trong RAM để nối luồng giữa `/api/recognition` và `/api/recognition/confirm`

## Infrastructure đang chạy thật

Các implementation hạ tầng hiện dùng thật:
- `infrastructure.database.session`
- `infrastructure.database.models`
- `infrastructure.vector_db.qdrant_client`
- `infrastructure.settings.runtime_settings`
- `infrastructure.startup_checks`
- `infrastructure.cleanup`
- `storage.image_store`
- `ai_server.embedder` → model Buffalo_L

`main.py` hiện import trực tiếp:
- `run_startup_checks` từ `infrastructure.startup_checks`
- `cleanup_old_images`, `run_periodic_cleanup` từ `infrastructure.cleanup`
- `ensure_storage_dirs` từ `storage.image_store`

## Compatibility layer và migration layer

Các file dưới đây tồn tại để hỗ trợ legacy import và alembic migration:
- `api/` → chứa `router.py` (entry point), `deps.py` (dependencies)
- `db/session.py`, `db/models.py`, `db/qdrant_client.py` → compatibility layer
- `storage/cleanup.py` → compatibility layer, dùng `infrastructure/cleanup.py`

**Quy tắc:** Nên thêm code mới vào `modules/*/`, `infrastructure/*/`, `ai_server/`, hoặc `storage/` chứ không vào compatibility layer.

## Nên thêm code mới vào đâu

- Route mới theo domain: `modules/<domain>/routes.py`
- Business logic mới theo domain: `modules/<domain>/service.py`
- Repository/query mới theo domain: `modules/<domain>/repository.py`
- Schema request/response: `modules/<domain>/schemas.py`
- Helper nội bộ theo domain: `modules/<domain>/support.py`
- Runtime recognition đặc thù: `modules/recognition/*`
- ORM model mới: `infrastructure/database/models/`
- Session, Qdrant, settings, startup/cleanup: `infrastructure/*`
- AI/ML embedder logic: `ai_server/embedder.py` hoặc `ai_server/utils.py`
- File storage: `storage/image_store.py`

## Tài liệu liên quan

- Cấu trúc mục tiêu cuối cùng: `docs/module_plan.md`
- Tiến độ refactor thực tế: `docs/PROGRESS.md`
