"""绘图档案 -- 遗迹和地层剖面绘图管理。上游依赖遗迹记录。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService


class DrawingArchiveService(BaseModuleService):
    MODULE = "drawing_archive"
    ENTITY = "绘图记录"
    LIST_FIELDS = ["绘图编号", "绘图对象", "绘图类型", "绘图比例", "绘图材料", "绘图人", "绘图日期", "备注说明"]
    REQUIRED_FIELDS = ["绘图编号", "绘图对象", "绘图类型"]
    STATUS_ORDER = ["绘制中", "已完成", "已扫描", "已归档"]
    ACTION_RULES = {"完成绘图": "已完成", "扫描归档": "已扫描", "入库保存": "已归档"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "绘图对象"
    LINK_TARGET = "feature_record"
    LINK_TARGET_FIELD = "遗迹编号"
    CROSS_CHECK = [
        {"actions": ["完成绘图"], "module": "feature_record",
         "link_field": "绘图对象", "target_field": "遗迹编号",
         "require_statuses": ["已记录"], "require_exists": True},
    ]