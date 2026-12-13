# 工业设计投标尺寸约束答疑接口字段

`POST /login` 接收 role 和 password，取返回的 token 写入 `Authorization: Bearer <token>`。默认会话一小时。`GET /catalog` 列出请求字段。输入不接受多余字段。`list` 是非空字符串的数组，可为空数组。`dict` 是 JSON 对象。时间值由上游提供，示例按同一业务时间基准重放。

`POST /actions/<命令>` 支持可选的 `Idempotency-Key` 与十进制版本头 `If-Match`。同一角色的请求号不可更换内容，重试返回首次提交的回执。读取最新值请查 `GET /records/<表名>?id=<主键>`。省略 id 返回分页结果，支持 limit、after 偏移和 URL 编码的 where 等值过滤 JSON。`GET /history/<表名>?id=<主键>&after=0` 返回版本序列。`GET /changes?after=0` 返回字段差异，后续传入 cursor。原始记录、变更与历史限管理员访问。业务请求由受信操作员代办，禁止把内部账号或接口直接开放给外部申请人。

### 标段阅图范围

`POST /actions/invite`

请求字段为 invite_id (str)，bidder (str)，tender (str)，annexes (list)，enabled (bool)。首字段 `invite_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注原始字段。

常见拒绝代码包括 `bad_annex_set`、`invite_ownership`。

```json
{
  "invite_id": "G",
  "bidder": "青叶",
  "tender": "A",
  "annexes": [
    "技术书",
    "补图"
  ],
  "enabled": true
}
```

### 限值条款换版

`POST /actions/issue`

请求字段为 drawing (str)，tender (str)，annex (str)，dimension (str)，unit (str)，lower (int)，upper (int)，live (bool)。首字段 `drawing` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注low_mm、high_mm。

常见拒绝代码包括 `unknown_unit`、`limits_reversed`、`drawing_moved`。

```json
{
  "drawing": "D1",
  "tender": "A",
  "annex": "技术书",
  "dimension": "柜宽",
  "unit": "cm",
  "lower": 70,
  "upper": 90,
  "live": true
}
```

### 多轮尺寸意图

`POST /actions/ask`

请求字段为 question (str)，invite_id (str)，bidder (str)，prompt (str)，follow (str)。首字段 `question` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注dimension、permit_rev。

常见拒绝代码包括 `invitation_closed`、`duplicate_question`、`reserved_question`、`context_expired`、`clarify_dimension`。

```json
{
  "question": "Q",
  "invite_id": "G",
  "bidder": "青叶",
  "prompt": "柜宽限制是什么",
  "follow": "-"
}
```

### 可见证据区间

`POST /actions/intersect`

请求字段为 proof (str)，question (str)。首字段 `proof` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注minimum、maximum、sources、feasible。

常见拒绝代码包括 `proof_reassigned`、`question_missing`、`permission_changed`、`no_authorized_limits`。

```json
{
  "proof": "P",
  "question": "Q"
}
```

### 约束引证答复

`POST /actions/reply`

请求字段为 letter (str)，proof (str)，bidder (str)，proposed_mm (int)。首字段 `letter` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注statement、compliant、references。

常见拒绝代码包括 `reply_reassigned`、`contradictory_constraints`、`permission_changed`、`redraw_required`、`negative_dimension`。

```json
{
  "letter": "L",
  "proof": "P",
  "bidder": "青叶",
  "proposed_mm": 900
}
```
