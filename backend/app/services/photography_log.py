"""摄影记录 -- 遗物和遗迹的专业摄影档案管理。上游依赖遗迹或遗物。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService


class PhotographyLogService(BaseModuleService):
    MODULE = "photography_log"
    ENTITY = "照片档案"
    LIST_FIELDS = ["拍摄对象", "拍摄类型", "拍摄角度", "比例尺", "存储位置", "拍摄人", "拍摄日期", "备注说明"]
    REQUIRED_FIELDS = ["拍摄对象", "拍摄类型", "拍摄角度"]
    STATUS_ORDER = ["待整理", "已整理", "已归档", "需重拍"]
    ACTION_RULES = {"整理归档": "已整理", "添加标注": "已归档", "申请重拍": "需重拍"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "拍摄对象"
    LINK_TARGET = "feature_record"
    LINK_TARGET_FIELD = "遗迹编号"
    CROSS_CHECK = [
        {"actions": ["整理归档"], "module": "feature_record",
         "link_field": "拍摄对象", "target_field": "遗迹编号",
         "require_statuses": ["已记录", "已绘图"], "require_exists": True},
    ]