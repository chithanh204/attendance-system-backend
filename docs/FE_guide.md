# FE Guide

Tài liệu này tập trung vào tính năng và thứ tự build. Contract chi tiết xem tại [API_DOC.md](./API_DOC.md).

## 1. Tính năng chính

### Auth
- Login
- Lưu token
- Route guard theo role

### Recognition Mode
- Không cần login, có thể public để phục vụ tablet ở cổng
- Chụp hoặc upload ảnh
- Gọi `POST /api/recognition`
- Xử lý 4 trạng thái:
  - `sure`
  - `review`
  - `unknown`
  - `no_face`
- Gọi `POST /api/recognition/confirm` khi cần confirm

### Self-service
- Xem profile
- Sửa profile
- Đổi mật khẩu
- Xem recognition logs hôm nay

### Unknown Queue
- Xem danh sách
- Gán vào employee cũ
- Tạo employee mới từ queue
- Reject queue item

### Employees
- Danh sách nhân viên
- Tạo nhân viên
- Cập nhật avatar
- Quản lý vectors
- Deactivate / reactivate / permanent delete
- Xem recognition logs theo employee

### Users / Account
- Xem account theo employee
- Tạo account
- Reset password
- Khóa / mở account

### Recognition Logs
- Danh sách log tổng
- Filter theo ngày / camera / employee / label

### Settings
- Xem settings
- Sửa settings
- Reset settings

### Cleanup
- Chạy cleanup thủ công

## 2. Thứ tự build nên làm

1. Login + auth context + route guard
2. Recognition Mode
3. Unknown Queue
4. Recognition Logs
5. Employee List
6. Employee Detail: `Info`, `Vectors`, `History`
7. Account tab
8. Settings + Cleanup
9. Self-service

## 3. Đề xuất màn hình

### Recognition Mode
- Trang riêng, ít click
- Có camera preview
- Có loading state
- Có popup kết quả rõ ràng

### Unknown Queue
- Card list có ảnh lớn
- Action nhanh: `Gán`, `Tạo mới`, `Từ chối`
- Nên có modal chọn employee

### Employee List
- Table hoặc card list
- Nên có filter `status`
- Nên có search FE theo `full_name` / `employee_code`

### Employee Detail
- Tab:
  - `Info`
  - `Vectors`
  - `History`
  - `Account`

### Recognition Logs
- Filter bar ở trên
- Bảng có preview ảnh
- Click row xem chi tiết

### Settings
- Form số đơn giản
- `Reset default`
- Khu vực `Cleanup now` riêng

## 4. Brainstorm tính năng

Các hướng đáng cân nhắc:
- Recognition Mode:
  - auto-capture
  - cooldown sau mỗi lần nhận diện
  - full-screen mode cho tablet
- Unknown Queue:
  - batch review
  - sort theo `last_seen_at` hoặc `attempt_count`
  - badge chất lượng ảnh
- Employee:
  - badge `active/inactive`
  - cảnh báo employee chưa có đủ vectors
  - preview ảnh nguồn vector
- Recognition Logs:
  - preset filter `Hôm nay`, `7 ngày`, `Chưa confirm`
  - quick filter theo `result_label`
- Settings:
  - cảnh báo threshold nhập không hợp lý
  - confirm dialog cho reset / cleanup
- Self-service:
  - crop avatar trước upload
  - đổi mật khẩu có validate strength

## 5. Quyền hiển thị UI

- `admin`: tất cả màn hình
- `reviewer`: `unknown-queue`, `recognition-logs`, self-service
- `employee`: self-service

## 6. Ghi chú ngắn

- Dùng các field URL để render ảnh
- Recognition APIs đang public
- Self-service luôn đi qua `/api/me/*`
