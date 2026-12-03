"""章节取证端到端场景验证（PAPER-72 / FIEL-0812 第三节），走真实 HTTP 接口。

覆盖：申请取证 -> 凭单 -> 报错配图 -> 含图/纯文字两份论文材料发表对照
-> 挂起与只准文字 -> 邻遗址隔离 -> 补证后凭原申请号接续。
用标准库 urllib 调用，不引入额外依赖。
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("EVIDENCE_BASE", "http://127.0.0.1:8000")

# 独立临时库由启动服务的进程通过 WORKBENCH_DB 注入；这里只读后端进程写入的数据。
PASS = []


def call(method: str, path: str, body: dict | None = None):
    # 路径中的中文查询参数需按 UTF-8 百分号编码。
    if "?" in path:
        head, query = path.split("?", 1)
        path = head + "?" + urllib.parse.quote(query, safe="=&")
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def check(name: str, condition: bool, detail: str = "") -> None:
    assert condition, f"[失败] {name} {detail}"
    PASS.append(name)
    print(f"  ✓ {name}")


# 通过接口取种子数据，不直接读进程内 store。
def find_row(module: str, key: str, value: str) -> dict:
    _, page = call("GET", f"/api/{module}?size=200")
    return next(r for r in page["items"] if r.get(key) == value)


print("== 0. 种子数据 ==")
status, health = call("GET", "/api/health")
check("健康检查与21个模块", health["modules"] == 21)
report = find_row("field_report", "报告编号", "FIEL-0812")
check("FIEL-0812 第三节存在", report["报告章节"] == "第三节-地层与遗迹"
      and report["所属遗址"] == "SITE-0019")
paper = find_row("academic_paper", "论文编号", "PAPER-72")
check("PAPER-72 已登记", paper["研究遗址"] == "SITE-0019")

print("== 1. PAPER-72 申请 FIEL-0812 第三节取证 ==")
status, r = call("POST", "/api/evidence/applications", {
    "报告编号": "FIEL-0812",
    "报告章节": "第三节-地层与遗迹",
    "所属遗址": "SITE-0019",
    "论文编号": "PAPER-72",
    "申请人": "论文作者A",
})
check("申请返回成功", status == 200 and r["ok"], str(r))
app1 = r["entry"]
app_no = app1["申请号"]
check("拿到申请号且接续号等于自身", app1["接续申请号"] == app_no and app_no.startswith("EAPP-"))
check("初始凭单含已取证实测正文 EVID-0001",
      any(m["材料编号"] == "EVID-0001" for m in app1["已取证材料"]))
check("凭单写明可使用章节范围", "FIEL-0812" in app1["获准使用范围"]
      and "第三节" in app1["获准使用范围"] and "SITE-0019" in app1["获准使用范围"])
check("初始无待补证据，状态全节取证", app1["status"] == "全节取证" and app1["待补证据"] == [])
voucher1 = app1["凭单编号"]

print("== 2. 申请后编辑补报层位有误配图 ==")
status, r = call("POST", f"/api/evidence/applications/{app1['id']}/bad-figure", {
    "材料名称": "第三节地层剖面图（编辑补报）",
    "层位注明": "误注为第5层（实际第3层）",
    "登记人": "编辑B",
    "报错原因": "层位注明有误，图的归属尚未确认",
})
check("报错接口成功", status == 200 and r["ok"], str(r))
app2 = r["entry"]
bad_fig = app2["待核材料"][0]
check("申请号保持不变（可接续）", app2["申请号"] == app_no)
check("凭单已换发且编号变化", app2["凭单编号"] != voucher1)
check("存疑配图进入待核材料而非已取证",
      any(m["材料编号"] == bad_fig["材料编号"] for m in app2["待核材料"])
      and all(m["材料编号"] != bad_fig["材料编号"] for m in app2["已取证材料"]))
check("状态变为部分取证", app2["status"] == "部分取证")
check("凭单写明仍待补齐的证据", any(bad_fig["材料编号"] in n for n in app2["待补证据"]))
check("记录等待原因", bad_fig["材料编号"] in app2["等待原因"])
check("凭单历史保留首版凭单", len(app2["凭单历史"]) == 2
      and app2["凭单历史"][0]["凭单编号"] == voucher1)
status, mats = call("GET", "/api/evidence/materials?报告编号=FIEL-0812&报告章节=第三节-地层与遗迹")
bad_row = next(m for m in mats["items"] if m["材料编号"] == bad_fig["材料编号"])
check("材料库中该图为待核归属且标记异常",
      bad_row["归属状态"] == "待核归属" and bad_row["abnormal"] is True)

print("== 3. 邻遗址同名小节隔离 ==")
status, r = call("POST", "/api/evidence/applications", {
    "报告编号": "FIEL-0812",
    "报告章节": "第三节-地层与遗迹",
    "所属遗址": "SITE-0020",
    "论文编号": "PAPER-72",
    "申请人": "论文作者A",
})
check("跨遗址申请被拒绝", status == 400 and "遗址" in r["detail"])
status, r = call("POST", "/api/evidence/applications", {
    "报告编号": "FIEL-0812",
    "报告章节": "第九节-不存在",
    "所属遗址": "SITE-0019",
    "论文编号": "PAPER-72",
    "申请人": "论文作者A",
})
check("章节不存在被拒绝", status == 400 and "不含章节" in r["detail"])
status, r = call("POST", "/api/evidence/applications", {
    "报告编号": "FIEL-9999",
    "报告章节": "第三节-地层与遗迹",
    "所属遗址": "SITE-0019",
    "论文编号": "PAPER-72",
    "申请人": "论文作者A",
})
check("报告不存在返回404", status == 404)

print("== 4. 论文材料A：含存疑配图办发表 ==")
status, r = call("POST", f"/api/evidence/papers/{paper['id']}/mark-publication", {
    "申请号": app_no,
    "论文编号": "PAPER-72",
    "含配图": True,
    "引用材料编号": ["EVID-0001", bad_fig["材料编号"]],
    "原稿编号": "MS-A-001",
})
check("含图材料审定成功返回", status == 200 and r["ok"], str(r))
pub_a = r["entry"]
check("材料A结论=全节挂起", pub_a["审定结论"] == "全节挂起")
check("材料A发表记录状态已挂起", pub_a["status"] == "已挂起" and pub_a["pending"] is True)
check("关联待核配图且不当作已取证",
      any(m["材料编号"] == bad_fig["材料编号"] for m in pub_a["关联待核配图"])
      and not any(m["材料编号"] == bad_fig["材料编号"] for m in pub_a["关联已取证配图"]))
check("关联实测正文 EVID-0001",
      any(m["材料编号"] == "EVID-0001" for m in pub_a["关联实测正文"]))
check("原稿编号已存档", pub_a["原稿编号"] == "MS-A-001")
check("记录原申请号可接续", pub_a["接续申请号"] == app_no and pub_a["原申请号"] == app_no)

print("== 5. 邻遗址图件混入被拦截 ==")
status, r = call("POST", f"/api/evidence/papers/{paper['id']}/mark-publication", {
    "申请号": app_no,
    "论文编号": "PAPER-72",
    "含配图": True,
    "引用材料编号": ["EVID-0003"],
    "原稿编号": "MS-X-001",
})
check("引用邻遗址配图被拒绝", status == 400 and "不属于凭单章节" in r["detail"])

print("== 6. 论文材料B：只引实测文字办发表 ==")
status, r = call("POST", f"/api/evidence/papers/{paper['id']}/mark-publication", {
    "申请号": app_no,
    "论文编号": "PAPER-72",
    "含配图": False,
    "引用材料编号": ["EVID-0001"],
    "原稿编号": "MS-B-001",
})
check("纯文字材料审定成功", status == 200 and r["ok"], str(r))
pub_b = r["entry"]
check("材料B结论=只准文字继续", pub_b["审定结论"] == "只准文字继续")
check("材料B可发表、未挂起", pub_b["status"] == "已发表" and pub_b["pending"] is False)
check("材料B获准范围只含实测正文",
      "EVID-0001" in pub_b["实际获准使用范围"]
      and bad_fig["材料编号"] not in pub_b["实际获准使用范围"])
paper_after = find_row("academic_paper", "论文编号", "PAPER-72")
check("PAPER-72 论文状态推进为已发表", paper_after["status"] == "已发表")

print("== 7. 原申请可查、凭单与等待原因留痕 ==")
status, app_now = call("GET", f"/api/evidence/applications/{app1['id']}")
check("原申请仍可查到", app_now["申请号"] == app_no)
check("两版凭单均留痕", len(app_now["凭单历史"]) >= 2)
check("历史凭单含当时等待原因", any(h.get("等待原因") for h in app_now["凭单历史"]))
status, pubs_page = call("GET", f"/api/evidence/publications?申请号={app_no}")
pubs = pubs_page["items"]
check("两份发表记录都挂在原申请号下",
      {p["发表记录号"] for p in pubs} == {pub_a["发表记录号"], pub_b["发表记录号"]})

print("== 8. 未补证时接续挂起记录被拒绝 ==")
status, r = call("POST", f"/api/evidence/publications/{pub_a['id']}/resume")
check("有待核图时不能接续", status == 400 and "待核配图" in r["detail"])

print("== 9. 补齐图件：确认存疑配图归属 ==")
bad_id = bad_row["id"]
status, r = call("POST", f"/api/evidence/materials/{bad_id}/confirm", {
    "层位注明": "更正为第3层下开口",
    "备注": "归属确认为 FIEL-0812 第三节配图",
})
check("归属确认成功并刷新原申请凭单", status == 200 and r["ok"], str(r))
app3 = r["entry"]
check("接续的仍是原申请号", app3["申请号"] == app_no)
check("待核清空、状态回到全节取证", app3["status"] == "全节取证" and app3["待核材料"] == [])
check("配图转为已取证材料",
      any(m["材料编号"] == bad_fig["材料编号"] for m in app3["已取证材料"]))
check("新版凭单再次留痕", len(app3["凭单历史"]) == 3)

print("== 10. 再登记一张补齐配图（supplement 路径） ==")
status, r = call("POST", f"/api/evidence/applications/{app1['id']}/supplement", {
    "材料名称": "第三节遗迹平面图（补齐）",
    "层位注明": "第3层下开口",
    "登记人": "绘图员R",
})
check("补齐配图接口成功", status == 200 and r["ok"], str(r))
app4 = r["entry"]
check("补图后仍为全节取证、申请号不变", app4["status"] == "全节取证" and app4["申请号"] == app_no)

print("== 11. 凭原申请号接续被挂起的发表 ==")
status, r = call("POST", f"/api/evidence/publications/{pub_a['id']}/resume")
check("接续审定成功", status == 200 and r["ok"], str(r))
pub_a2 = r["entry"]
check("接续结论=全节获准", pub_a2["审定结论"] == "全节获准")
check("接续后记录转为已发表", pub_a2["status"] == "已发表" and pub_a2["pending"] is False)
check("接续申请号仍是原号", pub_a2["接续申请号"] == app_no)
check("待核配图列表已清空", pub_a2["关联待核配图"] == [])

print("== 12. 凭单全过程可追溯 ==")
status, apps_page = call("GET", "/api/evidence/applications?论文编号=PAPER-72")
final_app = next(a for a in apps_page["items"] if a["申请号"] == app_no)
check("全部4次凭单核验留痕", len(final_app["凭单历史"]) == 4)
check("最早凭单编号仍可查", final_app["凭单历史"][0]["凭单编号"] == voucher1)
check("最终获准范围覆盖正文与配图",
      "实测正文" in final_app["获准使用范围"] and "配图" in final_app["获准使用范围"])

print(f"\n全部 {len(PASS)} 项检查通过 ✅")
