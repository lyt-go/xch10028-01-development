"""文物修复 -- 出土文物的保护修复。上游依赖遗物登记，下游关联保存环境监测。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class RestorationRecordService(BaseModuleService):
    MODULE = "restoration_record"
    ENTITY = "修复档案"
    LIST_FIELDS = ["修复对象", "病害类型", "修复方法", "修复材料", "修复周期", "修复师", "修复状态", "备注说明"]
    REQUIRED_FIELDS = ["修复对象", "病害类型", "修复方法"]
    STATUS_ORDER = ["待修复", "修复中", "已修复", "需重做"]
    ACTION_RULES = {"开始修复": "修复中", "完成修复": "已修复", "申请重做": "需重做"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "修复对象"
    LINK_TARGET = "artifact_register"
    LINK_TARGET_FIELD = "遗物编号"
    CROSS_CHECK = [
        {"actions": ["开始修复"], "module": "artifact_register",
         "link_field": "修复对象", "target_field": "遗物编号",
         "require_statuses": ["已登记", "已清洗", "已入库"], "require_exists": True},
    ]

    def restoration_progress(self) -> dict[str, Any]:
        """全局修复进度统计：按状态分组并计算完成率。"""
        rows = store.rows(self.MODULE)
        total = len(rows)
        completed = sum(1 for r in rows if r.get("status") == "已修复")
        in_progress = sum(1 for r in rows if r.get("status") == "修复中")
        pending = sum(1 for r in rows if r.get("status") == "待修复")
        redo = sum(1 for r in rows if r.get("status") == "需重做")
        env_issues = sum(1 for r in store.rows("conservation_env") if r.get("status") == "已超标")
        items = []
        for r in rows:
            art = next((a for a in store.rows("artifact_register")
                        if str(a.get("遗物编号", "")) == str(r.get("修复对象", ""))), None)
            items.append({
                "id": r["id"], "object": r.get("修复对象", ""),
                "method": r.get("修复方法", ""), "restorer": r.get("修复师", ""),
                "status": r.get("status", ""),
                "artifact_type": art.get("遗物类型", "") if art else "",
                "artifact_name": art.get("器物名称", "") if art else "",
            })
        return {
            "ok": True, "total": total, "completed": completed,
            "in_progress": in_progress, "pending": pending, "redo": redo,
            "completion_rate": round(completed / total * 100, 1) if total else 0,
            "env_issues": env_issues, "items": items,
        }