<template>
  <section class="page evidence-page">
    <header class="page-head">
      <div>
        <h2>章节取证</h2>
        <p class="page-desc">
          论文作者引用田野报告章节前，先在此领取章节取证凭单。凭单写明可使用的章节范围与仍待补齐的证据；
          存疑配图只列待核，不能当作已取证材料，补证后凭原申请号接续。
        </p>
      </div>
      <div class="page-actions">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          class="btn"
          :class="{ primary: activeTab === tab.key }"
          type="button"
          @click="switchTab(tab.key)"
        >
          {{ tab.label }}
        </button>
      </div>
    </header>

    <p v-if="message" class="banner" :class="messageKind">{{ message }}</p>

    <!-- ============ 取证申请与凭单 ============ -->
    <template v-if="activeTab === 'applications'">
      <div class="stat-row">
        <article class="stat-card">
          <span class="stat-label">取证申请</span>
          <strong class="stat-value">{{ applications.length }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">部分取证（有待核图）</span>
          <strong class="stat-value">{{ countByStatus('部分取证') }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">全节取证</span>
          <strong class="stat-value">{{ countByStatus('全节取证') }}</strong>
        </article>
      </div>

      <form class="filter-bar" @submit.prevent="loadApplications">
        <label class="filter-item">
          <span>论文编号</span>
          <input v-model="appFilter.论文编号" placeholder="如 PAPER-72" />
        </label>
        <label class="filter-item">
          <span>报告编号</span>
          <input v-model="appFilter.报告编号" placeholder="如 FIEL-0812" />
        </label>
        <button class="btn" type="submit">查询申请</button>
        <button class="btn ghost" type="button" @click="resetAppFilter">重置</button>
        <button class="btn primary" type="button" data-testid="open-apply" @click="openApply">发起章节取证申请</button>
      </form>

      <div v-if="!applications.length" class="table-scroll empty-state">暂无取证申请，可发起章节取证申请</div>
      <article v-for="app in applications" :key="app.id" class="voucher-card" :data-status="app.status">
        <div class="voucher-head">
          <div>
            <strong class="voucher-no">{{ app.申请号 }}</strong>
            <span class="tag" :class="statusClass(app.status)">{{ app.status }}</span>
          </div>
          <div class="voucher-meta">
            <span>凭单：{{ app.凭单编号 }}</span>
            <span>{{ app.报告编号 }} · {{ app.报告章节 }}</span>
            <span>遗址 {{ app.所属遗址 }}</span>
            <span>论文 {{ app.论文编号 }}</span>
          </div>
        </div>

        <dl class="voucher-scope">
          <dt>获准使用范围</dt>
          <dd>{{ app.获准使用范围 }}</dd>
          <dt>仍待补齐的证据</dt>
          <dd>
            <span v-if="!app.待补证据.length" class="ok-text">无待补证据</span>
            <ul v-else class="pending-list">
              <li v-for="note in app.待补证据" :key="note" class="warn-text">{{ note }}</li>
            </ul>
          </dd>
          <dt v-if="app.等待原因">等待原因</dt>
          <dd v-if="app.等待原因" class="warn-text">{{ app.等待原因 }}（接续申请号：{{ app.接续申请号 }}）</dd>
        </dl>

        <div class="material-blocks">
          <div class="material-block">
            <h4>已取证材料（{{ app.已取证材料.length }}）</h4>
            <span v-for="m in app.已取证材料" :key="m.材料编号" class="chip verified">
              {{ m.材料编号 }} · {{ m.材料类型 }}
            </span>
          </div>
          <div class="material-block">
            <h4>待核材料（{{ app.待核材料.length }}）</h4>
            <span v-for="m in app.待核材料" :key="m.材料编号" class="chip pending">
              {{ m.材料编号 }} · {{ m.材料类型 }} · 归属待核
            </span>
          </div>
        </div>

        <details class="history">
          <summary>凭单核验留痕（{{ app.凭单历史.length }} 次，原申请号 {{ app.申请号 }} 长期可查）</summary>
          <ol class="history-list">
            <li v-for="h in app.凭单历史" :key="h.凭单编号">
              <strong>{{ h.凭单编号 }}</strong>
              <span class="muted">{{ h.时间 }}<template v-if="h.事项"> · {{ h.事项 }}</template></span>
              <p class="muted">范围：{{ h.获准使用范围 }}</p>
              <p v-if="h.等待原因" class="warn-text">等待：{{ h.等待原因 }}</p>
            </li>
          </ol>
        </details>

        <div class="card-actions">
          <button class="btn" type="button" @click="openBadFigure(app)">补报错图</button>
          <button class="btn" type="button" @click="openSupplement(app)">补齐配图</button>
          <button class="btn primary" type="button" @click="openPublication(app)">论文标记发表</button>
        </div>
      </article>
    </template>

    <!-- ============ 取证材料库 ============ -->
    <template v-else-if="activeTab === 'materials'">
      <form class="filter-bar" @submit.prevent="loadMaterials">
        <label class="filter-item">
          <span>报告编号</span>
          <input v-model="materialFilter.报告编号" placeholder="如 FIEL-0812" />
        </label>
        <label class="filter-item">
          <span>报告章节</span>
          <input v-model="materialFilter.报告章节" placeholder="如 第三节-地层与遗迹" />
        </label>
        <button class="btn" type="submit">查询材料</button>
        <button class="btn ghost" type="button" @click="resetMaterialFilter">重置</button>
        <button class="btn primary" type="button" data-testid="open-material" @click="openMaterial">登记取证材料</button>
      </form>

      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th>材料编号</th><th>报告编号</th><th>报告章节</th><th>所属遗址</th>
              <th>类型</th><th>材料名称</th><th>层位注明</th><th>归属状态</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in materials" :key="m.id" :data-status="m.归属状态">
              <td>{{ m.材料编号 }}</td>
              <td>{{ m.报告编号 }}</td>
              <td>{{ m.报告章节 }}</td>
              <td>{{ m.所属遗址 }}</td>
              <td>{{ m.材料类型 }}</td>
              <td>{{ m.材料名称 }}</td>
              <td>{{ m.层位注明 || '—' }}</td>
              <td><span class="tag" :class="statusClass(m.归属状态)">{{ m.归属状态 }}</span></td>
              <td>
                <button
                  v-if="m.归属状态 === '待核归属' && m.材料类型 === '配图'"
                  class="link" type="button" @click="openConfirm(m)"
                >确认归属</button>
                <span v-else class="muted">—</span>
              </td>
            </tr>
            <tr v-if="!materials.length">
              <td colspan="9" class="empty-state">暂无取证材料</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- ============ 论文标记发表记录 ============ -->
    <template v-else>
      <form class="filter-bar" @submit.prevent="loadPublications">
        <label class="filter-item">
          <span>原申请号</span>
          <input v-model="publicationFilter.申请号" placeholder="凭原申请号接续查询" />
        </label>
        <button class="btn" type="submit">查询发表记录</button>
        <button class="btn ghost" type="button" @click="resetPublicationFilter">重置</button>
      </form>

      <div v-if="!publications.length" class="table-scroll empty-state">暂无标记发表记录</div>
      <article v-for="p in publications" :key="p.id" class="voucher-card" :data-status="p.status">
        <div class="voucher-head">
          <div>
            <strong class="voucher-no">{{ p.发表记录号 }}</strong>
            <span class="tag" :class="statusClass(p.审定结论)">{{ p.审定结论 }}</span>
            <span class="tag" :class="p.status === '已挂起' ? 'tag-pending' : 'tag-complete'">{{ p.status }}</span>
          </div>
          <div class="voucher-meta">
            <span>论文 {{ p.论文编号 }}</span>
            <span>原申请号 {{ p.原申请号 }}</span>
            <span>凭单 {{ p.凭单编号 }}</span>
            <span>原稿 {{ p.原稿编号 || '—' }}</span>
          </div>
        </div>
        <dl class="voucher-scope">
          <dt>实际获准使用范围</dt>
          <dd>{{ p.实际获准使用范围 }}</dd>
        </dl>
        <div class="material-blocks">
          <div class="material-block">
            <h4>关联实测正文</h4>
            <span v-for="m in p.关联实测正文" :key="m.材料编号" class="chip verified">{{ m.材料编号 }}</span>
            <span v-if="!p.关联实测正文.length" class="muted">—</span>
          </div>
          <div class="material-block">
            <h4>关联待核配图</h4>
            <span v-for="m in p.关联待核配图" :key="m.材料编号" class="chip pending">{{ m.材料编号 }}（不得引用）</span>
            <span v-if="!p.关联待核配图.length" class="muted">—</span>
          </div>
          <div class="material-block">
            <h4>关联已取证配图</h4>
            <span v-for="m in p.关联已取证配图" :key="m.材料编号" class="chip verified">{{ m.材料编号 }}</span>
            <span v-if="!p.关联已取证配图.length" class="muted">—</span>
          </div>
        </div>
        <div class="card-actions">
          <button v-if="p.status === '已挂起'" class="btn primary" type="button" @click="resume(p)">
            凭原申请号接续审定
          </button>
          <span v-else class="muted">接续申请号：{{ p.接续申请号 }}</span>
        </div>
      </article>
    </template>

    <!-- ============ 弹窗：发起申请 ============ -->
    <div v-if="showApply" class="modal-backdrop" data-testid="apply-modal">
      <form class="modal" @submit.prevent="submitApply">
        <h3>发起章节取证申请</h3>
        <label v-for="f in applyFields" :key="f" class="create-field">
          <span>{{ f }}</span>
          <input v-model="applyForm[f]" :required="true" />
        </label>
        <p class="muted">系统按「报告编号 + 报告章节 + 所属遗址」严格圈定范围，邻遗址同名小节不会混入。</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="showApply = false">取消</button>
          <button class="btn primary" type="submit">领取取证凭单</button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：报错/补图 ============ -->
    <div v-if="figureModal" class="modal-backdrop">
      <form class="modal" @submit.prevent="submitFigure">
        <h3>{{ figureModal.mode === 'bad' ? '补报存疑配图（层位有误）' : '补齐配图并确认归属' }}</h3>
        <p class="muted">申请 {{ figureModal.app.申请号 }} · {{ figureModal.app.报告编号 }} {{ figureModal.app.报告章节 }}</p>
        <label class="create-field"><span>材料名称</span><input v-model="figureForm.材料名称" required /></label>
        <label class="create-field"><span>层位注明</span><input v-model="figureForm.层位注明" required /></label>
        <label class="create-field"><span>登记人</span><input v-model="figureForm.登记人" /></label>
        <label v-if="figureModal.mode === 'bad'" class="create-field">
          <span>报错原因</span><input v-model="figureForm.报错原因" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="figureModal = null">取消</button>
          <button class="btn primary" type="submit">{{ figureModal.mode === 'bad' ? '标记待核并收窄凭单' : '补齐并刷新凭单' }}</button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：确认配图归属 ============ -->
    <div v-if="confirmTarget" class="modal-backdrop">
      <form class="modal" @submit.prevent="submitConfirm">
        <h3>确认配图归属</h3>
        <p class="muted">{{ confirmTarget.材料编号 }} · {{ confirmTarget.材料名称 }}</p>
        <label class="create-field">
          <span>更正层位注明</span>
          <input v-model="confirmLayer" :placeholder="confirmTarget.层位注明 || '填写正确层位'" required />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="confirmTarget = null">取消</button>
          <button class="btn primary" type="submit">确认归属并接续原申请</button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：登记材料 ============ -->
    <div v-if="showMaterial" class="modal-backdrop">
      <form class="modal" @submit.prevent="submitMaterial">
        <h3>登记取证材料</h3>
        <label v-for="f in materialFields" :key="f" class="create-field">
          <span>{{ f }}</span>
          <input v-model="materialForm[f]" :required="['报告编号', '报告章节', '所属遗址', '材料类型', '材料名称'].includes(f)" />
        </label>
        <p class="muted">材料类型填「实测正文」或「配图」；配图存疑时归属状态填「待核归属」。</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="showMaterial = false">取消</button>
          <button class="btn primary" type="submit">登记</button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：论文标记发表 ============ -->
    <div v-if="publishTarget" class="modal-backdrop" data-testid="publish-modal">
      <form class="modal wide" @submit.prevent="submitPublication">
        <h3>论文标记发表（按凭单审定）</h3>
        <p class="muted">
          申请 {{ publishTarget.申请号 }} · 可使用范围：{{ publishTarget.获准使用范围 }}
        </p>
        <label class="create-field">
          <span>论文档案id（academic_paper 记录 id）</span>
          <input v-model="publishForm.论文id" required />
        </label>
        <label class="create-field"><span>论文编号</span><input v-model="publishForm.论文编号" required /></label>
        <label class="create-field"><span>原稿编号</span><input v-model="publishForm.原稿编号" required /></label>

        <fieldset class="cite-box">
          <legend>本次引用材料（仅限凭单章节范围）</legend>
          <label v-for="m in sectionMaterials" :key="m.材料编号" class="cite-item">
            <input type="checkbox" :value="m.材料编号" v-model="publishForm.引用材料编号" />
            <span>
              {{ m.材料编号 }} · {{ m.材料类型 }} · {{ m.材料名称 }}
              <b :class="m.归属状态 === '待核归属' ? 'warn-text' : 'ok-text'">（{{ m.归属状态 }}）</b>
            </span>
          </label>
          <p v-if="!sectionMaterials.length" class="muted">该节当前没有材料。</p>
        </fieldset>

        <label class="create-field checkbox">
          <input type="checkbox" v-model="publishForm.含配图" />
          <span>本份论文材料含配图（勾选后若引用存疑配图将全节挂起）</span>
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="publishTarget = null">取消</button>
          <button class="btn primary" type="submit">提交审定</button>
        </div>
      </form>
    </div>

    <footer class="page-foot">
      <span>章节取证凭单与发表审定均留存原申请号，补证后可接续查询。</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  applyEvidence,
  confirmFigure,
  fetchApplications,
  fetchMaterials,
  fetchPublications,
  markPublication,
  registerMaterial,
  reportBadFigure,
  resumePublication,
  supplementFigure,
} from '@/api/evidence'
import type { EvidenceApplication, EvidenceMaterial, PaperPublication } from '@/api/evidence'

type TabKey = 'applications' | 'materials' | 'publications'
const tabs = [
  { key: 'applications' as TabKey, label: '取证申请与凭单' },
  { key: 'materials' as TabKey, label: '取证材料库' },
  { key: 'publications' as TabKey, label: '论文标记发表' },
]
const activeTab = ref<TabKey>('applications')

const applications = ref<EvidenceApplication[]>([])
const materials = ref<EvidenceMaterial[]>([])
const publications = ref<PaperPublication[]>([])
const message = ref('')
const messageKind = ref('ok')

const appFilter = reactive({ 论文编号: '', 报告编号: '' })
const materialFilter = reactive({ 报告编号: '', 报告章节: '' })
const publicationFilter = reactive({ 申请号: '' })

function notify(text: string, ok = true) {
  message.value = text
  messageKind.value = ok ? 'ok' : 'err'
}

function statusClass(status: string): string {
  if (status === '全节取证' || status === '已取证' || status === '全节获准') return 'tag-complete'
  if (status === '部分取证' || status === '待核归属' || status === '只准文字继续') return 'tag-pending'
  if (status === '全节挂起') return 'tag-danger'
  return 'tag-muted'
}

function countByStatus(status: string): number {
  return applications.value.filter((a) => a.status === status).length
}

async function loadApplications() {
  try {
    const params = Object.fromEntries(Object.entries(appFilter).filter(([, v]) => v.trim()))
    applications.value = (await fetchApplications(params)).items
  } catch (error) {
    notify(error instanceof Error ? error.message : '取证申请读取失败', false)
  }
}

async function loadMaterials() {
  try {
    const params = Object.fromEntries(Object.entries(materialFilter).filter(([, v]) => v.trim()))
    materials.value = (await fetchMaterials(params)).items
  } catch (error) {
    notify(error instanceof Error ? error.message : '取证材料读取失败', false)
  }
}

async function loadPublications() {
  try {
    const params = Object.fromEntries(Object.entries(publicationFilter).filter(([, v]) => v.trim()))
    publications.value = (await fetchPublications(params)).items
  } catch (error) {
    notify(error instanceof Error ? error.message : '发表记录读取失败', false)
  }
}

function resetAppFilter() {
  appFilter.论文编号 = ''
  appFilter.报告编号 = ''
  void loadApplications()
}
function resetMaterialFilter() {
  materialFilter.报告编号 = ''
  materialFilter.报告章节 = ''
  void loadMaterials()
}
function resetPublicationFilter() {
  publicationFilter.申请号 = ''
  void loadPublications()
}

function switchTab(key: TabKey) {
  activeTab.value = key
  message.value = ''
  if (key === 'applications') void loadApplications()
  if (key === 'materials') void loadMaterials()
  if (key === 'publications') void loadPublications()
}

// ---- 发起申请 ----
const applyFields = ['报告编号', '报告章节', '所属遗址', '论文编号', '申请人']
const showApply = ref(false)
const applyForm = reactive<Record<string, string>>(Object.fromEntries(applyFields.map((f) => [f, ''])))
function openApply() {
  applyFields.forEach((f) => { applyForm[f] = '' })
  showApply.value = true
}
async function submitApply() {
  try {
    const result = await applyEvidence({
      报告编号: applyForm.报告编号,
      报告章节: applyForm.报告章节,
      所属遗址: applyForm.所属遗址,
      论文编号: applyForm.论文编号,
      申请人: applyForm.申请人,
    })
    showApply.value = false
    notify(result.message)
    await loadApplications()
  } catch (error) {
    notify(error instanceof Error ? error.message : '申请失败', false)
  }
}

// ---- 报错 / 补图 ----
const figureModal = ref<{ app: EvidenceApplication; mode: 'bad' | 'supplement' } | null>(null)
const figureForm = reactive<Record<string, string>>({ 材料名称: '', 层位注明: '', 登记人: '', 报错原因: '' })
function openBadFigure(app: EvidenceApplication) {
  Object.assign(figureForm, { 材料名称: '', 层位注明: '', 登记人: app.申请人, 报错原因: '层位注明有误，归属尚未确认' })
  figureModal.value = { app, mode: 'bad' }
}
function openSupplement(app: EvidenceApplication) {
  Object.assign(figureForm, { 材料名称: '', 层位注明: '', 登记人: app.申请人, 报错原因: '' })
  figureModal.value = { app, mode: 'supplement' }
}
async function submitFigure() {
  if (!figureModal.value) return
  const { app, mode } = figureModal.value
  try {
    const result = mode === 'bad'
      ? await reportBadFigure(app.id, { ...figureForm })
      : await supplementFigure(app.id, { ...figureForm })
    figureModal.value = null
    notify(result.message)
    await Promise.all([loadApplications(), loadMaterials(), loadPublications()])
  } catch (error) {
    notify(error instanceof Error ? error.message : '操作失败', false)
  }
}

// ---- 确认配图归属 ----
const confirmTarget = ref<EvidenceMaterial | null>(null)
const confirmLayer = ref('')
function openConfirm(material: EvidenceMaterial) {
  confirmTarget.value = material
  confirmLayer.value = material.层位注明
}
async function submitConfirm() {
  if (!confirmTarget.value) return
  try {
    const result = await confirmFigure(confirmTarget.value.id, {
      层位注明: confirmLayer.value,
      备注: '归属确认，接续原取证申请',
    })
    confirmTarget.value = null
    notify(result.message)
    await Promise.all([loadMaterials(), loadApplications(), loadPublications()])
  } catch (error) {
    notify(error instanceof Error ? error.message : '归属确认失败', false)
  }
}

// ---- 登记材料 ----
const materialFields = ['报告编号', '报告章节', '所属遗址', '材料类型', '材料名称', '层位注明', '归属状态', '登记人']
const showMaterial = ref(false)
const materialForm = reactive<Record<string, string>>(
  Object.fromEntries(materialFields.map((f) => [f, f === '归属状态' ? '已取证' : ''])),
)
function openMaterial() {
  materialFields.forEach((f) => { materialForm[f] = f === '归属状态' ? '已取证' : '' })
  showMaterial.value = true
}
async function submitMaterial() {
  try {
    const result = await registerMaterial({ ...materialForm })
    showMaterial.value = false
    notify(result.message)
    await loadMaterials()
  } catch (error) {
    notify(error instanceof Error ? error.message : '登记失败', false)
  }
}

// ---- 论文标记发表 ----
const publishTarget = ref<EvidenceApplication | null>(null)
const publishForm = reactive({
  论文id: '',
  论文编号: '',
  原稿编号: '',
  含配图: false,
  引用材料编号: [] as string[],
})
const sectionMaterials = computed<EvidenceMaterial[]>(() => {
  if (!publishTarget.value) return []
  const app = publishTarget.value
  return materials.value.filter(
    (m) => m.报告编号 === app.报告编号 && m.报告章节 === app.报告章节 && m.所属遗址 === app.所属遗址,
  )
})
async function openPublication(app: EvidenceApplication) {
  publishTarget.value = app
  Object.assign(publishForm, {
    论文id: '',
    论文编号: app.论文编号,
    原稿编号: '',
    含配图: false,
    引用材料编号: [],
  })
  await loadMaterials()
}
async function submitPublication() {
  if (!publishTarget.value) return
  try {
    const result = await markPublication(Number(publishForm.论文id), {
      申请号: publishTarget.value.申请号,
      论文编号: publishForm.论文编号,
      含配图: publishForm.含配图,
      引用材料编号: [...publishForm.引用材料编号],
      原稿编号: publishForm.原稿编号,
    })
    publishTarget.value = null
    notify(result.message)
    await Promise.all([loadPublications(), loadApplications()])
  } catch (error) {
    notify(error instanceof Error ? error.message : '标记发表失败', false)
  }
}

async function resume(p: PaperPublication) {
  try {
    const result = await resumePublication(p.id)
    notify(result.message)
    await Promise.all([loadPublications(), loadApplications(), loadMaterials()])
  } catch (error) {
    notify(error instanceof Error ? error.message : '接续失败', false)
  }
}

onMounted(() => {
  void loadApplications()
  void loadMaterials()
  void loadPublications()
})
</script>

<style scoped>
.evidence-page .page-actions { gap: 8px; flex-wrap: wrap; }
.banner { padding: 10px 14px; border-radius: 8px; font-size: 13px; margin: 8px 0; }
.banner.ok { background: #e6f4ea; color: #1e6b3a; border: 1px solid #b7dfc4; }
.banner.err { background: #fdecea; color: #b42318; border: 1px solid #f5c2c0; }

.voucher-card {
  background: #fff; border: 1px solid var(--border); border-left: 5px solid #708c70;
  border-radius: 10px; padding: 16px; margin-bottom: 14px;
}
.voucher-card[data-status="部分取证"], .voucher-card[data-status="已挂起"] { border-left-color: #d97706; }
.voucher-head { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.voucher-no { font-size: 16px; margin-right: 8px; }
.voucher-meta { display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; color: var(--muted); }
.voucher-scope { margin: 12px 0 0; display: grid; grid-template-columns: 130px 1fr; gap: 6px 12px; font-size: 13px; }
.voucher-scope dt { color: var(--muted); }
.voucher-scope dd { margin: 0; }
.pending-list { margin: 0; padding-left: 18px; }
.material-blocks { display: flex; gap: 18px; flex-wrap: wrap; margin-top: 12px; }
.material-block h4 { margin: 0 0 6px; font-size: 12px; color: var(--muted); }
.chip {
  display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 12px; margin: 0 6px 6px 0;
}
.chip.verified { background: #e6f4ea; color: #1e6b3a; border: 1px solid #b7dfc4; }
.chip.pending { background: #fff4e5; color: #b25b06; border: 1px solid #f3d3a8; }
.tag { padding: 2px 9px; border-radius: 999px; font-size: 12px; }
.tag-complete { background: #e6f4ea; color: #1e6b3a; }
.tag-pending { background: #fff4e5; color: #b25b06; }
.tag-danger { background: #fdecea; color: #b42318; }
.tag-muted { background: #eef1f0; color: var(--muted); }
.warn-text { color: #b25b06; }
.ok-text { color: #1e6b3a; }
.muted { color: var(--muted); font-size: 12px; }
.history { margin-top: 10px; font-size: 12px; }
.history-list { padding-left: 20px; }
.history-list li { margin-bottom: 8px; }
.card-actions { margin-top: 12px; display: flex; gap: 10px; flex-wrap: wrap; }
.cite-box { border: 1px solid var(--border); border-radius: 8px; padding: 10px 14px; margin-bottom: 12px; }
.cite-item { display: flex; gap: 8px; align-items: flex-start; font-size: 13px; margin-bottom: 6px; }
.checkbox { display: flex; flex-direction: row; gap: 8px; align-items: center; }
.modal.wide { width: min(720px, 100%); }
</style>
