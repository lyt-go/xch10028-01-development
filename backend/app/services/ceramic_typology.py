"""陶器类型学 -- 出土陶器类型分析与分期断代。上游依赖遗物登记，下游供学术论文引用。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class CeramicTypologyService(BaseModuleService):
    MODULE = "ceramic_typology"
    ENTITY = "类型记录"
    LIST_FIELDS = ["器物编号", "器型类型", "纹饰描述", "胎质描述", "制作工艺", "分期断代", "鉴定人", "备注说明"]
    REQUIRED_FIELDS = ["器物编号", "器型类型", "纹饰描述"]
    STATUS_ORDER = ["待鉴定", "已鉴定", "已分期", "已发表"]
    ACTION_RULES = {"确认分期": "已鉴定", "提交复核": "已分期", "发表成果": "已发表"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "器物编号"
    LINK_TARGET = "artifact_register"
    LINK_TARGET_FIELD = "遗物编号"
    CROSS_CHECK = [
        {"actions": ["确认分期"], "module": "artifact_register",
         "link_field": "器物编号", "target_field": "遗物编号",
         "require_statuses": ["已登记", "已清洗", "已入库"], "require_exists": True},
    ]

    def typology_matrix(self) -> dict[str, Any]:
        """陶器类型学矩阵：按器型和分期统计并做交叉分析。"""
        rows = store.rows(self.MODULE)
        type_counts = {}
        period_counts = {}
        matrix = {}
        for r in rows:
            tp = r.get("器型类型", "未分类")
            pd = r.get("分期断代", "未分期")
            type_counts[tp] = type_counts.get(tp, 0) + 1
            period_counts[pd] = period_counts.get(pd, 0) + 1
            key = f"{tp}×{pd}"
            matrix[key] = matrix.get(key, 0) + 1
        return {
            "ok": True, "total": len(rows),
            "artifact_linked": sum(1 for r in rows
                if any(str(a.get("遗物编号", "")) == str(r.get("器物编号", ""))
                       for a in store.rows("artifact_register"))),
            "by_type": type_counts,
            "by_period": period_counts,
            "cross_matrix": matrix,
        }