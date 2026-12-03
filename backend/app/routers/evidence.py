"""章节取证专用路由：取证材料、取证申请/凭单、论文标记发表与接续。

不走通用资源动作路由，全部领域判断（范围隔离、存疑配图、凭单收窄、挂起接续）
都在 evidence_application / evidence_material 服务内完成。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.evidence_application import evidence_application_service
from app.services.evidence_material import evidence_material_service

router = APIRouter(prefix="/api/evidence", tags=["章节取证"])


class MaterialPayload(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)


class BadFigurePayload(BaseModel):
    材料名称: str = ""
    层位注明: str = ""
    登记人: str = ""
    报错原因: str = ""
    备注说明: str = ""


class SupplementPayload(BaseModel):
    材料名称: str = ""
    层位注明: str = ""
    登记人: str = ""
    备注说明: str = ""


class ApplyPayload(BaseModel):
    报告编号: str
    报告章节: str
    所属遗址: str
    论文编号: str
    申请人: str


class ConfirmFigurePayload(BaseModel):
    层位注明: str | None = None
    备注: str = ""


class PublicationPayload(BaseModel):
    申请号: str
    论文编号: str = ""
    含配图: bool = False
    引用材料编号: list[str] = Field(default_factory=list)
    原稿编号: str = ""


def _fail(message: str, status: int) -> HTTPException:
    return HTTPException(status_code=status, detail=message)


# ---- 取证材料库 ----


@router.get("/materials")
def list_materials(报告编号: str | None = None, 报告章节: str | None = None) -> dict[str, Any]:
    items = evidence_material_service.list_materials(report_code=报告编号, chapter=报告章节)
    return {"items": items, "total": len(items)}


@router.post("/materials")
def register_material(payload: MaterialPayload) -> dict[str, Any]:
    material, missing = evidence_material_service.register(payload.values)
    if missing:
        raise _fail(f"缺少必填字段或材料类型不合法：{'、'.join(missing)}", 422)
    return {"ok": True, "message": "取证材料已登记", "entry": material}


@router.post("/materials/{material_id}/confirm")
def confirm_figure(material_id: int, payload: ConfirmFigurePayload) -> dict[str, Any]:
    record, message, status = evidence_application_service.confirm_pending_figure(
        material_id, payload.层位注明, payload.备注,
    )
    if record is None:
        raise _fail(message, status)
    return {"ok": True, "message": message, "entry": record}


# ---- 取证申请与凭单 ----


@router.get("/applications")
def list_applications(论文编号: str | None = None, 报告编号: str | None = None) -> dict[str, Any]:
    items = evidence_application_service.list_applications(paper_code=论文编号, report_code=报告编号)
    return {"items": items, "total": len(items)}


@router.get("/applications/{application_id}")
def get_application(application_id: int) -> dict[str, Any]:
    entry = evidence_application_service.get(application_id)
    if entry is None:
        raise _fail(f"取证申请 {application_id} 不存在", 404)
    return entry


@router.post("/applications")
def apply_evidence(payload: ApplyPayload) -> dict[str, Any]:
    entry, errors, status = evidence_application_service.apply(payload.model_dump())
    if entry is None:
        raise _fail("；".join(errors), status)
    return {"ok": True, "message": f"章节取证凭单已开具，申请号 {entry['申请号']}", "entry": entry}


@router.post("/applications/{application_id}/bad-figure")
def report_bad_figure(application_id: int, payload: BadFigurePayload) -> dict[str, Any]:
    entry, message, status = evidence_application_service.report_bad_figure(
        application_id, payload.model_dump(),
    )
    if entry is None:
        raise _fail(message, status)
    return {"ok": True, "message": message, "entry": entry}


@router.post("/applications/{application_id}/supplement")
def supplement_figure(application_id: int, payload: SupplementPayload) -> dict[str, Any]:
    entry, message, status = evidence_application_service.supplement_figure(
        application_id, payload.model_dump(),
    )
    if entry is None:
        raise _fail(message, status)
    return {"ok": True, "message": message, "entry": entry}


# ---- 论文标记发表（按凭单审定） ----


@router.post("/papers/{paper_id}/mark-publication")
def mark_paper_publication(paper_id: int, payload: PublicationPayload) -> dict[str, Any]:
    record, message, status = evidence_application_service.mark_publication(
        paper_id, payload.model_dump(),
    )
    if record is None:
        raise _fail(message, status)
    return {"ok": True, "message": message, "entry": record}


@router.get("/publications")
def list_publications(申请号: str | None = None) -> dict[str, Any]:
    items = evidence_application_service.list_publications(application_no=申请号)
    return {"items": items, "total": len(items)}


@router.post("/publications/{publication_id}/resume")
def resume_publication(publication_id: int) -> dict[str, Any]:
    record, message, status = evidence_application_service.resume_publication(publication_id)
    if record is None:
        raise _fail(message, status)
    return {"ok": True, "message": message, "entry": record}
