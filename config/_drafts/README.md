# Bản nháp, không phải config của domain

`one_company_fields.json` mô tả dữ liệu của **một công ty** cụ thể: bán thiết bị an ninh / tổng đài, chính là bộ holdout `sales`. Đây không phải đặc điểm chung của nghiệp vụ sale, nên file không nằm trong `config/sales/`. Không code nào đọc file này.

`config/<domain>/` chỉ giữ những gì đúng cho **mọi công ty** của domain, ví dụ nhãn dòng tổng mà báo giá tiếng Nhật nào cũng dùng. Những gì riêng của một công ty (mã, tên cột, cột nào là giá bán, quy tắc giá) phải đọc từ chính file của công ty đó.
