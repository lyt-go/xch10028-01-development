"""遗址登记 -- 考古遗址信息管理，是数据链路的起点。"""
from __future__ import annotations
from typing import Any
from app.services.base import BaseModuleService
from app.store import store


class SiteRegisterService(BaseModuleService):
    MODULE = "site_register"
    ENTITY = "遗址档案"
    LIST_FIELDS = ["遗址编号", "遗址名称", "所属年代", "遗址类型", "地理位置", "发现日期", "登记人", "备注说明"]
    REQUIRED_FIELDS = ["遗址编号", "遗址名称", "所属年代"]
    STATUS_ORDER = ["待登记", "已入库", "发掘中", "已回填"]
    ACTION_RULES = {"确认入库": "已入库", "开始发掘": "发掘中", "完成回填": "已回填"}
    NEGATIVE_ACTIONS = []
    LINK_FIELD = "遗址编号"
    LINK_TARGET = ""
    LINK_TARGET_FIELD = ""
    CROSS_CHECK = []

    def site_complete_overview(self, site_id: int) -> dict[str, Any]:
        """遗址全景：汇总该遗址下所有探方、地层、遗物、遗迹统计。"""
        entry = store.find(self.MODULE, site_id)
        if entry is None:
            return {"ok": False, "message": f"遗址 {site_id} 不存在"}
        site_code = entry.get("遗址编号", "")
        trenches = [r for r in store.rows("trench_layout")
                    if str(r.get("所属遗址", "")) == site_code]
        all_strata = []
        all_artifacts = []
        all_features = []
        for t in trenches:
            t_code = t.get("探方编号", "")
            all_strata.extend([r for r in store.rows("stratum_record")
                               if str(r.get("所属探方", "")) == t_code])
            all_features.extend([r for r in store.rows("feature_record")
                                 if str(r.get("所属探方", "")) == t_code])
        for s in all_strata:
            s_code = s.get("层位编号", "")
            all_artifacts.extend([r for r in store.rows("artifact_register")
                                  if str(r.get("出土层位", "")) == s_code])
        journals = [r for r in store.rows("daily_journal")
                    if any(str(r.get("所属探方", "")) == str(t.get("探方编号", "")) for t in trenches)]
        reports = [r for r in store.rows("field_report")
                   if str(r.get("所属遗址", "")) == site_code]
        surveys = [r for r in store.rows("survey_mapping")
                   if str(r.get("测绘对象", "")) == site_code]
        papers = [r for r in store.rows("academic_paper")
                  if str(r.get("研究遗址", "")) == site_code]
        return {
            "ok": True, "site": entry,
            "trenches": len(trenches), "strata": len(all_strata),
            "features": len(all_features), "artifacts": len(all_artifacts),
            "journals": len(journals), "reports": len(reports),
            "surveys": len(surveys), "papers": len(papers),
            "trench_list": [{"id": t["id"], "code": t.get("探方编号"), "status": t.get("status")} for t in trenches],
        }