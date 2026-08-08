# PROGRESS

## Đang làm / vừa xong
- Hoàn thành module Attendance (models, migration, repository/service/routes, export CSV).
- Cập nhật API docs và DB schema cho Attendance.
- Thêm module Notifications, Dashboard và Export (routes/service/schemas/repository).
- Bổ sung migration và ORM cho bảng notifications.

## Quyết định quan trọng
- Trạng thái điểm danh suy luận từ `recognition_logs.final_label = confirmed`.
- Nếu không có lịch làm việc mặc định thì trạng thái mặc định là `on_time` khi có check-in.

## Vấn đề tồn đọng
- Chưa có job nền tổng hợp điểm danh hằng ngày (cần scheduler riêng).
- Chưa có UI/seed dữ liệu cho `work_schedules` (cần tạo lịch mặc định để phân loại đi trễ/ra sớm chính xác).

## Bước tiếp theo
- Kết nối các sự kiện thực tế để tạo notifications (unknown face, đi trễ, meeting reminder).
- Hoàn thiện script test performance AI.
