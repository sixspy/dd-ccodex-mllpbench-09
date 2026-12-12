# MLLPBench 医院 HL7/MLLP 接口机母仓

**所属领域**：系统与存储 · 畸形字节流对抗编解码  
**场景**：住院系统集成 · HL7 v2 文本经 MLLP 帧界（`0x0B` … `0x1C 0x0D`）进出；消息**落地册**与**拒收廊**分轨。

与 `50-walseg`（WAL 页式段卷）、`pulsegrid` / `ribwave` / `drumcan` 线**架构正交**：本仓不使用 WAL 页或槽本，切口通过 **段型目录**（`seg_catalog/segments/<段型>/`）发现登记。

## 一键起栈

```bash
docker compose up -d --build
```

浏览器打开：`http://127.0.0.1:15434/`  
默认值班账号：`mllp01` / `mllp01`

## 本地开发（秒级 pytest）

```powershell
cd projects/51-mllpbench
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:PYTHONPATH="backend"
$env:MLLPBENCH_DB="data/mllpbench.sqlite"
$env:MLLPBENCH_FIXTURES="fixtures"
uvicorn mllpbench.app:app --host 127.0.0.1 --port 15426
```

另开终端：

```powershell
pytest -q
python scripts/count_loc.py
```

## 目录要点

| 路径 | 说明 |
| --- | --- |
| `backend/mllpbench/framing/` | MLLP 编解码与字节流扫描 |
| `backend/mllpbench/encoding/` | **帧级字符集守卫**（撕裂多字节判定） |
| `backend/mllpbench/hl7/` | 段扫描、转义、校验 |
| `backend/mllpbench/router/` | 院内路由档案与环检测 |
| `backend/mllpbench/ledger/` | 落地册 / 拒收廊 / 归档读 |
| `backend/mllpbench/seg_catalog/` | **段型目录**切口登记（切口 09 已接线） |
| `static/` | Vue3 控制台：入站大厅、落地册、拒收廊、段型目录 |
| `fixtures/` | 患者名册、归档 HL7 样本（含 `bytes/ml_utf_09.b64` 撕裂样本） |

## 环境变量

- `MLLPBENCH_DB`：SQLite 路径（默认 `data/mllpbench.sqlite`）
- `MLLPBENCH_FIXTURES`：种子目录（默认 `fixtures`）
- `MLLPBENCH_UTF8_POLICY`：劈成半截的 UTF-8 姓名口径，`reject`（默认，甲路径）或 `quarantine`（乙路径）
- `MLLPBENCH_REJECT_BUDGET_MS`：单次拒收延迟预算（默认 `60`）

## 切口 09 · 劈成半截的 UTF-8 姓名

患者中文姓名是 3 字节 UTF-8，跨 MLLP 分包边界时若从正中间被劈开，旧实现用
`errors="replace"` 悄悄把半截序列替换后照常落册。现改为：

1. **帧界无状态守卫**：在 `decode` 之前按原始字节判定；`utf8_mid_break`（前导字节
   存在但续字节不足整序列）与含替换符的载荷一律不得落册。
2. **整机唯一口径**，逐条消息单一结局，绝不并在两套结论：
   - 甲 `reject`：当场硬拒，正式落地册零增，拒收廊仅留元数据，须上游重发合规帧。
   - 乙 `quarantine`：原始撕裂帧按字节冻结到 `torn_quarantine` 独立版本区，正式落地零增；
     值班补正后重过字符集与段校验，全绿后以新版本落册，原乱码版本冻结。
3. **字符状态栏三档**：三面（编码校验面 / 消息落地册 / 字符状态栏）同时达标，
   且从未拦截过撕裂帧才亮「全绿」；拦截过则显「已拦截撕裂」；一旦撕裂混入落地册
   或乙路径存在未补正冻结悬案，立即转红并拒绝结单。

复现样本：`fixtures/bytes/ml_utf_09.b64`（控制号 `ML-UTF-09`，姓名字段末尾半截编码）。

## 切口空桩（段型目录）

共 15 个 slug，见 `ops/plans/50-52_系统存储_畸形字节流_三仓切口规划.md` 中 `51-mllpbench` 表。
切口 09 `utf8_mid_break` 已接线（`wired() == true`），其余仍为空桩，供后续功能题埋雷。