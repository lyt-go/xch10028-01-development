"""测绘记录 -- 遗址地形测绘管理。关联遗址和探方空间数据。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class SurveyMappingService(BaseModuleService):
    MODULE = "survey_mapping"
    ENTITY = "测绘数据"
    LIST_FIELDS = ["测绘对象", "测绘方法", "控制点数量", "测图比例", "测绘成果", "测绘人", "测绘日期", "备注说明"]
    REQUIRED_FIELDS = ["测绘对象", "测绘方法", "控制点数量"]
    STATUS_ORDER = ["待测绘", "已测绘", "已出图", "已归档"]
    ACTION_RULES = {"开始测绘": "已测绘", "提交成果": "已出图", "归档图纸": "已归档"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "测绘对象"
    LINK_TARGET = "site_register"
    LINK_TARGET_FIELD = "遗址编号"
    CROSS_CHECK = [
        {"actions": ["开始测绘"], "module": "site_register",
         "link_field": "测绘对象", "target_field": "遗址编号",
         "require_statuses": ["已入库", "发掘中"], "require_exists": True},
    ]

    def survey_coordinate_binding(self, survey_id: int) -> dict[str, Any]:
        """测绘坐标绑定：关联遗址和探方坐标信息。"""
        entry = store.find(self.MODULE, survey_id)
        if entry is None:
            return {"ok": False, "message": f"测绘 {survey_id} 不存在"}
        obj = entry.get("测绘对象", "")
        sites = [r for r in store.rows("site_register")
                 if str(r.get("遗址编号", "")) == obj]
        trenches = [r for r in store.rows("trench_layout")
                    if str(r.get("所属遗址", "")) == obj]
        return {
            "ok": True, "survey": entry,
            "linked_sites": [{"id": s["id"], "name": s.get("遗址名称"), "location": s.get("地理位置")} for s in sites],
            "linked_trenches": [{"id": t["id"], "code": t.get("探方编号"), "coord": t.get("探方坐标"), "size": t.get("边长尺寸")} for t in trenches],
            "site_count": len(sites), "trench_count": len(trenches),
        }