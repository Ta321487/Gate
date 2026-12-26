from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True, title="项目摘要")

    id: str = Field(description="项目 ID")
    title: str = Field(description="标题")
    status: str = Field(description="状态")
    archetype: str = Field(description="骨架")
    domain: str = Field(description="领域")
    persistence: str = Field(default="jdbc", description="持久层：jdbc | mybatis | jpa")
    spring_security: bool = Field(default=False, description="是否启用 Spring Security")
    ai_assistant: bool = Field(default=False, description="是否启用 AI 助手岛")
    backend_running: bool = Field(description="后端预览是否在跑")
    frontend_running: bool = Field(description="前端预览是否在跑")
    backend_port: int = Field(description="后端端口")
    frontend_port: int = Field(description="前端端口")
    zip_ready: bool = Field(
        description="库内机器质检标志；列表/详情展示与履约请优先看 download_blocked_reason"
    )
    download_blocked_reason: Optional[str] = Field(
        default=None,
        description="不可下载 ZIP 的原因；空/null=可下载（列表与详情同源）",
    )
    delivery_mark: str = Field(
        default="none",
        description="人工履约标记：none | ready（已审待发）| delivered（已发出）",
    )
    review_status: str = Field(
        default="idle",
        description="交付复审状态：idle | active | closed（列表履约细分）",
    )
    match_confirmed: bool = Field(
        default=False,
        description="匹配是否已确认（开工台/列表急办用）",
    )
    db_name: str = Field(default="", description="学生库名")
    updated_at: Optional[datetime] = Field(default=None, description="更新时间")
    created_at: Optional[datetime] = Field(default=None, description="创建时间")


class ProjectPollOut(BaseModel):
    """详情轮询轻量投影（P1）：只读库态，禁止扫盘哈希与大 JSON。"""

    model_config = ConfigDict(from_attributes=True, title="项目轮询")

    id: str = Field(description="项目 ID")
    title: str = Field(description="标题")
    status: str = Field(description="状态")
    backend_running: bool = Field(description="后端预览是否在跑")
    frontend_running: bool = Field(description="前端预览是否在跑")
    backend_port: int = Field(description="后端端口")
    frontend_port: int = Field(description="前端端口")
    zip_ready: bool = Field(description="库内机器质检标志")
    download_blocked_reason: Optional[str] = Field(
        default=None, description="不可下载原因；verify_stale=False 口径"
    )
    delivery_mark: str = Field(default="none", description="人工履约标记")
    match_confirmed: bool = Field(default=False, description="匹配是否已确认")
    match_locked: bool = Field(default=False, description="匹配是否锁定")
    workspace_path: Optional[str] = Field(default=None, description="工作区路径")
    updated_at: Optional[datetime] = Field(default=None, description="更新时间")


class ProjectDetail(ProjectSummary):
    model_config = ConfigDict(from_attributes=True, title="项目详情")

    source_filename: Optional[str] = Field(default=None, description="源材料文件名（多份用分号连接）")
    source_size: int = Field(default=0, description="开题文件大小（字节）")
    recommended_arch: str = Field(description="推荐骨架")
    recommended_domain: str = Field(description="推荐领域")
    recommended_persistence: str = Field(default="jdbc", description="推荐持久层")
    recommended_spring_security: bool = Field(
        default=False, description="推荐是否启用 Spring Security"
    )
    recommended_ai_assistant: bool = Field(
        default=False, description="推荐是否启用 AI 助手（DeepSeek + FAQ）"
    )
    confidence: float = Field(description="匹配置信度")
    theme: str = Field(description="主题")
    llm_enabled: bool = Field(description="是否启用 LLM")
    password_hash: str = Field(default="none", description="学生端密码哈希策略")
    match_locked: bool = Field(description="匹配是否锁定")
    match_mode: str = Field(description="匹配模式")
    spec: dict[str, Any] = Field(default_factory=dict, description="Spec 配置")
    gates: dict[str, Any] = Field(default_factory=dict, description="门禁结果")
    checklist: list[Any] = Field(default_factory=list, description="包后清单实装验收")
    workspace_path: Optional[str] = Field(default=None, description="工作区路径")
    zip_path: Optional[str] = Field(default=None, description="ZIP 路径")
    preview_blocked_reason: Optional[str] = Field(
        default=None, description="不可启动预览的原因；空=可启动"
    )
    delivery_review: dict[str, Any] = Field(
        default_factory=dict, description="交付复审状态（已通过/未通过清单与轮次）"
    )


class FixNoteCreate(BaseModel):
    model_config = ConfigDict(title="复审偏差登记")

    text: str = Field(min_length=2, max_length=500, description="待对齐开题或材料的偏差说明")


class FixNoteResolve(BaseModel):
    model_config = ConfigDict(title="复审偏差结案")

    done: bool = Field(default=True, description="是否标记为已处理")


class ProposalDiffOut(BaseModel):
    model_config = ConfigDict(title="开题措辞核对")

    proposal_lines: list[str] = Field(default_factory=list)
    checklist_names: list[str] = Field(default_factory=list)
    matched: list[str] = Field(default_factory=list)
    review_proposal: list[str] = Field(default_factory=list)
    unmatched_proposal: list[str] = Field(default_factory=list)
    match_links: list[Any] = Field(default_factory=list)
    extra_checklist: list[str] = Field(default_factory=list)
    ok: bool = Field(default=False)
    ready: bool = Field(default=False, description="运营可放心确认生成")
    needs_review: bool = Field(default=False)
    summary: str = Field(default="")
    coverage_label: str = Field(default="", description="如 8/8 已覆盖")
    operator_hint: str = Field(default="", description="对照说明，不进学生包")
    pre_generate_ack_at: Optional[str] = Field(default=None)


class DeliveryReviewPanelOut(BaseModel):
    model_config = ConfigDict(title="交付复审面板")

    review: dict[str, Any] = Field(default_factory=dict)
    zones: dict[str, Any] = Field(default_factory=dict)
    blocking_gates: list[dict[str, Any]] = Field(
        default_factory=list, description="未过门禁（未通过清单不含此项）"
    )
    workspace_hash: str = Field(default="")
    zip_stale: bool = Field(default=False)
    checklist: list[Any] = Field(default_factory=list)
    gates: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)


class DeliveryVerifyOut(BaseModel):
    model_config = ConfigDict(title="验收结果")

    round: dict[str, Any] = Field(default_factory=dict)
    gates: dict[str, Any] = Field(default_factory=dict)
    checklist: list[Any] = Field(default_factory=list)
    monotonic_ok: bool = Field(default=False)
    regressions: list[Any] = Field(default_factory=list)
    round_pass: bool = Field(default=False)
    open_notes_count: int = Field(default=0)
    zones: dict[str, Any] = Field(default_factory=dict)
    blocking_gates: list[dict[str, Any]] = Field(default_factory=list)
    fail_reasons: list[str] = Field(default_factory=list, description="验收未过原因")
    pending_names: list[str] = Field(default_factory=list, description="待收敛清单名")
    zip_stale: bool = Field(default=False)
    review: dict[str, Any] = Field(default_factory=dict)
    download_blocked_reason: Optional[str] = Field(default=None)
    zip_ready: bool = Field(default=False)


class DeliveryQaOut(BaseModel):
    model_config = ConfigDict(title="交付质量摘要")

    qa: dict[str, Any] = Field(default_factory=dict)
    gates: dict[str, Any] = Field(default_factory=dict)
    download_blocked_reason: Optional[str] = Field(default=None)


class DeliveryMarkUpdate(BaseModel):
    model_config = ConfigDict(title="人工交付标记")

    mark: str = Field(description="none | ready | delivered")


class ApiSmokeIn(BaseModel):
    """学生端 API 全量冒烟：可选覆盖门户登录凭据（验证码仍由工厂自动拉明文）。"""

    model_config = ConfigDict(title="API 冒烟凭据")

    username: Optional[str] = Field(default=None, description="门户用户名；空则用 demoAccounts/默认")
    password: Optional[str] = Field(default=None, description="门户密码；空则用 demoAccounts/默认")
    login_as: Optional[str] = Field(
        default=None, description="学生登录 loginAs（身份）；空则不传"
    )


class ErLabelsUpdate(BaseModel):
    """人工补 E-R / 产物页中文展示名与联系基数（不改 SQL 标识符）。"""

    model_config = ConfigDict(title="E-R 中文名补丁")

    tables: dict[str, str] = Field(default_factory=dict, description="表名 → 中文实体名")
    columns: dict[str, dict[str, str]] = Field(
        default_factory=dict, description="表名 → {列名 → 中文属性名}"
    )
    relations: dict[str, str] = Field(default_factory=dict, description="联系名 → 中文联系名")
    relation_cards: dict[str, dict[str, str]] = Field(
        default_factory=dict,
        description="联系名 → {card_left, card_right}；仅 1/n/m，手改覆盖推断推荐",
    )


class OverridesSaveIn(BaseModel):
    """出包微调保存（pack-overrides）；禁止键由服务端 sanitize 拒绝。"""

    model_config = ConfigDict(title="Overrides 保存")

    payload: dict[str, Any] = Field(default_factory=dict, description="overrides payload")
    version: Optional[int] = Field(
        default=None, description="乐观锁；省略则不检查；冲突 409"
    )
    apply: bool = Field(default=True, description="写盘并叠模块短签 / invalidate")


class OverridesOut(BaseModel):
    model_config = ConfigDict(title="Overrides 状态")

    project_id: str
    version: int
    payload: dict[str, Any] = Field(default_factory=dict)
    updated_at: Optional[datetime] = None
    module_nodes: list[dict[str, str]] = Field(
        default_factory=list,
        description="当前模块树 id/label/path，供微调表（可空）",
    )


class ErViewUpdate(BaseModel):
    """人工拖过的 E-R 图（islands/er_view）。reset 后恢复自动排版。"""

    model_config = ConfigDict(title="E-R 图人工视图")

    mode: str = Field(default="total", description="total | part")
    entity: Optional[str] = Field(default=None, description="分图实体表名")
    display: str = Field(
        default="sample",
        description="sample=论文概念精简 · full=全量（与 pack_er 一致）",
    )
    svg: str = Field(default="", description="当前图，不含网格")
    reset: bool = Field(default=False, description="丢掉这张人工图，恢复自动排版")
    reroute: bool = Field(
        default=False,
        description="整理连线：实体框不动，服务端只重选正交折线并落盘",
    )


class ClassLayoutUpdate(BaseModel):
    """人工拖拽类图框位置（islands/class_layout.json）。

    reset=true 清除并恢复自动排版。保存后客户端须重拉 classes 与 classes.svg，
    服务端按新坐标零交叉重选折线（不挪其它框）。
    """

    model_config = ConfigDict(title="类图布局补丁")

    layout: dict[str, dict[str, float]] = Field(
        default_factory=dict, description="类 id → {x,y[,w,h]}"
    )
    routes: Optional[list[dict]] = Field(
        default=None,
        description="手拖折线 from/to/points。有则钉住，不再零交叉重算",
    )
    reset: bool = Field(default=False, description="清除已存布局，恢复自动排版")
    display_mode: Optional[str] = Field(
        default=None, description="落盘时的显示规则 sample|full（切规则时才收紧间距）"
    )


class MatchUpdate(BaseModel):
    model_config = ConfigDict(title="匹配更新")

    archetype: Optional[str] = Field(default=None, description="骨架 ID")
    domain: Optional[str] = Field(default=None, description="领域 ID")
    persistence: Optional[str] = Field(default=None, description="持久层 jdbc | mybatis | jpa")
    spring_security: Optional[bool] = Field(
        default=None, description="是否启用 Spring Security 过滤器链"
    )
    ai_assistant: Optional[bool] = Field(
        default=None, description="是否启用 AI 助手岛（DeepSeek + 知识库 FAQ）"
    )
    scene: Optional[str] = Field(
        default=None, description="身份场景覆盖：campus|enterprise|community|…"
    )
    entry: Optional[str] = Field(
        default=None,
        description="主路径入口覆盖（随领域：如 self_report / post_bound / transfer）",
    )
    ack_main_path: Optional[bool] = Field(
        default=None,
        description="确认时勾选：主路径/入口已人工核对",
    )
    ack_domain_review: Optional[bool] = Field(
        default=None,
        description="确认时勾选：低置信或 DOM-GENERIC 已人工核域",
    )
    theme: Optional[str] = Field(default=None, description="主题 ID")
    chrome: Optional[str] = Field(default=None, description="界面质感 ID")
    layout: Optional[str] = Field(default=None, description="门户布局壳 ID")
    typeface: Optional[str] = Field(default=None, description="字体配对 ID")
    portal_home_style: Optional[str] = Field(
        default=None, description="门户首页构图 cards | editorial | mall"
    )
    content_surface_style: Optional[str] = Field(
        default=None,
        description="内容组页内构图 folio | coverwall | ledger | splitdesk",
    )
    trade_surface_style: Optional[str] = Field(
        default=None,
        description="交易组页内构图 shelfgrid | menuboard | showtime",
    )
    reserve_surface_style: Optional[str] = Field(
        default=None,
        description="预约组页内构图 slotstrip | roomstate | vehiclecard",
    )
    borrow_surface_style: Optional[str] = Field(
        default=None,
        description="借用组页内构图 bookshelf | stockrow | bedblocks | parcelshelf",
    )
    apply_surface_style: Optional[str] = Field(
        default=None,
        description="报名组页内构图 eventposter | coursetable | noticeboard | tourcard",
    )
    interact_surface_style: Optional[str] = Field(
        default=None,
        description="互动组页内构图 profilegrid | mutualpick | triprow",
    )
    follow_surface_style: Optional[str] = Field(
        default=None,
        description="跟进组页内构图 pipeline | dossier | listing",
    )
    repair_surface_style: Optional[str] = Field(
        default=None,
        description="报修组页内构图 ticketfeed | faultboard",
    )
    approve_surface_style: Optional[str] = Field(
        default=None,
        description="审批组页内构图 typelist | inboxsteps",
    )
    shell_brand_swatch: Optional[str] = Field(
        default=None,
        description="壳主色色点池 id；空串清除，跟行业配色；不传则保留",
    )
    shell_accent_swatch: Optional[str] = Field(
        default=None,
        description="壳点缀色色点池 id；空串清除；不传则保留",
    )
    llm_enabled: Optional[bool] = Field(default=None, description="启用 LLM")
    password_hash: Optional[str] = Field(default=None, description="密码哈希策略")
    unlock: Optional[bool] = Field(default=None, description="解锁匹配")
    reset: Optional[bool] = Field(default=None, description="重置为推荐")
    confirm: Optional[bool] = Field(default=None, description="确认匹配")
    ack: Optional[bool] = Field(default=None, description="确认知晓")


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, title="任务")

    id: int = Field(description="任务 ID")
    project_id: str = Field(description="项目 ID")
    kind: str = Field(default="bake", description="bake | defense_ppt")
    status: str = Field(description="状态")
    step: str = Field(description="当前步骤")
    progress: int = Field(description="进度 0–100")
    steps: list[Any] = Field(default_factory=list, description="步骤明细")
    units: list[Any] = Field(default_factory=list, description="页级 Unit（PPT）")
    error: Optional[str] = Field(default=None, description="错误信息")
    error_code: Optional[str] = Field(default=None, description="bake 失败稳定码")
    has_gate_report: bool = Field(
        default=False,
        description="本任务是否已落门禁快照（列表用；全文走 /jobs/{id}/gate-report）",
    )
    gate_report: Optional[dict[str, Any]] = Field(
        default=None,
        description="本任务门禁快照（rows/checklist/gates）；仅详情接口带全文",
    )
    started_at: Optional[datetime] = Field(default=None, description="开始时间")
    finished_at: Optional[datetime] = Field(default=None, description="结束时间")
    created_at: Optional[datetime] = Field(default=None, description="创建时间")
    project_title: Optional[str] = Field(default=None, description="项目标题")


class FailAnalysisClassifyIn(BaseModel):
    model_config = ConfigDict(title="失败分析·助归入参")

    error: str = Field(description="失败原文")
    step: Optional[str] = Field(default=None, description="失败步骤 key")


class FailAnalysisFixDraftIn(BaseModel):
    model_config = ConfigDict(title="失败分析·修法建议入参")

    error: str = Field(description="失败原文")
    code: Optional[str] = Field(default=None, description="已归码；空则现场分类")
    job_id: Optional[int] = Field(default=None, description="可选·缓存草稿用")
    force: bool = Field(default=False, description="true 时忽略缓存、重新生成")


class ProjectTokenUsage(BaseModel):
    model_config = ConfigDict(title="项目 Token 用量")

    project_id: str = Field(description="项目 ID")
    tokens: int = Field(default=0, description="Token 数")
    calls: int = Field(default=0, description="调用次数")
    last_at: Optional[datetime] = Field(default=None, description="最近调用时间")
    deleted: bool = Field(default=False, description="项目是否已删除")


class DeepSeekSettings(BaseModel):
    model_config = ConfigDict(title="DeepSeek 配置")

    base_url: str = Field(description="API 基址")
    model: str = Field(description="模型名")
    thinking: bool = Field(default=True, description="思考模式")
    key_configured: bool = Field(description="是否已配置 Key")
    key_masked: str = Field(description="Key 掩码")
    parse_spec: bool = Field(default=True, description="解析 Spec")
    match_recommend: bool = Field(default=True, description="匹配推荐 Agent")
    island_fill: bool = Field(default=True, description="业务岛填充")
    defense_ppt: bool = Field(default=True, description="答辩 PPT 填页")
    er_labels: bool = Field(default=True, description="E-R 中文补全 Agent")
    module_labels: bool = Field(default=True, description="功能模块图命名 Agent")
    testcase_labels: bool = Field(default=True, description="测试用例文案 Agent")
    auto_fix: bool = Field(default=True, description="自动修复")
    qa_report: bool = Field(default=False, description="质量报告")
    thesis_absorb_drafts: bool = Field(default=True, description="终稿吸收三栏/覆盖预选")
    project_token_budget: int = Field(default=100_000, description="单项目 Token 预算")
    monthly_token_budget: int = Field(default=1_000_000, description="月度 Token 预算")
    fix_rounds_max: int = Field(default=5, description="最大修复轮数")
    fill_unit_concurrency: int = Field(default=3, ge=1, le=8, description="填岛拆解并发 Unit 数")
    monthly_tokens_used: int = Field(default=0, description="本月已用 Token（合计）")
    monthly_tokens_pipeline: int = Field(default=0, description="本月项目流水线 Token")
    monthly_tokens_support: int = Field(default=0, description="本月系统支持 Token")
    project_usages: list[ProjectTokenUsage] = Field(default_factory=list, description="分项目用量")
    deepseek_enabled: bool = Field(default=True, description="是否启用 DeepSeek")
    gemini_enabled: bool = Field(default=False, description="是否启用 Gemini")
    preferred: str = Field(default="deepseek", description="双开时优先厂商")
    model_options: list[dict[str, str]] = Field(
        default_factory=list,
        description="设置页可选模型（id/label）；换官方名时以后端目录为准",
    )


class DeepSeekUpdate(BaseModel):
    model_config = ConfigDict(title="DeepSeek 配置更新")

    base_url: Optional[str] = Field(default=None, description="API 基址")
    model: Optional[str] = Field(default=None, description="模型名")
    thinking: Optional[bool] = Field(default=None, description="思考模式")
    match_recommend: Optional[bool] = Field(default=None, description="匹配推荐 Agent")
    parse_spec: Optional[bool] = Field(default=None, description="解析 Spec")
    island_fill: Optional[bool] = Field(default=None, description="业务岛填充")
    defense_ppt: Optional[bool] = Field(default=None, description="答辩 PPT 填页")
    er_labels: Optional[bool] = Field(default=None, description="E-R 中文补全 Agent")
    module_labels: Optional[bool] = Field(default=None, description="功能模块图命名 Agent")
    testcase_labels: Optional[bool] = Field(default=None, description="测试用例文案 Agent")
    auto_fix: Optional[bool] = Field(default=None, description="自动修复")
    qa_report: Optional[bool] = Field(default=None, description="质量报告")
    thesis_absorb_drafts: Optional[bool] = Field(default=None, description="终稿吸收三栏/覆盖预选")
    project_token_budget: Optional[int] = Field(default=None, description="单项目 Token 预算")
    monthly_token_budget: Optional[int] = Field(default=None, description="月度 Token 预算")
    fix_rounds_max: Optional[int] = Field(default=None, description="最大修复轮数")
    fill_unit_concurrency: Optional[int] = Field(default=None, ge=1, le=8, description="填岛拆解并发 Unit 数")
    deepseek_enabled: Optional[bool] = Field(default=None, description="启用 DeepSeek")
    gemini_enabled: Optional[bool] = Field(default=None, description="启用 Gemini")
    preferred: Optional[str] = Field(default=None, description="双开时优先厂商")


class GeminiSettings(BaseModel):
    model_config = ConfigDict(title="Gemini 配置")

    base_url: str = Field(description="API 基址（OpenAI 兼容）")
    model: str = Field(description="模型名")
    key_configured: bool = Field(description="是否已配置 Key")
    key_masked: str = Field(description="Key 掩码")
    match_recommend: bool = Field(default=True, description="匹配推荐 Agent")
    parse_spec: bool = Field(default=True, description="解析 Spec")
    island_fill: bool = Field(default=True, description="业务岛填充")
    defense_ppt: bool = Field(default=True, description="答辩 PPT 填页")
    er_labels: bool = Field(default=True, description="E-R 中文补全 Agent")
    module_labels: bool = Field(default=True, description="功能模块图命名 Agent")
    testcase_labels: bool = Field(default=True, description="测试用例文案 Agent")
    auto_fix: bool = Field(default=True, description="自动修复")
    qa_report: bool = Field(default=False, description="质量报告")
    thesis_absorb_drafts: bool = Field(default=True, description="终稿吸收三栏/覆盖预选")
    project_token_budget: int = Field(default=100_000, description="单项目 Token 预算")
    monthly_token_budget: int = Field(default=1_000_000, description="月度 Token 预算")
    fix_rounds_max: int = Field(default=5, description="最大修复轮数")
    fill_unit_concurrency: int = Field(default=3, ge=1, le=8, description="填岛拆解并发 Unit 数")
    monthly_tokens_used: int = Field(default=0, description="本月已用 Token（合计）")
    monthly_tokens_pipeline: int = Field(default=0, description="本月项目流水线 Token")
    monthly_tokens_support: int = Field(default=0, description="本月系统支持 Token")
    deepseek_enabled: bool = Field(default=True, description="是否启用 DeepSeek")
    gemini_enabled: bool = Field(default=False, description="是否启用 Gemini")
    preferred: str = Field(default="deepseek", description="双开时优先厂商")


class GeminiUpdate(BaseModel):
    model_config = ConfigDict(title="Gemini 配置更新")

    base_url: Optional[str] = Field(default=None, description="API 基址")
    model: Optional[str] = Field(default=None, description="模型名")
    match_recommend: Optional[bool] = Field(default=None, description="匹配推荐 Agent")
    parse_spec: Optional[bool] = Field(default=None, description="解析 Spec")
    island_fill: Optional[bool] = Field(default=None, description="业务岛填充")
    defense_ppt: Optional[bool] = Field(default=None, description="答辩 PPT 填页")
    er_labels: Optional[bool] = Field(default=None, description="E-R 中文补全 Agent")
    module_labels: Optional[bool] = Field(default=None, description="功能模块图命名 Agent")
    testcase_labels: Optional[bool] = Field(default=None, description="测试用例文案 Agent")
    auto_fix: Optional[bool] = Field(default=None, description="自动修复")
    qa_report: Optional[bool] = Field(default=None, description="质量报告")
    thesis_absorb_drafts: Optional[bool] = Field(default=None, description="终稿吸收三栏/覆盖预选")
    project_token_budget: Optional[int] = Field(default=None, description="单项目 Token 预算")
    monthly_token_budget: Optional[int] = Field(default=None, description="月度 Token 预算")
    fix_rounds_max: Optional[int] = Field(default=None, description="最大修复轮数")
    fill_unit_concurrency: Optional[int] = Field(default=None, ge=1, le=8, description="填岛拆解并发 Unit 数")
    deepseek_enabled: Optional[bool] = Field(default=None, description="启用 DeepSeek")
    gemini_enabled: Optional[bool] = Field(default=None, description="启用 Gemini")
    preferred: Optional[str] = Field(default=None, description="双开时优先厂商")


class DeepSeekBalanceInfo(BaseModel):
    model_config = ConfigDict(title="余额明细")

    currency: str = Field(default="CNY", description="币种")
    total_balance: str = Field(default="0", description="总余额")
    granted_balance: str = Field(default="0", description="赠送余额")
    topped_up_balance: str = Field(default="0", description="充值余额")


class DeepSeekBalance(BaseModel):
    model_config = ConfigDict(title="账户余额")

    ok: bool = Field(default=True, description="是否成功")
    message: str = Field(default="", description="说明")
    is_available: Optional[bool] = Field(default=None, description="账户是否可用")
    balance_infos: list[DeepSeekBalanceInfo] = Field(default_factory=list, description="余额列表")


class UnsplashSettings(BaseModel):
    model_config = ConfigDict(title="Unsplash 配图配置")

    key_configured: bool = Field(description="是否已配置 Access Key")
    key_masked: str = Field(description="Key 掩码")
    proxy_configured: bool = Field(
        default=False, description="是否已配置 UNSPLASH_HTTP_PROXY"
    )
    vault_auth_heroes: int = Field(default=0, description="本机登录氛围图缓存张数")
    vault_portal_banners: int = Field(default=0, description="本机门户轮播缓存张数")
    hints: list[str] = Field(default_factory=list, description="运营提示条目")
    hint: str = Field(
        default="",
        description="配置说明（多条合成）",
    )


class UnsplashVaultItem(BaseModel):
    model_config = ConfigDict(title="缓存图")

    name: str = Field(description="缓存文件名")
    mtime: int = Field(default=0, description="修改时间（秒），新的在前")


class UnsplashVaultDelete(BaseModel):
    model_config = ConfigDict(title="删除缓存图")

    names: list[str] = Field(default_factory=list, max_length=500, description="要删除的文件名")


class UnsplashVaultGroup(BaseModel):
    model_config = ConfigDict(title="缓存图分组")

    domain: str = Field(description="域代码")
    label: str = Field(description="域名")
    count: int = Field(description="本组张数")
    items: list[UnsplashVaultItem] = Field(default_factory=list)


class UnsplashVault(BaseModel):
    model_config = ConfigDict(title="本机缓存相册")

    kind: str = Field(description="auth 登录氛围 / portal 门户轮播")
    total: int = Field(description="张数")
    groups: list[UnsplashVaultGroup] = Field(default_factory=list)


class StatsOut(BaseModel):
    model_config = ConfigDict(title="项目统计")

    total: int = Field(description="总数")
    generating: int = Field(description="生成中")
    previewable: int = Field(description="可预览")
    pending_review: int = Field(default=0, description="待审：质检可下且未人工标")
    delivery_ready: int = Field(default=0, description="已审待发（人工）")
    delivery_delivered: int = Field(default=0, description="已发出（人工）")
    monthly_tokens: int = Field(description="本月 Token（合计）")
    monthly_tokens_pipeline: int = Field(default=0, description="本月项目流水线 Token")
    monthly_tokens_support: int = Field(default=0, description="本月系统支持 Token")
    monthly_budget: int = Field(description="月度预算")


class SystemInfo(BaseModel):
    model_config = ConfigDict(title="运行环境")

    jdk: str = Field(description="JDK 版本")
    maven: str = Field(description="Maven 版本")
    node: str = Field(description="Node 版本")
    mysql: str = Field(description="学生 MySQL 探测")
    factory_db: str = Field(default="", description="工厂元数据库")
    public_host: str = Field(default="127.0.0.1", description="对外主机")
    bind_host: str = Field(default="127.0.0.1", description="监听主机")
    backend_ports: str = Field(description="后端端口池")
    frontend_ports: str = Field(description="前端端口池")
    used_backend: list[int] = Field(description="已占用后端端口")
    used_frontend: list[int] = Field(description="已占用前端端口")
    managed_backend: list[int] = Field(default_factory=list, description="托管中后端端口")
    managed_frontend: list[int] = Field(default_factory=list, description="托管中前端端口")
    idle_backend: list[int] = Field(default_factory=list, description="可释放后端端口")
    idle_frontend: list[int] = Field(default_factory=list, description="可释放前端端口")
    workspace: str = Field(description="工作区目录")
    uploads: str = Field(description="上传目录")
    skeletons: str = Field(description="骨架目录")
    cache: str = Field(default="", description="共享缓存目录（data/cache）")
    preview_max_running: int = Field(
        default=3, description="预览并发上限（GF_PREVIEW_MAX_RUNNING）"
    )
    preview_running: int = Field(
        default=0, description="当前托管中预览路数（有托管后端端口的项目数近似）"
    )


class RuntimeState(BaseModel):
    model_config = ConfigDict(title="预览运行状态")

    backend_status: str = Field(default="stopped", description="后端状态")
    frontend_status: str = Field(default="stopped", description="前端状态")
    backend_port: int = Field(description="后端端口")
    frontend_port: int = Field(description="前端端口")
    public_host: str = Field(default="127.0.0.1", description="对外主机")
    project_status: str = Field(default="", description="项目状态")
    preview_url: Optional[str] = Field(default=None, description="前端预览地址")
    backend_url: Optional[str] = Field(default=None, description="后端地址")
    backend_log_tail: str = Field(default="", description="后端日志尾")
    frontend_log_tail: str = Field(default="", description="前端日志尾")
    preview_allowed: bool = Field(default=True, description="是否允许启动预览")
    preview_blocked_reason: Optional[str] = Field(default=None, description="不可启动预览的原因")


class ApiOk(BaseModel):
    model_config = ConfigDict(title="通用成功响应")

    ok: bool = Field(default=True, description="是否成功")
    message: str = Field(default="", description="说明")
    data: Any = Field(default=None, description="附加数据")


class RuntimeBatchIn(BaseModel):
    """批量预览启停请求体。"""

    model_config = ConfigDict(title="批量预览启停")

    action: Literal["start", "stop", "restart"] = Field(
        description="批量动作；start 对运行中的项目等价重启（start_backend/start_frontend 内部先停）"
    )
    ids: list[str] = Field(
        default_factory=list,
        description="目标项目 id；为空时仅 stop 生效（=全部运行中），启动类动作必须显式选择",
    )
    side: Literal["all", "backend", "frontend"] = Field(
        default="all", description="作用侧：整预览 / 仅后端 / 仅前端"
    )


class UploadClusterFile(BaseModel):
    model_config = ConfigDict(title="分堆材料")

    index: int = Field(description="文件索引")
    name: str = Field(description="文件名")
    role: str = Field(default="", description="proposal/taskbook/checklist/unknown")
    title: str = Field(default="", description="题目锚")
    signal: int = Field(default=0, description="业务信号分")
    fingerprint: list[str] = Field(default_factory=list, description="能力指纹")
    chars: int = Field(default=0, description="有效正文长度")


class UploadClusterGroup(BaseModel):
    model_config = ConfigDict(title="分堆项目簇")

    id: int = Field(description="簇序号")
    label: str = Field(description="建议项目标题")
    reason: str = Field(default="", description="归为一组的理由")
    files: list[UploadClusterFile] = Field(default_factory=list)


class UploadDiscardItem(BaseModel):
    model_config = ConfigDict(title="剔除材料")

    index: int = Field(description="文件索引")
    name: str = Field(description="文件名")
    reason: str = Field(default="", description="剔除原因")


class UploadPlanOut(BaseModel):
    model_config = ConfigDict(title="上传分堆方案")

    plan_id: str = Field(description="方案 ID，确认时回传")
    source: str = Field(description="llm / rules / confirmed")
    llm_ok: bool = Field(default=False, description="是否采用了 LLM 分堆")
    notes: str = Field(default="", description="说明")
    files: list[UploadClusterFile] = Field(default_factory=list)
    discard: list[UploadDiscardItem] = Field(default_factory=list)
    clusters: list[UploadClusterGroup] = Field(default_factory=list)


class UploadConfirmIn(BaseModel):
    model_config = ConfigDict(title="确认上传分堆")

    plan_id: str = Field(description="方案 ID")
    clusters: Optional[list[list[int]]] = Field(
        default=None, description="可选：覆盖簇内文件索引"
    )
    discard: Optional[list[int]] = Field(default=None, description="可选：覆盖剔除索引")


class UploadConfirmOut(BaseModel):
    model_config = ConfigDict(title="确认上传结果")

    projects: list[ProjectDetail] = Field(default_factory=list)
    discarded: list[UploadDiscardItem] = Field(default_factory=list)
    notes: str = Field(default="")


class SampleProposalRequest(BaseModel):
    model_config = ConfigDict(title="生成测试开题")

    domain: Optional[str] = Field(default=None, description="锚定领域 ID，如 DOM-FORUM")
    pack_id: Optional[str] = Field(default=None, description="指定选题包 ID")
    seed: Optional[int] = Field(default=None, description="随机种子")
    use_llm: bool = Field(default=True, description="是否用 DeepSeek/Gemini 润色")
    pressure: bool = Field(
        default=False,
        description="真单压力档：写入本域扫词开触发词，便于空窗模拟真开题挂载",
    )


class SampleProposalResult(BaseModel):
    model_config = ConfigDict(title="测试开题结果")

    pack_id: str = Field(description="选题包 ID")
    anchor_domain: str = Field(description="锚定领域")
    title: str = Field(description="题目")
    filename: str = Field(description="建议文件名")
    text: str = Field(description="开题全文")
    used_llm: bool = Field(description="是否经过 LLM 润色")
    digressions: list[str] = Field(default_factory=list, description="本期不做的跑偏项")
    l1_extras: list[str] = Field(default_factory=list, description="可选亮点")
    ai_feature: Optional[str] = Field(
        default=None, description="若随机写入了 A 类 AI 挂件功能句则返回该句"
    )
    pressure: bool = Field(default=False, description="是否真单压力档")
