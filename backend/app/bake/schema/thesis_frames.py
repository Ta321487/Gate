"""论文里明年可能改口吻的固定句式。

只放骨架。步骤、模块名、表名、角色仍由各图和库表填进来。
学生包界面文案、菜单名、事件流句子不在这里。
"""

from __future__ import annotations


ACTIVITY_PROSE_FRAME = {
    "lead": "{topic}活动流程：",
    "after_login": "后",
    "between": "，",
    "close": "{topic}活动图如下。",
}


def sequence_workflow_heading(topic: str) -> str:
    return f"{topic}的工作流程如下："


def chapter_module_sentence(branch: str, names: list[str]) -> str:
    return f"{branch}的功能模块包括{'、'.join(names)}。"


def chapter_align_note(rows: list[dict]) -> str:
    """开题和任务书还没收成同一个功能时，写在可复制的句子后面。"""
    bits: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        ident = str(row.get("identity") or "").strip()
        task = str(row.get("task") or "").strip()
        opening = "、".join(str(x) for x in (row.get("opening") or []) if str(x).strip())
        if not task or not opening:
            continue
        who = f"{ident}的" if ident else ""
        bits.append(f"{who}「{task}」与开题「{opening}」")
    if not bits:
        return ""
    return "下列说法还没有收成同一个功能：" + "；".join(bits) + "。"


def chapter5_heading(noun: str) -> str:
    return f"第5章  {noun}实现"


def chapter5_intro(noun: str) -> str:
    return (
        f"本章说明本{noun}各端页面如何完成第4章功能结构图中的功能。"
        "功能名称与功能结构图一致，不另写图上没有的页面。"
    )


def chapter5_section_heading(index: int, identity: str) -> str:
    return f"5.{index}  {identity}功能实现"


def chapter5_section_lead(identity: str, names: str) -> str:
    return f"{identity}登录后，可使用{names}。"


def chapter5_module_line(index: int, name: str, figure_no: int) -> str:
    return (
        f"（{index}）{name}。打开{name}页面完成本项操作，"
        f"{name}页面如图5.{figure_no}所示。"
    )


def chapter5_module_line_on_host(
    index: int, name: str, host_label: str, figure_no: int
) -> str:
    """材料独立成框、交付落在宿主页：插图采宿主，正文不假装有专页。"""
    host = (host_label or "").strip() or "业务"
    return (
        f"（{index}）{name}。在{host}页面完成本项操作，"
        f"相关界面如图5.{figure_no}所示。"
    )


def chapter5_module_line_no_page(index: int, name: str) -> str:
    """功能图有框、交付菜单无 path：正文注明无页面，不写「如图」。"""
    return f"（{index}）{name}。本包无对应页面，不配插图。"


def architecture_description(noun: str, role_list: str) -> str:
    return (
        f"本{noun}采用 B/S 架构，面向{role_list}等角色；"
        "角色经页面发起 HTTPS 请求，前端 Vue 与后端 SpringBoot 交互，数据持久化于 MySQL。"
    )


def concept_intro_lines(n: int, nouns: list[str], *, noun: str = "系统") -> list[str]:
    listed = "、".join(nouns) if nouns else "（无）"
    return [
        "4.6.1  数据库概念设计",
        (
            f"概念设计用来划定本{noun}要长期保存的业务对象，以及这些对象之间如何对应。"
            "本节只写实体、属性和联系基数，不写字段类型，也不写存储方式。"
            "实体、属性和联系都按当前数据库表结构整理，与 E-R 图以及后文的逻辑设计、物理设计是同一批对象，"
            "不另增表中没有的实体或属性。"
        ),
        (
            f"本{noun}概念模型包含{n}个实体，分别是：{listed}。"
            "各实体的属性图和总体 E-R 图见本论文的 E-R 图。"
            "下面列出的是实体自身字段；指向其他实体的外键不重复写入属性，改在联系中说明。"
        ),
    ]


def concept_relation_lead() -> str:
    return "实体之间的联系按表间参照关系确定，括号中的基数与 E-R 图一致。"


def concept_attr_line(index: int, noun: str, attrs: str) -> str:
    return f"（{index}）{noun}实体的属性包括：{attrs}。"


def logical_intro() -> str:
    return (
        "数据库中对逻辑结构进行设计，先需要进行E-R图的绘制，通过绘制E-R图将E-R图转化为"
        "DBMS所接受的数据模型的逻辑结构，E-R图中逻辑结构如下所示，"
        "带有波浪线为外键，带有横线为主键。"
    )


def logical_heading() -> str:
    return "4.6.2  数据库逻辑设计"


def physical_heading() -> str:
    return "4.6.3  数据库物理设计"


def table_stored_purpose(label: str) -> str:
    name = label[:-1] if label.endswith("表") else label
    return f"{name}的信息存储在该表中"


def physical_table_caption(index: int, zh: str, en: str) -> str:
    return f"表4.{index} {zh}{en}"


def physical_table_lead(index: int, zh: str, en: str, purpose: str, shell: str = "") -> str:
    return f"（{index}）{zh}{en}，{purpose}，具体内容如表4.{index}所示。{shell}"


def physical_intro(
    *,
    db_name: str,
    table_count: int,
    biz_count: int,
    shell_count: int,
    main_names: str,
) -> str:
    shell_part = f"，辅助表{shell_count}张" if shell_count else ""
    return (
        f"考虑到{db_name}的数据存储需求，最终选定 MySQL 作为数据库系统。"
        "MySQL 具备传输速度快、性能优越等特点，能够很好地满足系统运行需要。"
        f"围绕不同功能模块，共设计 {table_count} 张数据表"
        f"（业务表{biz_count}张"
        + shell_part
        + f"），主要包括：{main_names}。"
        "以下表结构均来自交付包 sql/schema.sql，未增删表或字段。表格的结构如下"
    )


def usecase_desc_heading(title: str) -> str:
    return f"## {title} — 用例描述表"


def usecase_desc_scope_line(names: list[str]) -> str:
    shown = "、".join(names) if names else "（暂无）"
    return f"由于内容篇幅限制，本次仅针对{shown}这{len(names)}个用例进行阐述。"


def usecase_desc_intro(names: list[str]) -> str:
    if not names:
        return "当前交付菜单不足以生成用例描述表。"
    return usecase_desc_scope_line(names)


def usecase_desc_lead(index: int, name: str, table_no: str) -> str:
    return f"（{index}）{name}功能的用例说明，{name}的用例描述表见表{table_no}所示。"


def usecase_desc_table_title(table_no: str, name: str) -> str:
    return f"表{table_no} “{name}”的用例描述表"
