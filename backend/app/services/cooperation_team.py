"""合作团队 -- 发掘项目合作研究团队管理。各模块均可关联。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class CooperationTeamService(BaseModuleService):
    MODULE = "cooperation_team"
    ENTITY = "团队档案"
    LIST_FIELDS = ["团队名称", "所属机构", "参与人员", "分工内容", "参与周期", "负责人", "协作状态", "备注说明"]
    REQUIRED_FIELDS = ["团队名称", "所属机构", "参与人员"]
    STATUS_ORDER = ["待确认", "已确认", "参与中", "已结束"]
    ACTION_RULES = {"确认协作": "已确认", "启动参与": "参与中", "结束参与": "已结束"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "团队名称"
    LINK_TARGET = ""
    LINK_TARGET_FIELD = ""
    CROSS_CHECK = []

    def team_contribution_map(self, team_id: int) -> dict[str, Any]:
        """团队贡献地图：关联各模块贡献统计。"""
        entry = store.find(self.MODULE, team_id)
        if entry is None:
            return {"ok": False, "message": f"团队 {team_id} 不存在"}
        team_name = entry.get("团队名称", "")
        contributions = {}
        for mn in store.module_names():
            if mn == self.MODULE:
                continue
            for r in store.rows(mn):
                row_str = str(r)
                if team_name in row_str:
                    contributions[mn] = contributions.get(mn, 0) + 1
        return {
            "ok": True, "team": entry,
            "contributions": contributions,
            "total_modules": len(contributions),
            "active_members": entry.get("参与人员", ""),
        }