# 工厂控制台性能账本

> **本文只负责**：单机工厂控制台（`backend/` + `frontend/`）卡顿条目的症状 / 落点 / 度量 / 勾销状态。  
> **不负责**：学生包性能、加机器当方案。  
> 交叉：[background-reconcile-cost.md](./background-reconcile-cost.md) · [preview-capacity-and-batch-ops.md](./preview-capacity-and-batch-ops.md)

---

## 定数

- 准：同机请求路径不重活叠轮询；度量可复跑。
- HANDOFF / parked 只指针，不另开平行性能台账。

---

## 账本（2026-11-27 本轮勾销）

| ID | 症状 | 落点 | 度量 | 状态 |
|----|------|------|------|------|
| P1 | 生成中 1.5s 轮询仍全量详情+扫盘 | `GET /api/projects/{id}/poll`；`api.getProjectPoll`；lite merge | poll 无 `spec`/`gates`/`checklist`/`delivery_review` 大载荷；不调 `build_review_payload` | **已修** |
| P2 | 启停冻住列表/轮询 | `runtime_action` → `asyncio.to_thread` | 源码无协程内裸 `time.sleep` / 裸 `rt.start_*` | **已修** |
| P3 | Jobs 3s 轮询 N+1 | `list_jobs` 一次 `Project.id/title` | 源码无逐条 `db.get(Project` | **已修** |
| P4 | 列表拖 `gates` 大 JSON | `list_projects` / `stats` `defer(Project.gates)`；未加载时信 `zip_ready` | 列表 options 含 `defer(Project.gates)` | **已修** |
| P5 | 终稿 overlaps 全表大列 | `find_overlaps` `load_only` + limit 200 | 不 hydrate `draft_schema_sql` | **已修** |
| P6 | 对账扫盘尖刺 | 默认间隔 8s、每轮扫描 1；未扫项目 zip_stale `compute=False` | `test_reconcile_scan_budget`；配置默认值 | **已修** |
| P7 | 图 viewer 无 debounce | `diagramFitDebounce.js` + 各 Viewer；`useDiagramFrameResize` RO debounce | Viewer 引用共享 util | **已修** |
| P8 | 一处连刷接口，其它页进不去（MySQL 池被钉） | SSE 短会话后流；`/runtime?probe=`；监视轮询 `probe=false`；lite `listJobsPoll(projectId)`；验圈 `verify_round` `to_thread` | SSE 源码无流期 `Depends(get_db)`；runtime 有 `probe`；FE watch 传 `probe: false`；`listJobsPoll` 带 `project_id` | **已修** |
| P9 | 生成中点进详情卡一会儿 | `_detail` 生成中 `verify_stale=False` + `build_review_payload(ws=None)`；`get_project` 跳过 runtime 探活；FE `reload` 先 `/poll` 出壳 | 契约 `test_p9_generating_detail_no_disk_walk`；进生成中项目首包应是 `/poll` | **已修** |
| P10 | 已生成/运行中开「论文材料」墙钟 ~20s+ | `get_project` `checklist=False` + 无端口不 `probe_http`；`_detail` `verify_stale=False` + `build_review_payload(..., live_hash=False)`；FE `Promise.all` 并行材料/PPT；PPT `loadDeck` 才拉 deck | 契约 `test_p10_detail_read_skips_gates_hash`；详情单请求应远低于门禁全量重算；论文材料 Network 无无谓 `defense-ppt/deck` 404 | **已修** |
| P11 | 一个耗时任务拖死整站（论文图 / 生成 / 抽取占事件循环和 GIL） | 重计算走 `cpu_offload.run_cpu`（子进程）；请求先 `release_read_transaction` | `test_cpu_offload`：图接口无裸 `pack_*`；生成步 `run_cpu(bake_project` | **已修** |

---

## 复测口令

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q tests\test_factory_perf_ledger.py tests\test_reconcile_scan_budget.py
```

日志：`timing route=projects … select_ms`；生成中 Network 应打 `/projects/{id}/poll` 而非全量详情。  
P8：监视中 `/runtime?probe=false`；运营台控制台不应再因 `/runtime` 连刷叠出成片 `slow_sql ~620ms`。  
P9：列表点进「生成中」项目，首包 `/poll` 后即见生成页；全量详情可后台补、不得扫 workspace hash。  
P10：已生成项目进论文材料，详情不应再触发整包 `evaluate_domain_gates`；schema/modules 可并行；无 PPT 面时不应预取 deck。
