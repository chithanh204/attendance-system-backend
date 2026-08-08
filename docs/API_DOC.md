# API cho Frontend
(Base URL có thể thay đổi tùy môi trường, ví dụ staging hoặc production)
- Base URL: `http://localhost:8000/api`
- Ảnh public: `http://localhost:8000/media/<path>`
- Auth: `Authorization: Bearer <token>` cho mọi route trừ `auth` và `recognition`

## Auth

### `POST /api/auth/login`
Body:
```json
{
  "username": "admin",
  "password": "admin123"
}
```

Response:
```json
{
  "access_token": "jwt_token",
  "token_type": "bearer"
}
```

## Recognition

### `POST /api/recognition`
- Public
- `multipart/form-data`
- Fields:
  - `image`: file bắt buộc
  - `camera_id`: optional

Response:
- `label = "sure"`: có `recognition_log_id`, `employee`, `score`
- `label = "review"`: có `recognition_log_id`, `employee`, `score`, `candidates`
- `label = "unknown"`: có `recognition_log_id`
- `label = "no_face"`

### `POST /api/recognition/confirm`
- Public

Body:
```json
{
  "recognition_log_id": 105,
  "action": "review_choose",
  "employee_id": 2
}
```

Actions:
- `sure_ok`
- `sure_wrong_choose`
- `sure_wrong_no_match`
- `review_correct`
- `review_choose`
- `review_no_match`

## Me

### `GET /api/me/profile`
### `PATCH /api/me/profile`
- `multipart/form-data`
- Fields optional: `full_name`, `email`, `avatar`

### `PATCH /api/me/password`
Body:
```json
{
  "current_password": "old_password",
  "new_password": "new_password"
}
```

### `GET /api/me/recognition-logs/today`
- Query: `limit`

## Attendance

### `GET /api/attendance`
- Query: `date_from`, `date_to`, `employee_id`, `status`
- Role: `admin`

### `GET /api/attendance/today`
- Role: `admin`

### `GET /api/attendance/report`
- Query: `date_from`, `date_to`, `employee_id`, `status`
- Role: `admin`

### `GET /api/me/attendance`
- Query: `date_from`, `date_to`, `status`

### `POST /api/attendance/export`
Body:
```json
{
  "date_from": "2026-05-01",
  "date_to": "2026-05-26",
  "employee_id": 1,
  "status": "on_time",
  "format": "csv"
}
```
- Role: `admin`
- Response: file CSV

## Notifications

### `GET /api/me/notifications`
- Query: `page`, `page_size`, `is_read`

### `PATCH /api/me/notifications/{id}/read`

### `POST /api/me/notifications/read-all`
Body:
```json
{
  "include_read": false
}
```

### `GET /api/me/notifications/unread-count`

## Dashboard

### `GET /api/dashboard/stats`
- Role: `admin`

### `GET /api/dashboard/attendance-trend`
- Query: `date_from`, `date_to`
- Role: `admin`

### `GET /api/dashboard/recognition-activity`
- Query: `date_from`, `date_to`
- Role: `admin`

### `GET /api/dashboard/late-arrivals`
- Query: `target_date` (optional)
- Role: `admin`

### `GET /api/dashboard/camera-status`
- Role: `admin`

## Export

### `POST /api/export/attendance`
Body:
```json
{
  "date_from": "2026-05-01",
  "date_to": "2026-05-26",
  "employee_id": 1,
  "status": "on_time",
  "format": "csv"
}
```
- Role: `admin`
- Response: file CSV

### `POST /api/export/recognition-logs`
Body:
```json
{
  "date_from": "2026-05-01",
  "date_to": "2026-05-26",
  "employee_id": 1,
  "camera_id": 2,
  "result_label": "sure",
  "final_label": "confirmed",
  "format": "csv"
}
```
- Role: `admin`
- Response: file CSV

### `POST /api/export/employees`
Body:
```json
{
  "status": "active",
  "format": "csv"
}
```
- Role: `admin`
- Response: file CSV

## Meetings

### `POST /api/meetings`
- Role: `admin`
Body:
```json
{
  "title": "Weekly sync",
  "description": "Weekly updates",
  "scheduled_start": "2026-05-26T09:00:00Z",
  "scheduled_end": "2026-05-26T10:00:00Z",
  "location": "Room A",
  "camera_id": 1
}
```

### `GET /api/meetings`
- Role: `admin`
- Query: `date_from`, `date_to`, `status`

### `GET /api/meetings/{meeting_id}`
- Role: `admin`

### `PATCH /api/meetings/{meeting_id}`
- Role: `admin`
Body: các field optional
```json
{
  "title": "Weekly sync",
  "description": "Weekly updates",
  "scheduled_start": "2026-05-26T09:00:00Z",
  "scheduled_end": "2026-05-26T10:00:00Z",
  "actual_start": "2026-05-26T09:05:00Z",
  "actual_end": "2026-05-26T10:02:00Z",
  "location": "Room A",
  "camera_id": 1,
  "status": "in_progress"
}
```

### `DELETE /api/meetings/{meeting_id}`
- Role: `admin`

### `POST /api/meetings/{meeting_id}/participants`
- Role: `admin`
Body:
```json
{
  "employee_ids": [1, 2, 3]
}
```

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`
- Role: `admin`

### `GET /api/meetings/{meeting_id}/attendance`
- Role: `admin`

## Unknown Queue

### `GET /api/unknown-queue`
- Roles: `admin`, `reviewer`

### `POST /api/unknown-queue/{queue_id}/assign`
Body:
```json
{
  "employee_id": 1
}
```

### `POST /api/unknown-queue/{queue_id}/create`
- `multipart/form-data`
- Fields:
  - `full_name`
  - `employee_code`
  - `avatar`: optional
  - `vector_images`: optional, nhiều file

### `POST /api/unknown-queue/{queue_id}/reject`

## Employees

### `GET /api/employees`
- Query: `status`
- Role: `admin`

### `POST /api/employees`
- `multipart/form-data`
- Fields:
  - `full_name`
  - `employee_code`
  - `avatar`
  - `vector_images`: optional

### `DELETE /api/employees/{emp_id}`
### `POST /api/employees/{emp_id}/reactivate`
### `DELETE /api/employees/{emp_id}/permanent`
### `PATCH /api/employees/{emp_id}/avatar`
- `multipart/form-data`
- Field: `avatar`

### `GET /api/employees/{emp_id}/vectors`
### `POST /api/employees/{emp_id}/vectors`
- `multipart/form-data`
- Field: `vector_images`

### `DELETE /api/employees/{emp_id}/vectors/{vec_id}`

### `GET /api/employees/{emp_id}/recognition-logs`
- Query: `date_from`, `date_to`, `limit`
- Roles: `admin`, `reviewer`

## Users

### `GET /api/employees/{emp_id}/account`
### `POST /api/employees/{emp_id}/account`

Body tạo account:
```json
{
  "username": "reviewer_01",
  "email": "reviewer@gmail.com",
  "password": "reviewer123",
  "role": "reviewer"
}
```

### `PATCH /api/users/{user_id}/password`
Body:
```json
{
  "password": "new_password"
}
```

### `PATCH /api/users/{user_id}/status`
Body:
```json
{
  "is_active": false
}
```

## Recognition Logs

### `GET /api/recognition-logs`
- Query: `date`, `camera_id`, `employee_id`, `result_label`, `final_label`, `limit`
- Roles: `admin`, `reviewer`

## Settings

### `GET /api/settings`
### `PATCH /api/settings`
### `POST /api/settings/reset`
- Role: `admin`

Fields hiện có:
- `sure_threshold`
- `review_low`
- `gap_min`
- `upsert_score_max`
- `upsert_min_vecs`
- `dedup_threshold`
- `image_retention_days`

## Cleanup

### `POST /api/cleanup/run`
- Role: `admin`

## Quyền

- `admin`: dùng toàn bộ APIs
- `reviewer`: `unknown-queue`, `recognition-logs`, `employees/{id}/recognition-logs`, self-service
- `employee`: self-service
