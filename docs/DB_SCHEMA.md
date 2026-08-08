# Schema Database

> PostgreSQL - `db/models.py`
> Qdrant - vector embeddings 512-d đồng bộ từ bảng `face_vectors`
> Qdrant payload tối thiểu: `employee_id`, `face_vec_id`, `is_active`

## Bảng

### `cameras` - Camera
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `location` | Text | nullable |
| `is_active` | Boolean | default True |

### `employees` - Employee
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `full_name` | Text | |
| `employee_code` | String(50) unique | |
| `avatar_path` | Text | nullable, ảnh đại diện hiện tại |
| `status` | String(20) | default `active` |
| `metadata` | JSONB | default `{}` |
| `created_at` | DateTime | default now() |
| `created_by` | Integer FK | → `users.id`, nullable |

### `users` - User
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `username` | String(50) unique | định danh đăng nhập chính |
| `email` | Text unique | nullable, metadata tùy chọn |
| `password_hash` | Text | |
| `role` | String(20) | default `employee` |
| `is_active` | Boolean | default True |
| `employee_id` | Integer FK | → `employees.id`, nullable |
| `created_at` | DateTime | default now() |

### `face_vectors` - FaceVector
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `employee_id` | Integer FK | → `employees.id` |
| `qdrant_point_id` | Integer unique | id point trong Qdrant |
| `source` | String(20) | nullable |
| `source_image_path` | Text | ảnh nguồn đúng với vector |
| `quality_score` | Float | nullable |
| `score_at_create` | Float | nullable |
| `is_active` | Boolean | default True |
| `created_at` | DateTime | default now() |

Ghi chú đồng bộ Qdrant:
- Mỗi bản ghi active trong `face_vectors` cần có point tương ứng trong Qdrant.
- `qdrant_point_id` là id point trong Qdrant.
- Payload point dùng `face_vec_id` để trỏ ngược về `face_vectors.id`.
- Khi vector bị deactivate/delete, backend cập nhật hoặc xóa point tương ứng trong Qdrant.

### `recognition_logs` - RecognitionLog
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `camera_id` | Integer FK | → `cameras.id`, nullable |
| `captured_at` | DateTime | default now() |
| `face_image_path` | Text | nullable, ảnh log nhận diện giữ theo `image_retention_days` |
| `result_label` | String(10) | nullable: `sure`, `review`, `unknown` |
| `top_score` | Float | nullable |
| `employee_id` | Integer FK | → `employees.id`, nullable |
| `final_label` | String(20) | nullable |
| `resolved_at` | DateTime | nullable |
| `resolved_by` | Integer FK | → `users.id`, nullable |

### `attendance_records` - AttendanceRecord
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `employee_id` | Integer FK | → `employees.id` |
| `date` | Date | ngày điểm danh |
| `check_in_time` | DateTime | nullable |
| `check_out_time` | DateTime | nullable |
| `check_in_log_id` | Integer FK | → `recognition_logs.id`, nullable |
| `check_out_log_id` | Integer FK | → `recognition_logs.id`, nullable |
| `status` | String(20) | default `absent` |
| `work_hours` | Float | nullable |
| `note` | Text | nullable |
| `created_at` | DateTime | default now() |
| `updated_at` | DateTime | default now() |

Ràng buộc:
- UNIQUE(`employee_id`, `date`)
- INDEX(`date`)
- INDEX(`employee_id`, `date`)

### `work_schedules` - WorkSchedule
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `name` | String(100) | tên ca làm việc |
| `start_time` | Time | giờ bắt đầu |
| `end_time` | Time | giờ kết thúc |
| `late_threshold_minutes` | Integer | phút cho phép trễ |
| `is_default` | Boolean | default false |
| `created_at` | DateTime | default now() |

### `meetings` - Meeting
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `title` | Text | |
| `description` | Text | nullable |
| `scheduled_start` | DateTime | |
| `scheduled_end` | DateTime | nullable |
| `actual_start` | DateTime | nullable |
| `actual_end` | DateTime | nullable |
| `location` | Text | nullable |
| `camera_id` | Integer FK | → `cameras.id`, nullable |
| `status` | String(20) | default `scheduled` |
| `created_by` | Integer FK | → `users.id` |
| `created_at` | DateTime | default now() |
| `updated_at` | DateTime | default now() |

Ràng buộc:
- INDEX(`scheduled_start`)
- INDEX(`status`)

### `meeting_participants` - MeetingParticipant
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `meeting_id` | Integer FK | → `meetings.id` (on delete cascade) |
| `employee_id` | Integer FK | → `employees.id` |
| `status` | String(20) | default `invited` |
| `check_in_time` | DateTime | nullable |
| `check_in_log_id` | Integer FK | → `recognition_logs.id`, nullable |
| `note` | Text | nullable |

Ràng buộc:
- UNIQUE(`meeting_id`, `employee_id`)
- INDEX(`meeting_id`)
- INDEX(`employee_id`)

### `notifications` - Notification
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `user_id` | Integer FK | → `users.id` |
| `type` | String(30) | loại thông báo |
| `title` | Text | tiêu đề |
| `message` | Text | nullable |
| `is_read` | Boolean | default false |
| `data` | JSONB | nullable |
| `created_at` | DateTime | default now() |
| `read_at` | DateTime | nullable |

Ràng buộc:
- INDEX(`user_id`, `is_read`)
- INDEX(`user_id`, `created_at`)

### `unknown_queue` - UnknownQueue
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `image_path` | Text | ảnh đại diện hiện tại, luôn khớp với `vector` |
| `vector` | ARRAY(Float) | vector 512-d |
| `face_quality` | Float | nullable, điểm chất lượng ảnh mặt để chọn ảnh tốt hơn |
| `attempt_count` | Integer | default 1 |
| `first_seen_at` | DateTime | default now() |
| `last_seen_at` | DateTime | default now() |
| `resolved_at` | DateTime | nullable |
| `resolved_by` | Integer FK | → `users.id`, nullable |

### `admin_logs` - AdminLog
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `admin_id` | Integer FK | → `users.id` |
| `action` | String(30) | nullable |
| `target_type` | String(30) | nullable |
| `target_id` | Integer | |
| `note` | Text | nullable |
| `created_at` | DateTime | default now() |

### `system_settings` - SystemSetting
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | Integer PK | autoincrement |
| `key` | String(100) unique | tên setting runtime |
| `value` | Text | giá trị override lưu dạng string |
| `updated_at` | DateTime | default now() |
| `updated_by` | Integer FK | → `users.id`, nullable |

- Các key runtime hiện dùng:
  - `sure_threshold`
  - `review_low`
  - `gap_min`
  - `upsert_score_max`
  - `upsert_min_vecs`
  - `dedup_threshold`
  - `image_retention_days`

## Quan hệ

```text
users 1--1 employees
users 1--N employees (created_by)
cameras 1--N recognition_logs
cameras 1--N meetings
employees 1--N face_vectors
employees 1--N recognition_logs
employees 1--N meeting_participants
meetings 1--N meeting_participants
users 1--N unknown_queue (resolved_by)
users 1--N recognition_logs (resolved_by)
users 1--N admin_logs
users 1--N system_settings (updated_by)
users 1--N meetings (created_by)
recognition_logs 1--N meeting_participants (check_in_log_id)
users 1--N notifications
```
