"""发掘日志 -- 每日发掘工作日志管理。关联探方，下游供田野报告汇总。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class DailyJournalService(BaseModuleService):
    MODULE = "daily_journal"
    ENTITY = "日志档案"
    LIST_FIELDS = ["发掘日期", "所属探方", "工作内容", "重要发现", "环境条件", "记录人", "到场人员", "备注说明"]
    REQUIRED_FIELDS = ["发掘日期", "所属探方", "工作内容"]
    STATUS_ORDER = ["待填写", "已填写", "已审阅", "需补充"]
    ACTION_RULES = {"提交日志": "已填写", "审阅通过": "已审阅", "退回补充": "需补充"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "所属探方"
    LINK_TARGET = "trench_layout"
    LINK_TARGET_FIELD = "探方编号"
    CROSS_CHECK = [
        {"actions": ["提交日志"], "module": "trench_layout",
         "link_field": "所属探方", "target_field": "探方编号",
         "require_statuses": ["已布设", "发掘中"], "require_exists": True},
    ]

    def journal_report_export(self, trench_code: str = "") -> dict[str, Any]:
        """导出探索方或全部日志作为报告素材。"""
        rows = store.rows(self.MODULE)
        if trench_code:
            rows = [r for r in rows if str(r.get("所属探方", "")) == trench_code]
        by_date = {}
        for r in rows:
            d = r.get("发掘日期", "")
            if d not in by_date:
                by_date[d] = []
            by_date[d].append({
                "id": r["id"], "trench": r.get("所属探方"),
                "work": r.get("工作内容"), "findings": r.get("重要发现"),
                "staff": r.get("到场人员"), "status": r.get("status"),
            })
        return {
            "ok": True, "total_days": len(by_date),
            "total_entries": len(rows),
            "daily_log": {k: v for k, v in sorted(by_date.items())},
        }