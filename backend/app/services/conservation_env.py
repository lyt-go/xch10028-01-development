"""保存环境 -- 文物保存环境监测。关联修复后的文物，检测温湿度和光照。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class ConservationEnvService(BaseModuleService):
    MODULE = "conservation_env"
    ENTITY = "环境记录"
    LIST_FIELDS = ["保存空间", "温度读数", "湿度读数", "光照强度", "空气质量", "记录人", "记录日期", "备注说明"]
    REQUIRED_FIELDS = ["保存空间", "温度读数", "湿度读数"]
    STATUS_ORDER = ["正常", "已超标", "已调整", "持续异常"]
    ACTION_RULES = {"记录数据": "正常", "标记超标": "已超标", "调整环境": "已调整"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "保存空间"
    LINK_TARGET = "restoration_record"
    LINK_TARGET_FIELD = "修复对象"
    CROSS_CHECK = []

    def env_alert_summary(self) -> dict[str, Any]:
        """环境告警摘要：按空间统计异常并关联修复状态。"""
        rows = store.rows(self.MODULE)
        by_space = {}
        for r in rows:
            sp = r.get("保存空间", "未知")
            if sp not in by_space:
                by_space[sp] = {"total": 0, "abnormal": 0, "records": []}
            by_space[sp]["total"] += 1
            if r.get("status") in ("已超标", "持续异常"):
                by_space[sp]["abnormal"] += 1
            by_space[sp]["records"].append({
                "id": r["id"], "date": r.get("记录日期"),
                "temp": r.get("温度读数"), "humidity": r.get("湿度读数"),
                "light": r.get("光照强度"), "status": r.get("status"),
            })
        alerts = [{"space": k, **v} for k, v in by_space.items() if v["abnormal"] > 0]
        return {
            "ok": True, "total_records": len(rows),
            "total_abnormal": sum(1 for r in rows if r.get("status") in ("已超标", "持续异常")),
            "by_space": by_space, "alerts": alerts,
        }