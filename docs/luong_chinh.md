# Luồng chính — Generic AI Business Support Agent

Nguyên tắc: **code quyết định, LLM chỉ trích giá trị / phân loại / trả lời có trích dẫn / soạn nháp cấu hình**. Domain mới = config + dữ liệu. Hình dạng mới = plugin chung.

## 1. Tổng quan: dạy nghiệp vụ → chạy

```mermaid
flowchart LR
  subgraph AUTH["Dạy nghiệp vụ mới (admin)"]
    F["Tài liệu công ty<br/>Excel nhiều sheet, CSV, PDF, ảnh"] --> P["Parser tất định<br/>giữ sheet, ô, merge, công thức, ghi chú ※"]
    P --> IR["Dạng trung gian IR<br/>mỗi giá trị có nguồn file!sheet!ô / trang"]
    IR --> C{"Phân loại khối<br/>AI gợi ý, admin chọn"}
    C -->|"master, bảng giá"| T[("TableStore<br/>SQLite có version")]
    C -->|"quy định"| R["Nháp rule do LLM soạn<br/>code lint + diễn giải từ AST + test biên"]
    C -->|"tài liệu để đọc"| K[("Knowledge<br/>Milvus: bge-m3 + BM25 + RRF + rerank")]
    C -->|"mẫu hồ sơ"| FD["Nháp danh sách trường"]
    R --> SP["Process YAML"]
    FD --> SP
    SP --> RV["Admin duyệt cạnh bản gốc<br/>+ chat thử"]
    RV --> PUB["Publish<br/>version + hash"]
  end

  subgraph RUN["Chạy (người dùng nghiệp vụ)"]
    U["Người dùng chat<br/>hoặc dán email/file"] --> RT["Router chọn process"]
    RT --> EN["Engine.turn"]
    EN --> OUT["Hồ sơ JSON / Excel<br/>Draft hoặc Đã xác nhận"]
    OUT --> H["Chuyển người có thẩm quyền"]
  end

  PUB --> EN
  T --> EN
  K --> EN
  CN["Connector dữ liệu sống<br/>số dư phép, tồn kho, tổ chức"] --> EN
```

## 2. Một lượt chat (happy path chỉ gọi LLM 1 lần)

```mermaid
sequenceDiagram
  autonumber
  actor U as Người dùng
  participant UI as Chat UI + panel hồ sơ
  participant E as Engine (code)
  participant L as gpt-oss (mạng nội bộ)
  participant S as Stores (bảng, connector, knowledge, case)

  U->>UI: câu nói / sửa trực tiếp trên panel
  UI->>E: turn(case, msg)
  Note over E: Sửa trên panel thì bỏ qua bước LLM
  E->>E: dựng schema động: trường đang mở, enum id, intent
  E->>L: extract (json_schema, reasoning low, temperature 0)
  L-->>E: intent + items (value, quote)
  E->>E: chuẩn hóa (二台→2, NFKC), kiểm quote, parse kiểu
  Note over E: Không parse được → raw. Suy diễn (大阪も同じ) → candidate
  E->>S: query master / connector (khớp mờ, có as_of)
  S-->>E: giá trị tra được + nguồn
  E->>E: calc → rules → planner chọn việc tiếp
  Note over E: Thứ tự: block → confirm → hỏi trường thiếu (gộp theo chủ đề) → xin xác nhận
  opt intent = question
    E->>S: search() trên Milvus: dense bge-m3 + BM25 → RRF → rerank
    S-->>E: đoạn tài liệu kèm nguồn
    E->>L: answer, bắt trích dẫn [E1]
    L-->>E: câu trả lời
    E->>E: kiểm trích dẫn có thật
  end
  E->>S: lưu state + log
  E-->>UI: câu trả lời dựng từ template + panel cập nhật
  UI-->>U: hiển thị
```

## 3. Vòng đời hồ sơ (case)

```mermaid
stateDiagram-v2
  [*] --> collecting
  collecting --> answered: chỉ hỏi đáp, không cần hồ sơ
  collecting --> escalated: rule escalate (vd ハラスメント, PC紛失)
  collecting --> draft: đã có dữ liệu
  draft --> collecting: còn thiếu, hỏi tiếp
  draft --> handed_off: gửi kèm danh sách 要確認
  draft --> confirmed: đủ trường, 0 lỗi block, người dùng xác nhận (gắn hash)
  confirmed --> draft: sửa bất kỳ giá trị nào
  confirmed --> submitted
  submitted --> approved
  submitted --> returned
  returned --> draft
  submitted --> rejected
  approved --> closed
  collecting --> cancelled
  draft --> cancelled
  answered --> [*]
  escalated --> [*]
  handed_off --> [*]
  closed --> [*]
  rejected --> [*]
  cancelled --> [*]
```

Trong PoC: `submitted → approved/returned/rejected` chỉ hiển thị tuyến duyệt, chưa thực thi.

## 4. Lõi engine và plugin

```mermaid
flowchart TB
  subgraph CORE["LÕI (không đổi khi thêm domain)"]
    SL["SpecLoader + Lint<br/>báo 'chưa hỗ trợ' cho khái niệm chỉ khai báo"]
    EV["Evaluator<br/>Python con, ast whitelist, logic 3 trị"]
    CS["CaseStore<br/>state + log"]
    PL["Planner + Lifecycle"]
    CAP["7 capability<br/>extract · classify · query · evaluate · answer · render · act"]
  end
  subgraph PLUG["PLUGIN (cắm thêm, dùng chung mọi domain)"]
    CON["Connector<br/>sqlite_fake · csv · rest"]
    FN["Thư viện hàm<br/>calendar · tax · jp_text"]
    EX["Thư viện extract schema<br/>site_list · invoice_jp"]
    KA["Knowledge adapter<br/>Milvus riêng: dense + BM25 function, analyzer icu"]
    HC["Capability nặng (sau PoC)<br/>reconcile · review · allocate"]
  end
  subgraph CFG["CONFIG (mỗi domain)"]
    Y["Process YAML<br/>fields · groups · sources · query · calc · rules · outputs ..."]
    D["Dữ liệu<br/>master, knowledge, fake data"]
  end
  CFG --> CORE
  PLUG --> CORE
  LLM["gpt-oss trong mạng nội bộ<br/>OpenAI-compatible, json_schema"] --- CAP
  EMB["TEI tự host<br/>bge-m3 + bge-reranker-v2-m3"] --- KA
```

## 5. Hai track của PoC

```mermaid
flowchart LR
  subgraph A["Track A: Agent Engine"]
    A1["Schema v3 + lint"] --> A2["Evaluator, rules, calc, query"]
    A2 --> A3["Turn loop + planner + xuất JSON/xlsx"]
    A3 --> A4["顔認証 E2E"]
    A4 --> A5["顔認証 → PBX/Camera chỉ bằng data"]
    A4 --> A6["休暇申請 + Q&A 就業規則"]
    RG["RAG trên Milvus riêng<br/>bge-m3 + BM25 + RRF + rerank"] --> A6
  end
  subgraph B["Track B: Advanced Input Processing"]
    B0["Nối gpt-oss + benchmark độ trễ"] --> B1
    B1["Ma trận so sánh ≥3 giải pháp<br/>baseline: cách AI-Callnext"] --> B2["Parser Excel phức tạp → IR có nguồn"]
    B2 --> B3["Kết hợp nhiều file<br/>bảng giá + tài liệu cấu hình"]
    B3 --> B4["Thử PDF scan / ảnh"]
    B4 --> B5["Đánh giá theo mục 4 của đề"]
  end
  B2 -->|"master cho"| A4
  A5 --> T["Phong bì kín<br/>quy trình do người giao việc chọn"]
  A6 --> T
  B5 --> R["Báo cáo + demo ngày 5"]
  T --> R
```
