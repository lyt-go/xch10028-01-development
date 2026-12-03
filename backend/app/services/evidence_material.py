"""章节取证材料库 -- 存放田野报告章节可被引用的实测正文与配图。

材料严格绑定到「报告编号 + 报告章节 + 所属遗址」，不进入通用资源服务注册表，
其状态流转只能经由取证专用接口（报错、补齐、归属确认）完成，避免越权改证。
"""
from __future__ import annotations

from typing import Any

from app.store import store

MODULE = "evidence_material"

# 材料类型
KIND_TEXT = "实测正文"
KIND_FIGURE = "配图"

# 材料取证状态
STATUS_VERIFIED = "已取证"
STATUS_PENDING = "待核归属"
STATUS_REJECTED = "不予取证"

MATERIAL_PREFIX = "EVID"


class EvidenceMaterialService:
    """章节取证材料的登记与核验，不继承通用动作骨架。"""

    def list_materials(self, *, report_code: str | None = None,
                       chapter: str | None = None) -> list[dict[str, Any]]:
        rows = list(store.rows(MODULE))
        if report_code:
            rows = [r for r in rows if str(r.get("报告编号", "")) == report_code]
        if chapter:
            rows = [r for r in rows if str(r.get("报告章节", "")) == chapter]
        return rows

    def get(self, material_id: int) -> dict[str, Any] | None:
        return store.find(MODULE, material_id)

    def find_by_code(self, material_code: str) -> dict[str, Any] | None:
        return next(
            (r for r in store.rows(MODULE) if str(r.get("材料编号", "")) == material_code),
            None,
        )

    def _next_id(self, rows: list[dict[str, Any]]) -> int:
        return max((int(r.get("id", 0)) for r in rows), default=0) + 1

    def _next_code(self, rows: list[dict[str, Any]]) -> str:
        return f"{MATERIAL_PREFIX}-{len(rows) + 1:04d}"

    def register(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        required = ["报告编号", "报告章节", "所属遗址", "材料类型", "材料名称"]
        missing = [f for f in required if not str(values.get(f) or "").strip()]
        if missing:
            return None, missing
        kind = str(values.get("材料类型", "")).strip()
        if kind not in (KIND_TEXT, KIND_FIGURE):
            return None, ["材料类型"]
        with store.edit(MODULE):
            rows = store.rows(MODULE)
            material = {
                "id": self._next_id(rows),
                "材料编号": str(values.get("材料编号") or self._next_code(rows)).strip(),
                "报告编号": str(values["报告编号"]).strip(),
                "报告章节": str(values["报告章节"]).strip(),
                "所属遗址": str(values["所属遗址"]).strip(),
                "材料类型": kind,
                "材料名称": str(values["材料名称"]).strip(),
                "层位注明": str(values.get("层位注明", "") or "").strip(),
                "归属状态": str(values.get("归属状态") or STATUS_VERIFIED).strip(),
                "登记人": str(values.get("登记人", "") or "").strip(),
                "备注说明": str(values.get("备注说明", "") or "").strip(),
                "status": str(values.get("归属状态") or STATUS_VERIFIED).strip(),
                "pending": str(values.get("归属状态") or STATUS_VERIFIED).strip() != STATUS_VERIFIED,
                "abnormal": False,
            }
            rows.append(material)
            return material, []

    def mark_pending(self, material_id: int, reason: str) -> tuple[dict[str, Any] | None, str]:
        with store.edit(MODULE):
            material = store.find(MODULE, material_id)
            if material is None:
                return None, f"取证材料 {material_id} 不存在"
            material["归属状态"] = STATUS_PENDING
            material["status"] = STATUS_PENDING
            material["pending"] = True
            material["abnormal"] = True
            note = f"层位注明有误，归属待核：{reason}".rstrip("：")
            material["备注说明"] = (
                f"{material.get('备注说明', '')}｜{note}".strip("｜") if material.get("备注说明") else note
            )
            return material, "配图已标记为待核归属，不得作为已取证材料"

    def confirm(self, material_id: int, layer_note: str | None = None) -> tuple[dict[str, Any] | None, str]:
        with store.edit(MODULE):
            material = store.find(MODULE, material_id)
            if material is None:
                return None, f"取证材料 {material_id} 不存在"
            if material.get("材料类型") != KIND_FIGURE:
                return None, "仅配图材料需要确认归属"
            if layer_note:
                material["层位注明"] = layer_note.strip()
            material["归属状态"] = STATUS_VERIFIED
            material["status"] = STATUS_VERIFIED
            material["pending"] = False
            material["abnormal"] = False
            return material, "配图归属已确认，转为已取证材料"

    def scope_materials(self, report_code: str, chapter: str, site_code: str) -> list[dict[str, Any]]:
        """返回严格属于该报告该节（且遗址一致）的全部材料，邻遗址同名小节不会混入。"""
        return [
            r for r in store.rows(MODULE)
            if str(r.get("报告编号", "")) == str(report_code)
            and str(r.get("报告章节", "")) == str(chapter)
            and str(r.get("所属遗址", "")) == str(site_code)
        ]


evidence_material_service = EvidenceMaterialService()
