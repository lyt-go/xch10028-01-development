/** 章节取证接口：取证材料、申请/凭单、论文标记发表与接续。 */
import { request } from './client'

export type EvidenceMaterial = {
  id: number
  材料编号: string
  报告编号: string
  报告章节: string
  所属遗址: string
  材料类型: string
  材料名称: string
  层位注明: string
  归属状态: string
  登记人: string
  备注说明: string
  status: string
  pending: boolean
  abnormal: boolean
}

export type MaterialRef = {
  材料编号: string
  材料类型: string
  材料名称: string
  归属状态: string
  层位注明: string
}

export type VoucherHistoryItem = {
  凭单编号: string
  时间: string
  事项?: string
  获准使用范围: string
  待补证据: string[]
  等待原因: string
}

export type EvidenceApplication = {
  id: number
  申请号: string
  论文编号: string
  报告编号: string
  报告章节: string
  所属遗址: string
  申请人: string
  凭单编号: string
  已取证材料: MaterialRef[]
  待核材料: MaterialRef[]
  获准使用范围: string
  待补证据: string[]
  等待原因: string
  接续申请号: string
  status: string
  pending: boolean
  abnormal: boolean
  凭单历史: VoucherHistoryItem[]
}

export type PaperPublication = {
  id: number
  发表记录号: string
  论文id: number
  论文编号: string
  论文标题: string
  原申请号: string
  凭单编号: string
  报告编号: string
  报告章节: string
  所属遗址: string
  含配图: boolean
  关联实测正文: MaterialRef[]
  关联待核配图: MaterialRef[]
  关联已取证配图: MaterialRef[]
  原稿编号: string
  审定结论: string
  实际获准使用范围: string
  接续申请号: string
  status: string
  pending: boolean
  abnormal: boolean
}

type ListResponse<T> = { items: T[]; total: number }
type WriteResponse = { ok: boolean; message: string; entry?: any }

async function readJson<T>(response: Response): Promise<T> {
  const payload = await response.json()
  if (!response.ok) {
    throw new Error(payload?.detail ?? `接口返回 ${response.status}`)
  }
  return payload as T
}

export async function fetchMaterials(
  params: Record<string, string> = {},
): Promise<ListResponse<EvidenceMaterial>> {
  const query = new URLSearchParams(params).toString()
  const response = await request(`/api/evidence/materials?${query}`)
  return readJson(response)
}

export async function registerMaterial(values: Record<string, string>): Promise<WriteResponse> {
  const response = await request('/api/evidence/materials', {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return readJson(response)
}

export async function confirmFigure(
  materialId: number,
  body: { 层位注明?: string; 备注?: string },
): Promise<WriteResponse> {
  const response = await request(`/api/evidence/materials/${materialId}/confirm`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return readJson(response)
}

export async function fetchApplications(
  params: Record<string, string> = {},
): Promise<ListResponse<EvidenceApplication>> {
  const query = new URLSearchParams(params).toString()
  const response = await request(`/api/evidence/applications?${query}`)
  return readJson(response)
}

export async function applyEvidence(body: {
  报告编号: string
  报告章节: string
  所属遗址: string
  论文编号: string
  申请人: string
}): Promise<WriteResponse> {
  const response = await request('/api/evidence/applications', {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return readJson(response)
}

export async function reportBadFigure(
  applicationId: number,
  body: Record<string, string>,
): Promise<WriteResponse> {
  const response = await request(`/api/evidence/applications/${applicationId}/bad-figure`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return readJson(response)
}

export async function supplementFigure(
  applicationId: number,
  body: Record<string, string>,
): Promise<WriteResponse> {
  const response = await request(`/api/evidence/applications/${applicationId}/supplement`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return readJson(response)
}

export async function markPublication(
  paperId: number,
  body: {
    申请号: string
    论文编号?: string
    含配图: boolean
    引用材料编号: string[]
    原稿编号: string
  },
): Promise<WriteResponse> {
  const response = await request(`/api/evidence/papers/${paperId}/mark-publication`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return readJson(response)
}

export async function fetchPublications(
  params: Record<string, string> = {},
): Promise<ListResponse<PaperPublication>> {
  const query = new URLSearchParams(params).toString()
  const response = await request(`/api/evidence/publications?${query}`)
  return readJson(response)
}

export async function resumePublication(publicationId: number): Promise<WriteResponse> {
  const response = await request(`/api/evidence/publications/${publicationId}/resume`, {
    method: 'POST',
  })
  return readJson(response)
}
