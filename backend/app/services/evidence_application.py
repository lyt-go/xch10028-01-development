"""章节取证申请与凭单。

论文作者引用田野报告章节前先发起取证申请，系统核对该节已取证材料后开具
章节取证凭单。凭单写明「获准使用范围」与「仍待补齐的证据」，存疑配图只能
列为待核证据，不能当作已取证材料。申请号长期保留，补证后凭原申请号接续。
"""
from __future__ import annotations

from datetime import date
from typing import Any

from app.store import store
from app.services.evidence_material import (
    KIND_FIGURE,
    KIND_TEXT,
    STATUS_PENDING,
    STATUS_VERIFIED,
    evidence_material_service,
)

MODULE = "evidence_application"
PUBLICATION_MODULE = "paper_publication"

# 申请（凭单）状态
STATE_PARTIAL = "部分取证"      # 实测正文可用，仍有待核配图
STATE_COMPLETE = "全节取证"     # 该节全部材料均已取证
STATE_SUSPENDED = "全节挂起"    # 论文坚持引用存疑配图，整节挂起

# 发表审定结论
DECISION_TEXT_ONLY = "只准文字继续"
DECISION_SUSPENDED = "全节挂起"
DECISION_FULL = "全节获准"

APPLICATION_PREFIX = "EAPP"
VOUCHER_PREFIX = "VOUC"
PAPER_RECORD_PREFIX = "PUB"


class EvidenceApplicationService:
    # ---- 基础读取 ----
    def list_applications(self, *, paper_code: str | None = None,
                          report_code: str | None = None) -> list[dict[str, Any]]:
        rows = list(store.rows(MODULE))
        if paper_code:
            rows = [r for r in rows if str(r.get("论文编号", "")) == paper_code]
        if report_code:
            rows = [r for r in rows if str(r.get("报告编号", "")) == report_code]
        return rows

    def get(self, application_id: int) -> dict[str, Any] | None:
        return store.find(MODULE, application_id)

    def find_by_application_no(self, application_no: str) -> dict[str, Any] | None:
        return next(
            (r for r in store.rows(MODULE) if str(r.get("申请号", "")) == application_no),
            None,
        )

    def _next_id(self, rows: list[dict[str, Any]]) -> int:
        return max((int(r.get("id", 0)) for r in rows), default=0) + 1

    # ---- 申请与凭单 ----
    def apply(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str], int]:
        """发起章节取证申请并开具凭单。返回 (申请, 缺失字段, 建议HTTP状态码)。"""
        required = ["报告编号", "报告章节", "所属遗址", "论文编号", "申请人"]
        missing = [f for f in required if not str(values.get(f) or "").strip()]
        if missing:
            return None, missing, 422

        report_code = str(values["报告编号"]).strip()
        chapter = str(values["报告章节"]).strip()
        site_code = str(values["所属遗址"]).strip()

        # 领域边界：申请的报告章节必须在田野报告中真实存在，且遗址一致。
        report = next(
            (r for r in store.rows("field_report")
             if str(r.get("报告编号", "")) == report_code),
            None,
        )
        if report is None:
            return None, [f"报告编号 {report_code} 不存在，无法取证"], 404
        if str(report.get("报告章节", "")) != chapter:
            return None, [f"报告 {report_code} 不含章节「{chapter}」，邻遗址同名小节不能混入"], 400
        if str(report.get("所属遗址", "")) != site_code:
            return None, ["所属遗址与报告登记遗址不一致，禁止跨遗址取证"], 400

        materials = evidence_material_service.scope_materials(report_code, chapter, site_code)
        verified = [m for m in materials if m.get("归属状态") == STATUS_VERIFIED]
        pending = [m for m in materials if m.get("归属状态") == STATUS_PENDING]

        with store.edit(MODULE):
            rows = store.rows(MODULE)
            seq = len(rows) + 1
            application_no = f"{APPLICATION_PREFIX}-{date.today().year}-{seq:04d}"
            voucher_no = f"{VOUCHER_PREFIX}-{date.today().year}-{seq:04d}"
            entry = {
                "id": self._next_id(rows),
                "申请号": application_no,
                "论文编号": str(values["论文编号"]).strip(),
                "报告编号": report_code,
                "报告章节": chapter,
                "所属遗址": site_code,
                "申请人": str(values["申请人"]).strip(),
                "凭单编号": voucher_no,
                "已取证材料": [self._material_ref(m) for m in verified],
                "待核材料": [self._material_ref(m) for m in pending],
                "获准使用范围": self._granted_scope(verified),
                "待补证据": [self._pending_note(m) for m in pending],
                "等待原因": self._waiting_reason(pending),
                "接续申请号": application_no,
                "status": STATE_COMPLETE if not pending else STATE_PARTIAL,
                "pending": bool(pending),
                "abnormal": False,
                "凭单历史": [
                    {
                        "凭单编号": voucher_no,
                        "时间": str(date.today()),
                        "获准使用范围": self._granted_scope(verified),
                        "待补证据": [self._pending_note(m) for m in pending],
                        "等待原因": self._waiting_reason(pending),
                    }
                ],
            }
            rows.append(entry)
            return entry, [], 201

    def report_bad_figure(self, application_id: int, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, str, int]:
        """申请发出后编辑补报一张层位注明有误的配图：图进入待核，凭单同步收窄。"""
        application = self.get(application_id)
        if application is None:
            return None, f"取证申请 {application_id} 不存在", 404

        material_values = {
            "报告编号": application["报告编号"],
            "报告章节": application["报告章节"],
            "所属遗址": application["所属遗址"],
            "材料类型": KIND_FIGURE,
            "材料名称": str(payload.get("材料名称", "") or "").strip() or "编辑补报配图",
            "层位注明": str(payload.get("层位注明", "") or "").strip(),
            "登记人": str(payload.get("登记人", "") or application["申请人"]).strip(),
            "备注说明": str(payload.get("备注说明", "") or "").strip(),
            "归属状态": STATUS_PENDING,
        }
        material, missing = evidence_material_service.register(material_values)
        if missing:
            return None, f"补报配图缺少字段：{'、'.join(missing)}", 422
        reason = str(payload.get("报错原因", "") or "层位注明有误，归属尚未确认").strip()
        material, _ = evidence_material_service.mark_pending(material["id"], reason)

        return self._refresh_voucher(application_id, f"编辑补报存疑配图（{material['材料编号']}）：{reason}")

    def supplement_figure(self, application_id: int, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, str, int]:
        """补齐图件：登记新配图并确认归属，随后凭原申请号重新核定凭单。"""
        application = self.get(application_id)
        if application is None:
            return None, f"取证申请 {application_id} 不存在", 404

        material_values = {
            "报告编号": application["报告编号"],
            "报告章节": application["报告章节"],
            "所属遗址": application["所属遗址"],
            "材料类型": KIND_FIGURE,
            "材料名称": str(payload.get("材料名称", "") or "").strip() or "补齐配图",
            "层位注明": str(payload.get("层位注明", "") or "").strip(),
            "登记人": str(payload.get("登记人", "") or application["申请人"]).strip(),
            "备注说明": str(payload.get("备注说明", "") or "").strip(),
            "归属状态": STATUS_VERIFIED,
        }
        material, missing = evidence_material_service.register(material_values)
        if missing:
            return None, f"补齐配图缺少字段：{'、'.join(missing)}", 422
        material, _ = evidence_material_service.confirm(material["id"], payload.get("层位注明"))

        # 同节其余历史待核图若一并确认，可在此一并复核；此处仅刷新凭单。
        return self._refresh_voucher(application_id, f"补齐配图并确认归属（{material['材料编号']}）")

    def confirm_pending_figure(self, material_id: int, layer_note: str | None,
                               note: str) -> tuple[dict[str, Any] | None, str, int]:
        """确认既有待核配图归属后，找到引用它的原申请并接续刷新凭单。"""
        material, message = evidence_material_service.confirm(material_id, layer_note)
        if material is None:
            return None, message, 404
        application = next(
            (a for a in store.rows(MODULE)
             if str(a.get("报告编号", "")) == material["报告编号"]
             and str(a.get("报告章节", "")) == material["报告章节"]
             and str(a.get("所属遗址", "")) == material["所属遗址"]),
            None,
        )
        if application is None:
            return None, "配图已确认，但没有引用该节的取证申请需要接续", 404
        return self._refresh_voucher(application["id"], note or f"待核配图 {material['材料编号']} 归属确认")

    def _refresh_voucher(self, application_id: int, note: str) -> tuple[dict[str, Any] | None, str, int]:
        with store.edit(MODULE):
            application = store.find(MODULE, application_id)
            materials = evidence_material_service.scope_materials(
                application["报告编号"], application["报告章节"], application["所属遗址"],
            )
            verified = [m for m in materials if m.get("归属状态") == STATUS_VERIFIED]
            pending = [m for m in materials if m.get("归属状态") == STATUS_PENDING]

            new_voucher_no = f"{VOUCHER_PREFIX}-{date.today().year}-{len(application['凭单历史']) + 1:04d}"
            application["凭单编号"] = new_voucher_no
            application["已取证材料"] = [self._material_ref(m) for m in verified]
            application["待核材料"] = [self._material_ref(m) for m in pending]
            application["获准使用范围"] = self._granted_scope(verified)
            application["待补证据"] = [self._pending_note(m) for m in pending]
            application["等待原因"] = self._waiting_reason(pending)
            # 已挂起的申请在补证后回到部分/全节取证，接续申请号不变。
            application["status"] = STATE_COMPLETE if not pending else STATE_PARTIAL
            application["pending"] = bool(pending)
            application["abnormal"] = False
            application["凭单历史"].append({
                "凭单编号": new_voucher_no,
                "时间": str(date.today()),
                "事项": note,
                "获准使用范围": application["获准使用范围"],
                "待补证据": application["待补证据"],
                "等待原因": application["等待原因"],
            })
            return application, f"凭单已按最新证据重新核定（原申请号 {application['申请号']} 接续有效）", 200

    # ---- 论文标记发表 ----
    def mark_publication(self, paper_id: int, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, str, int]:
        """论文标记发表接口：按章节取证凭单审定本次引用实际获准使用的范围。"""
        paper = store.find("academic_paper", paper_id)
        if paper is None:
            return None, f"论文档案 {paper_id} 不存在", 404
        application_no = str(payload.get("申请号", "") or "").strip()
        application = self.find_by_application_no(application_no)
        if application is None:
            return None, f"申请号 {application_no} 不存在，无法标记发表", 404
        if str(application.get("论文编号", "")) != str(payload.get("论文编号") or paper.get("论文编号", "")):
            return None, "凭单不属于该论文，禁止借用他人取证凭单", 400

        include_figure = bool(payload.get("含配图", False))
        cited_codes = {str(c).strip() for c in payload.get("引用材料编号", []) if str(c).strip()}

        materials = evidence_material_service.scope_materials(
            application["报告编号"], application["报告章节"], application["所属遗址"],
        )
        by_code = {m["材料编号"]: m for m in materials}

        # 邻遗址/别节材料一律拒绝：引用编号必须落在凭单所属章节范围内。
        unknown = [c for c in cited_codes if c not in by_code]
        if unknown:
            return None, f"材料 {'、'.join(unknown)} 不属于凭单章节，邻遗址同名小节和图件不能混入", 400

        cited = [by_code[c] for c in cited_codes] if cited_codes else list(materials)
        cited_pending = [m for m in cited if m.get("归属状态") == STATUS_PENDING]
        cited_verified = [m for m in cited if m.get("归属状态") == STATUS_VERIFIED]
        cited_texts = [m for m in cited if m.get("材料类型") == KIND_TEXT]
        text_verified = [m for m in cited_texts if m.get("归属状态") == STATUS_VERIFIED]
        # 该节（凭单层面）是否仍存在待核证据，决定“全节”能否整体获准。
        section_pending = [m for m in materials if m.get("归属状态") == STATUS_PENDING]

        if include_figure or cited_pending:
            # 材料引用了存疑配图：存疑配图不能当作已取证材料，整节挂起。
            decision = DECISION_SUSPENDED
            approved_scope = (
                "挂起：无可用实测正文，存疑配图不得使用"
                if not text_verified else
                "挂起：含待核配图，存疑配图不得作为已取证材料，全节暂停引用"
            )
        elif not section_pending and cited_verified:
            # 本材料只引已取证内容，且该节已无任何待核证据：全节获准。
            decision = DECISION_FULL
            approved_scope = f"全节已取证材料：{'、'.join(m['材料编号'] for m in cited_verified)}"
        else:
            # 只引实测文字、文字已取证：文字继续，配图（本节仍待核）留待补证。
            decision = DECISION_TEXT_ONLY
            approved_scope = (
                f"仅实测正文：{'、'.join(m['材料编号'] for m in text_verified)}；"
                "待核配图不在本次获准范围"
            )

        suspended = decision == DECISION_SUSPENDED
        if suspended:
            # 挂起只标记到本次发表审定，凭单本身仍可在补证后凭原申请号接续。
            application["abnormal"] = True
            application["等待原因"] = (
                application.get("等待原因")
                or "论文引用了待核配图，全节挂起，待图件归属确认后凭原申请号接续"
            )

        record = self._save_publication(
            paper, application, payload, decision, approved_scope,
            cited_verified, cited_pending, suspended,
        )
        message = self._publication_message(decision, application)
        return record, message, 200

    def _save_publication(self, paper, application, payload, decision, approved_scope,
                          cited_verified, cited_pending, suspended) -> dict[str, Any]:
        with store.edit(PUBLICATION_MODULE):
            rows = store.rows(PUBLICATION_MODULE)
            seq = len(rows) + 1
            record = {
                "id": max((int(r.get("id", 0)) for r in rows), default=0) + 1,
                "发表记录号": f"{PAPER_RECORD_PREFIX}-{date.today().year}-{seq:04d}",
                "论文id": paper["id"],
                "论文编号": str(payload.get("论文编号") or paper.get("论文编号", "")),
                "论文标题": paper.get("论文标题", ""),
                "原申请号": application["申请号"],
                "凭单编号": application["凭单编号"],
                "报告编号": application["报告编号"],
                "报告章节": application["报告章节"],
                "所属遗址": application["所属遗址"],
                "含配图": bool(payload.get("含配图", False)),
                "关联实测正文": [self._material_ref(m) for m in cited_verified
                                if m.get("材料类型") == KIND_TEXT],
                "关联待核配图": [self._material_ref(m) for m in cited_pending],
                "关联已取证配图": [self._material_ref(m) for m in cited_verified
                                if m.get("材料类型") == KIND_FIGURE],
                "原稿编号": str(payload.get("原稿编号", "") or "").strip(),
                "审定结论": decision,
                "实际获准使用范围": approved_scope,
                "接续申请号": application["申请号"],
                "status": "已挂起" if suspended else "已发表",
                "pending": suspended,
                "abnormal": suspended,
            }
            rows.append(record)

        if not suspended:
            # 论文状态推进到已发表；挂起的不推进，等待补证后接续。
            # 论文模块必须在自己的写事务里更新，否则 store 不会持久化别的模块。
            with store.edit("academic_paper"):
                target = store.find("academic_paper", paper["id"])
                if target is not None and target.get("status") != "已引用":
                    target["status"] = "已发表"
                    target["pending"] = False
        return record

    def resume_publication(self, publication_id: int) -> tuple[dict[str, Any] | None, str, int]:
        """图件归属确认后，用原申请号接续被挂起的发表审定。"""
        record = store.find(PUBLICATION_MODULE, publication_id)
        if record is None:
            return None, f"发表记录 {publication_id} 不存在", 404
        application = self.find_by_application_no(record["原申请号"])
        if application is None:
            return None, f"原申请号 {record['原申请号']} 已无法查到", 404

        materials = evidence_material_service.scope_materials(
            application["报告编号"], application["报告章节"], application["所属遗址"],
        )
        pending = [m for m in materials if m.get("归属状态") == STATUS_PENDING]
        if pending:
            return None, (
                "该节仍有待核配图 "
                + "、".join(m["材料编号"] for m in pending)
                + "，尚不能接续发表，请先补齐图件并确认归属"
            ), 400

        with store.edit(PUBLICATION_MODULE):
            verified = [m for m in materials if m.get("归属状态") == STATUS_VERIFIED]
            decision = DECISION_FULL
            record["审定结论"] = decision
            record["实际获准使用范围"] = (
                f"全节已取证材料：{'、'.join(m['材料编号'] for m in verified)}"
            )
            record["关联已取证配图"] = [self._material_ref(m) for m in verified
                                    if m.get("材料类型") == KIND_FIGURE]
            record["关联待核配图"] = []
            record["status"] = "已发表"
            record["pending"] = False
            record["abnormal"] = False
            record["接续申请号"] = application["申请号"]
        return record, f"已凭原申请号 {application['申请号']} 接续审定，结论：{decision}", 200

    def list_publications(self, *, application_no: str | None = None) -> list[dict[str, Any]]:
        rows = list(store.rows(PUBLICATION_MODULE))
        if application_no:
            rows = [r for r in rows if str(r.get("原申请号", "")) == application_no]
        return rows

    # ---- 拼装辅助 ----
    @staticmethod
    def _material_ref(material: dict[str, Any]) -> dict[str, Any]:
        return {
            "材料编号": material.get("材料编号"),
            "材料类型": material.get("材料类型"),
            "材料名称": material.get("材料名称"),
            "归属状态": material.get("归属状态"),
            "层位注明": material.get("层位注明", ""),
        }

    @staticmethod
    def _granted_scope(verified: list[dict[str, Any]]) -> str:
        if not verified:
            return "无（该节当前没有已取证材料）"
        first = verified[0]
        prefix = f"仅限 {first['报告编号']} {first['报告章节']}（遗址 {first['所属遗址']}）"
        texts = [m["材料编号"] for m in verified if m.get("材料类型") == KIND_TEXT]
        figures = [m["材料编号"] for m in verified if m.get("材料类型") == KIND_FIGURE]
        parts = []
        if texts:
            parts.append(f"实测正文（{'、'.join(texts)}）")
        if figures:
            parts.append(f"配图（{'、'.join(figures)}）")
        return prefix + "：" + "；".join(parts)

    @staticmethod
    def _pending_note(material: dict[str, Any]) -> str:
        return (
            f"{material.get('材料编号')}（{material.get('材料类型', '')}，"
            f"层位注明：{material.get('层位注明', '') or '未填写'}）归属待核，不能作为已取证材料"
        )

    @staticmethod
    def _waiting_reason(pending: list[dict[str, Any]]) -> str:
        if not pending:
            return ""
        return "待核配图 " + "、".join(m["材料编号"] for m in pending) + " 层位注明有误，归属确认后凭原申请号接续"

    @staticmethod
    def _publication_message(decision: str, application: dict[str, Any]) -> str:
        if decision == DECISION_TEXT_ONLY:
            return (
                f"只准实测文字继续引用，配图挂起；原申请号 {application['申请号']} 保留，"
                "补齐图件后可凭该申请号接续"
            )
        if decision == DECISION_SUSPENDED:
            return f"存疑配图不能作为已取证材料，全节挂起；原申请号 {application['申请号']} 保留待接续"
        return f"全节获准发表，实际获准范围已存档；原申请号 {application['申请号']}"


evidence_application_service = EvidenceApplicationService()
