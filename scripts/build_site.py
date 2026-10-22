# -*- coding: utf-8 -*-
"""우아산후조리원 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py"""
import sys, json, re, shutil, time, collections, statistics
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *

DATA = json.loads((ROOT / "data" / "centers.json").read_text(encoding="utf-8"))
ASOF = "2023년 12월 31일"
FULL = {"서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시", "인천": "인천광역시", "광주": "광주광역시", "대전": "대전광역시", "울산": "울산광역시", "세종": "세종특별자치시", "경기": "경기도", "강원": "강원특별자치도", "충북": "충청북도", "충남": "충청남도",
        "전북": "전북특별자치도", "전남": "전라남도", "경북": "경상북도", "경남": "경상남도", "제주": "제주특별자치도"}

def table(heads, rows, num=()):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i in num else "", h) for i, h in enumerate(heads))
    body = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i in num else "", v) for i, v in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, body)

def chips(items): return '<div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (u, esc(t)) for t, u in items)
def sl(s): return re.sub(r"[^0-9A-Za-z가-힣]+", "-", s).strip("-") or "x"
def pr(x): return ("%s만원" % "{:,}".format(x)) if x else "-"

used = set()
for d in DATA:
    d["op"] = "공공(지자체)" if d["op"] == "지자체" else "민간"
    d["full"] = FULL.get(d["sido"], d["sido"])
    s = sl(d["name"]); base = s; n = 2
    while (d["sido"], d["sg"], s) in used: s = "%s-%d" % (base, n); n += 1
    used.add((d["sido"], d["sg"], s)); d["slug"] = s
    d["path"] = "/place/%s/%s/%s/" % (d["sido"], d["sg"], s)
SIDOS = [s for s in FULL if any(d["sido"] == s for d in DATA)]
BY_SG = collections.defaultdict(list); BY_SIDO = collections.defaultdict(list)
for d in DATA: BY_SG[(d["sido"], d["sg"])].append(d); BY_SIDO[d["sido"]].append(d)
GEN = [d["gen"] for d in DATA if d["gen"]]; MED = int(statistics.median(GEN)); AVG = sum(GEN) // len(GEN)
SPEC = [d["spec"] for d in DATA if d["spec"]]; SMED = int(statistics.median(SPEC))
def avg(lst, k): v = [d[k] for d in lst if d[k]]; return (sum(v) // len(v)) if v else None
SIDO_AVG = {s: avg(BY_SIDO[s], "gen") for s in SIDOS}

NOTE = ("요금은 보건복지부 공공데이터(%s 기준)의 값이며 이용기간 14일 기준으로 같은 등급 내 가장 높은 금액입니다(단위 만원). 현재 요금은 물가·프로모션에 따라 달라질 수 있으니 반드시 산후조리원에 직접 확인하세요." % ASOF)
H = ["산후조리원", "지역", "일반실(14일)", "특실(14일)", "운영"]
def rows_for(lst):
    return [['<a href="%s">%s</a>' % (d["path"], esc(d["name"])), esc(d["sido"] + " " + d["sg"]), pr(d["gen"]), pr(d["spec"]), d["op"]] for d in lst]

# ───────────────────────── 산후조리원 ─────────────────────────
def page_place(d):
    sgl = BY_SG[(d["sido"], d["sg"])]; sg_avg = avg(sgl, "gen") if len([x for x in sgl if x["gen"]]) >= 3 else None
    sido_avg = SIDO_AVG[d["sido"]]
    rank_nat = (sorted([x for x in DATA if x["gen"]], key=lambda x: (x["gen"], x["name"])).index(d) + 1) if d["gen"] else None
    diff = ((d["gen"] - sido_avg) / sido_avg * 100) if d["gen"] and sido_avg else None
    day = round(d["gen"] / 14, 1) if d["gen"] else None
    parts = []
    if d["gen"]: parts.append(f"일반실 <b>{pr(d['gen'])}</b>(하루 환산 약 {day}만원)")
    if d["spec"]: parts.append(f"특실 <b>{pr(d['spec'])}</b>")
    lead = (f"<p class=\"lead\"><b>{esc(d['name'])}</b>은(는) {esc(d['full'])} {esc(d['sg'])}에 있는 {d['op']} 산후조리원입니다. 공공데이터({ASOF} 기준) 이용요금은 {', '.join(parts) if parts else '공개되지 않았습니다'}(14일 이용 기준)입니다. "
            f"{('전국 일반실 중앙값 %s 대비 %s%s원 %s 수준입니다.' % (pr(MED), '', '', '높은' if d['gen'] > MED else '낮은')) if False else ''}"
            f"{('전국 일반실 중앙값(' + pr(MED) + ')보다 ' + ('높고' if d['gen'] > MED else '낮고' if d['gen'] < MED else '같고') + ' ' + d['full'] + ' 평균(' + pr(sido_avg) + ')보다 ' + ('%d%% 비싼' % round(diff) if diff > 0 else '%d%% 저렴한' % round(-diff) if diff < 0 else '비슷한') + ' 편입니다.') if d['gen'] and sido_avg else ''} 전화는 <b>{esc(d['tel'])}</b>입니다.</p>")
    rows = [["산후조리원", esc(d["name"])], ["지역", esc(d["full"] + " " + d["sg"])], ["주소", esc(d["addr"])], ["전화", '<a href="tel:%s">%s</a>' % (re.sub(r"[^0-9]", "", d["tel"]), esc(d["tel"]))], ["운영 주체", d["op"]], ["일반실(14일)", pr(d["gen"])], ["특실(14일)", pr(d["spec"])]]
    if d["gen"]: rows += [["하루 환산(일반실)", "약 %s만원" % day], ["전국 일반실 가격 순위", "%d위 / %d곳 (낮은 순)" % (rank_nat, len(GEN))]]
    t1 = table(["항목", "내용"], rows)
    cmp_rows = [["이 산후조리원", pr(d["gen"]), pr(d["spec"])], ["%s 평균" % d["sg"] if sg_avg else "-", pr(sg_avg), pr(avg(sgl, "spec")) if sg_avg else "-"], ["%s 평균" % d["full"], pr(sido_avg), pr(avg(BY_SIDO[d["sido"]], "spec"))], ["전국 중앙값", pr(MED), pr(SMED)]]
    t2 = table(["비교", "일반실(14일)", "특실(14일)"], [r for r in cmp_rows if r[0] != "-"], (1, 2))
    near = sorted([x for x in sgl if x is not d], key=lambda x: x["gen"] or 9999)[:8]
    nb = ('<h2 class="group-title">📍 %s의 다른 산후조리원</h2>' % esc(d["sg"]) + table(H, rows_for(near))) if near else ""
    body = f"""
<div class="page-head"><h1>{esc(d['name'])} — {esc(d['sg'])} 산후조리원 이용요금 {pr(d['gen']) if d['gen'] else ''}</h1><p>{esc(d['full'])} {esc(d['sg'])} · {d['op']} · {ASOF} 기준</p></div>
{lead}
{ad()}
<h2 class="group-title">📋 기본 정보</h2>
{t1}
<h2 class="group-title">💰 요금 비교</h2>
{t2}
{nb}
<p class="note">{NOTE}</p>
{chips([(d["sg"] + " 산후조리원", "/region/%s/%s/" % (d["sido"], d["sg"])), (d["full"] + " 산후조리원", "/region/%s/" % d["sido"]), ("이용요금 순위", "/rank/"), ("산후조리원 고르는 법", "/guide/")])}
"""
    faq = [(f"{d['name']} 이용요금은 얼마인가요?", f"공공데이터({ASOF} 기준) 일반실 {pr(d['gen'])}, 특실 {pr(d['spec'])}(14일 이용 기준, 같은 등급 내 최고 금액)입니다. 현재 요금은 직접 확인하세요."), (f"{d['name']} 전화번호는?", d["tel"]), ("산후조리원 요금은 기간이 어떻게 되나요?", "공공데이터는 이용기간 14일(2주) 기준 금액입니다.")]
    write(d["path"], layout(d["path"], f"{d['name']} — {d['sg']} 산후조리원 이용요금·전화 ({ASOF[:5]} 기준)", f"{d['name']}({d['full']} {d['sg']}) 일반실 {pr(d['gen'])}·특실 {pr(d['spec'])}(14일 기준), 전화 {d['tel']}. 지역·전국 평균과 요금 비교.", body, faq,
          [("홈", "/"), ("지역별", "/region/"), (d["full"], "/region/%s/" % d["sido"]), (d["sg"], "/region/%s/%s/" % (d["sido"], d["sg"])), (d["name"], d["path"])]), "0.5")

# ───────────────────────── 지역 ─────────────────────────
def page_sg(sido, sg):
    lst = sorted(BY_SG[(sido, sg)], key=lambda x: (x["gen"] or 9999, x["name"])); path = "/region/%s/%s/" % (sido, sg)
    a = avg(lst, "gen")
    body = f"""
<div class="page-head"><h1>{FULL[sido]} {esc(sg)} 산후조리원 {len(lst)}곳 — 이용요금 비교</h1><p>일반실 요금 낮은 순 · {ASOF} 기준</p></div>
<p class="lead"><b>{FULL[sido]} {esc(sg)}</b>에는 산후조리원 {len(lst)}곳이 있으며 일반실(14일) 평균 요금은 {pr(a)}입니다(전국 중앙값 {pr(MED)}). 산후조리원 이름을 누르면 전화번호와 전국·지역 평균 대비 요금을 볼 수 있습니다.</p>
{ad()}
{table(H, rows_for(lst))}
<p class="note">{NOTE}</p>
{chips([(FULL[sido], "/region/%s/" % sido), ("이용요금 순위", "/rank/"), ("산후조리원 고르는 법", "/guide/")])}
"""
    faq = [(f"{sg}에는 산후조리원이 몇 곳 있나요?", f"공공데이터({ASOF} 기준) {len(lst)}곳이 등록되어 있습니다."), (f"{sg} 산후조리원 평균 요금은?", f"일반실 평균 {pr(a)}(14일 기준)입니다.")]
    write(path, layout(path, f"{FULL[sido]} {sg} 산후조리원 {len(lst)}곳 — 이용요금·전화번호 비교", f"{FULL[sido]} {sg} 산후조리원 {len(lst)}곳의 일반실·특실 요금과 전화번호. 일반실 평균 {pr(a)}(14일, {ASOF[:5]} 기준).", body, faq, [("홈", "/"), ("지역별", "/region/"), (FULL[sido], "/region/%s/" % sido), (sg, path)]), "0.7")

def page_sido(sido):
    lst = BY_SIDO[sido]; sgs = collections.Counter(d["sg"] for d in lst); path = "/region/%s/" % sido
    cheap = sorted([d for d in lst if d["gen"]], key=lambda x: x["gen"])[:10]
    body = f"""
<div class="page-head"><h1>{FULL[sido]} 산후조리원 {len(lst)}곳 — 시군구별 이용요금</h1><p>일반실 평균 {pr(SIDO_AVG[sido])} · {ASOF} 기준</p></div>
<p class="lead"><b>{FULL[sido]}</b>에는 산후조리원 {len(lst)}곳이 등록되어 있고 일반실(14일) 평균 요금은 {pr(SIDO_AVG[sido])}입니다(전국 중앙값 {pr(MED)}). 시군구를 눌러 지역별로 비교해 보세요.</p>
{ad()}
<h2 class="group-title">📍 시군구별</h2>
{chips([("%s %d곳" % (sg, c), "/region/%s/%s/" % (sido, sg)) for sg, c in sorted(sgs.items())])}
<h2 class="group-title">💰 일반실 요금이 낮은 곳 TOP 10</h2>
{table(H, rows_for(cheap))}
<p class="note">{NOTE}</p>
{chips([("이용요금 순위", "/rank/"), ("지역별", "/region/")])}
"""
    faq = [(f"{FULL[sido]} 산후조리원은 몇 곳인가요?", f"공공데이터 기준 {len(lst)}곳입니다."), (f"{FULL[sido]} 산후조리원 평균 요금은?", f"일반실 평균 {pr(SIDO_AVG[sido])}(14일 기준)입니다.")]
    write(path, layout(path, f"{FULL[sido]} 산후조리원 {len(lst)}곳 — 시군구별 이용요금·전화번호", f"{FULL[sido]} 산후조리원 {len(lst)}곳을 시군구별로 정리. 일반실 평균 {pr(SIDO_AVG[sido])}(14일 기준), 요금 낮은 순 TOP 10.", body, faq, [("홈", "/"), ("지역별", "/region/"), (FULL[sido], path)]), "0.8")

def hub_region():
    rows = [['<a href="/region/%s/">%s</a>' % (s, FULL[s]), len(BY_SIDO[s]), pr(SIDO_AVG[s])] for s in SIDOS]
    body = f"""
<div class="page-head"><h1>지역별 산후조리원 — 전국 {len(DATA)}곳 이용요금 비교</h1><p>{ASOF} 기준 보건복지부 공공데이터</p></div>
<p class="lead">전국 산후조리원 {len(DATA)}곳을 시도·시군구별로 정리했습니다. 지역을 누르면 산후조리원 전화번호와 일반실·특실 요금(14일 기준)을 비교할 수 있습니다. 전국 일반실 중앙값은 {pr(MED)}입니다.</p>
{ad()}
{table(['시도', '산후조리원', '일반실 평균(14일)'], rows, (1, 2))}
<p class="note">{NOTE}</p>
{chips([("이용요금 순위", "/rank/"), ("공공 산후조리원", "/public/"), ("고르는 법", "/guide/")])}
"""
    faq = [("전국에 산후조리원은 몇 곳인가요?", f"공공데이터({ASOF} 기준) {len(DATA)}곳이 등록되어 있습니다. 이후 개폐업은 반영되지 않았습니다."), ("산후조리원 평균 요금은?", f"일반실 중앙값 {pr(MED)}, 평균 {pr(AVG)}(14일 기준)입니다.")]
    write("/region/", layout("/region/", "지역별 산후조리원 — 전국 시도·시군구 이용요금 비교", f"전국 산후조리원 {len(DATA)}곳을 시도·시군구별로 정리. 일반실 평균 {pr(AVG)}, 전화번호와 요금 비교.", body, faq, [("홈", "/"), ("지역별", "/region/")], coupang=True), "0.9")

# ───────────────────────── 순위·가격대·공공 ─────────────────────────
def page_rank():
    g = sorted([d for d in DATA if d["gen"]], key=lambda x: (x["gen"], x["name"])); s = sorted([d for d in DATA if d["spec"]], key=lambda x: (-x["spec"], x["name"]))
    body = f"""
<div class="page-head"><h1>산후조리원 이용요금 순위 — 저렴한 곳·고가 특실 TOP 30</h1><p>14일 기준 · {ASOF}</p></div>
<p class="lead">공공데이터에서 일반실 요금이 낮은 산후조리원과 특실 요금이 높은 산후조리원을 정리했습니다. 일반실 최저 요금은 {pr(g[0]['gen'])}({esc(g[0]['name'])}), 특실 최고 요금은 {pr(s[0]['spec'])}({esc(s[0]['name'])})입니다. 전국 일반실 중앙값은 {pr(MED)}입니다.</p>
{ad()}
<h2 class="group-title">💰 일반실 요금이 낮은 곳 TOP 30</h2>
{table(H, rows_for(g[:30]))}
<h2 class="group-title">👑 특실 요금이 높은 곳 TOP 30</h2>
{table(H, rows_for(s[:30]))}
<p class="note">{NOTE} 요금이 낮거나 높다고 서비스 품질이 결정되는 것은 아닙니다.</p>
{chips([("가격대별", "/price/"), ("지역별", "/region/"), ("공공 산후조리원", "/public/")])}
"""
    faq = [("가장 저렴한 산후조리원은?", f"공공데이터 기준 일반실 {pr(g[0]['gen'])}인 {g[0]['name']}({g[0]['full']} {g[0]['sg']})입니다."), ("특실 요금이 가장 높은 곳은?", f"{s[0]['name']}으로 {pr(s[0]['spec'])}(14일 기준)입니다.")]
    write("/rank/", layout("/rank/", "산후조리원 이용요금 순위 — 저렴한 곳·고가 특실 TOP 30", f"산후조리원 일반실 요금 낮은 순, 특실 요금 높은 순 TOP 30. 최저 {pr(g[0]['gen'])}, 최고 {pr(s[0]['spec'])}(14일 기준).", body, faq, [("홈", "/"), ("순위", "/rank/")], coupang=True), "0.9")

BANDS = [("200만원-미만", 0, 200, "200만원 미만"), ("200만원대", 200, 300, "200만원대"), ("300만원대", 300, 400, "300만원대"), ("400만원대", 400, 500, "400만원대"), ("500만원-이상", 500, 99999, "500만원 이상")]
def page_band(slug, lo, hi, label):
    lst = sorted([d for d in DATA if d["gen"] and lo <= d["gen"] < hi], key=lambda x: (x["gen"], x["name"])); path = "/price/%s/" % slug
    sg = collections.Counter(d["full"] for d in lst)
    body = f"""
<div class="page-head"><h1>일반실 {label} 산후조리원 {len(lst)}곳</h1><p>14일 기준 · {ASOF}</p></div>
<p class="lead">일반실 요금(14일 기준)이 <b>{label}</b>인 산후조리원은 공공데이터에 {len(lst)}곳이 있습니다. 지역별로는 {', '.join('%s %d곳' % (k, v) for k, v in sg.most_common(4))} 순으로 많습니다. 산후조리원을 누르면 전화번호와 지역 평균과의 비교를 볼 수 있습니다.</p>
{ad()}
{table(H, rows_for(lst[:300]))}
<p class="note">{NOTE}{' 상위 300곳만 표시했습니다.' if len(lst) > 300 else ''}</p>
{chips([("가격대별", "/price/"), ("지역별", "/region/"), ("이용요금 순위", "/rank/")])}
"""
    faq = [(f"일반실 {label} 산후조리원은 몇 곳인가요?", f"공공데이터({ASOF} 기준) {len(lst)}곳입니다."), ("산후조리원 요금 기준은?", "공공데이터는 이용기간 14일 기준으로 같은 등급 내 가장 높은 금액을 적은 값입니다.")]
    write(path, layout(path, f"일반실 {label} 산후조리원 {len(lst)}곳 — 지역·전화번호", f"일반실 이용요금 {label}(14일 기준) 산후조리원 {len(lst)}곳 목록. 지역별 분포와 전화번호.", body, faq, [("홈", "/"), ("가격대별", "/price/"), (label, path)]), "0.7")

def hub_price():
    rows = [['<a href="/price/%s/">%s</a>' % (s, lb), len([d for d in DATA if d["gen"] and lo <= d["gen"] < hi])] for s, lo, hi, lb in BANDS]
    body = f"""
<div class="page-head"><h1>산후조리원 가격대별 — 일반실 200만원대~500만원 이상</h1><p>14일 기준 · {ASOF}</p></div>
<p class="lead">산후조리원을 일반실 요금대별로 나눴습니다. 전국 일반실 중앙값은 {pr(MED)}입니다. 가격대를 눌러 해당 산후조리원 목록과 지역 분포를 확인하세요.</p>
{ad()}
{table(['가격대(일반실 14일)', '산후조리원 수'], rows, (1,))}
<p class="note">{NOTE}</p>
{chips([("이용요금 순위", "/rank/"), ("지역별", "/region/")])}
"""
    write("/price/", layout("/price/", "산후조리원 가격대별 — 일반실 200만원대·300만원대·400만원대", f"산후조리원을 일반실 요금대(200만원 미만~500만원 이상)별로 분류. 전국 중앙값 {pr(MED)}(14일 기준).", body, [("산후조리원 요금은 보통 얼마인가요?", f"공공데이터 기준 일반실 중앙값 {pr(MED)}(14일)입니다. 지역·시설에 따라 큰 차이가 있습니다.")], [("홈", "/"), ("가격대별", "/price/")], coupang=True), "0.9")

def page_public():
    lst = sorted([d for d in DATA if d["op"].startswith("공공")], key=lambda x: (x["sido"], x["sg"], x["name"]))
    a = avg(lst, "gen")
    body = f"""
<div class="page-head"><h1>공공 산후조리원 {len(lst)}곳 — 지자체 운영 이용요금</h1><p>평균 일반실 {pr(a)} · {ASOF} 기준</p></div>
<p class="lead">공공 산후조리원은 지방자치단체가 운영하거나 지원하는 산후조리원으로 민간보다 이용요금이 낮은 편입니다. 공공데이터에 등록된 곳은 {len(lst)}곳이며 일반실 평균은 {pr(a)}(14일 기준)으로 전국 민간 포함 중앙값({pr(MED)})보다 낮습니다. 이용 자격(거주지 등)과 대기 여부는 시설별로 다르니 직접 확인하세요.</p>
{ad()}
{table(H, rows_for(lst))}
<p class="note">{NOTE} 이용 대상·자격은 지자체별로 다릅니다.</p>
{chips([("이용요금 순위", "/rank/"), ("지역별", "/region/"), ("고르는 법", "/guide/")])}
"""
    faq = [("공공 산후조리원이란?", "지방자치단체가 운영하거나 지원하는 산후조리원입니다."), ("공공 산후조리원은 누구나 이용할 수 있나요?", "대부분 해당 지역 거주 산모를 우선하며 자격과 대기 상황은 시설별로 다릅니다.")]
    write("/public/", layout("/public/", f"공공 산후조리원 {len(lst)}곳 — 지자체 운영 이용요금·전화번호", f"지자체가 운영하는 공공 산후조리원 {len(lst)}곳 목록. 일반실 평균 {pr(a)}(14일 기준)과 전화번호.", body, faq, [("홈", "/"), ("공공 산후조리원", "/public/")], coupang=True), "0.8")

def page_guide():
    items = [("가격과 포함 서비스를 함께 비교", "요금에 마사지·신생아 케어·식사 등이 어디까지 포함되는지 확인합니다. 같은 일반실이라도 포함 서비스가 다릅니다."), ("위생·감염관리 확인", "신생아실 감염관리 방법, 산모·아기 건강 관리 인력(간호사·간호조무사) 배치를 물어봅니다."),
             ("계약 조건·환불 규정 확인", "계약금, 중도 퇴실 시 환불 규정, 예약 변경 조건을 계약서로 확인합니다."), ("지자체 지원·바우처 확인", "거주 지자체의 산후조리 지원금이나 바우처 대상인지 보건소·행정복지센터에서 확인합니다."),
             ("직접 방문·상담", "가능하면 직접 방문해 시설과 분위기를 보고 상담받습니다. 온라인 후기는 참고만 합니다.")]
    body = f"""
<div class="page-head"><h1>산후조리원 고르는 법 — 체크리스트</h1><p>요금·위생·계약·지원금</p></div>
<p class="lead">산후조리원을 고를 때 확인하면 좋은 항목을 정리했습니다. 이 사이트는 공공데이터의 요금 정보를 보여 주며 의료·법률 조언은 제공하지 않습니다.</p>
{ad()}
{''.join('<h2 class="group-title">%d. %s</h2><p class="lead">%s</p>' % (i + 1, t, d) for i, (t, d) in enumerate(items))}
<p class="note">{NOTE}</p>
{chips([("지역별 산후조리원", "/region/"), ("이용요금 순위", "/rank/"), ("공공 산후조리원", "/public/")])}
"""
    faq = [("산후조리원은 언제 예약하나요?", "임신 중기부터 예약을 시작하는 경우가 많고 인기 시설은 대기가 길 수 있어 미리 문의하는 것이 좋습니다."), ("요금에 포함되지 않는 비용은?", "시설마다 마사지·신생아 용품·추가 식사 등 별도 비용이 있을 수 있어 계약 전 확인하세요.")]
    write("/guide/", layout("/guide/", "산후조리원 고르는 법 — 요금·위생·계약·지원금 체크리스트", "산후조리원을 고를 때 확인할 요금 포함 서비스, 위생·감염관리, 계약·환불 규정, 지자체 지원금 체크리스트.", body, faq, [("홈", "/"), ("고르는 법", "/guide/")]), "0.8")

def page_home():
    body = f"""
<div class="hero"><h1>🍼 전국 산후조리원 {len(DATA)}곳 — 이용요금·전화번호</h1><p>일반실·특실 요금(14일 기준)을 지역별로 비교하세요.</p></div>
{ad()}
<div class="card-grid">
<a class="card" href="/region/"><b>📍 지역별</b><span>시도·시군구 산후조리원</span></a>
<a class="card" href="/rank/"><b>💰 이용요금 순위</b><span>저렴한 곳·고가 특실</span></a>
<a class="card" href="/price/"><b>🏷️ 가격대별</b><span>200만원대~500만원 이상</span></a>
<a class="card" href="/public/"><b>🏛️ 공공 산후조리원</b><span>지자체 운영</span></a>
<a class="card" href="/guide/"><b>📖 고르는 법</b><span>체크리스트</span></a>
</div>
<p class="lead">우아산후조리원은 보건복지부 공공데이터({ASOF} 기준)로 전국 산후조리원 {len(DATA)}곳의 전화번호와 일반실·특실 요금(14일 기준)을 정리한 사이트입니다. 전국 일반실 중앙값은 {pr(MED)}, 특실 중앙값은 {pr(SMED)}입니다. 자료 기준일이 오래되어 현재 요금과 다를 수 있으니 이용 전 산후조리원에 직접 확인하세요. 자세한 기준은 <a href="/about/">데이터 설명</a>을 참고하세요.</p>
"""
    faq = [("산후조리원 요금 정보는 최신인가요?", f"보건복지부 공공데이터 {ASOF} 기준 값입니다. 현재 요금과 다를 수 있어 직접 확인이 필요합니다."), ("요금은 며칠 기준인가요?", "이용기간 14일(2주) 기준이며 같은 등급 내 가장 높은 금액입니다.")]
    write("/", layout("/", f"우아산후조리원 — 전국 산후조리원 {len(DATA)}곳 이용요금·전화번호 비교", f"전국 산후조리원 {len(DATA)}곳의 일반실·특실 요금(14일 기준)과 전화번호를 지역별로 비교하세요. 일반실 중앙값 {pr(MED)}({ASOF[:5]} 기준).", body, faq), "1.0")

def page_about():
    body = f"""
<div class="page-head"><h1>데이터 설명</h1><p>정보의 출처와 한계</p></div>
<h2 class="group-title">📚 출처</h2><p class="lead">보건복지부 ‘전국 산후조리원 현황’(공공데이터포털 15004303, {ASOF} 기준) {len(DATA)}건을 사용했습니다. 시도, 시군구, 산후조리원 이름, 주소, 전화번호, 운영 주체(민간·지자체), 일반실·특실 금액(단위 만원)을 반영했습니다. 금액은 이용기간 14일 기준으로 같은 등급 내 가장 높은 금액이며 일반실·특실이 없는 곳은 비어 있습니다.</p>
<h2 class="group-title">⚠️ 한계</h2><p class="lead">자료 기준일이 {ASOF}로 이후의 개업·폐업·요금 인상은 반영되지 않습니다. 이 사이트는 요금을 비교하는 참고 자료일 뿐 의료적 상담이나 시설 평가를 제공하지 않습니다. 이용 전 반드시 산후조리원에 직접 요금과 운영 여부를 확인하세요.</p>
<h2 class="group-title">📬 문의·정정</h2><p class="lead">오류 제보는 <a href="mailto:ingmaster83@gmail.com">ingmaster83@gmail.com</a> 으로 보내 주세요.</p>
"""
    write("/about/", layout("/about/", "데이터 설명 — 출처와 한계", "우아산후조리원 데이터 출처(보건복지부 전국 산후조리원 현황)와 한계를 공개합니다.", body, None, [("홈", "/"), ("데이터 설명", "/about/")]), "0.5")

def page_privacy():
    body = """
<div class="page-head"><h1>개인정보처리방침</h1></div>
<p class="lead">우아산후조리원(wooasanhu.wooahouse.com, 이하 “서비스”)은 회원가입·로그인을 요구하지 않으며 이용자의 개인정보를 직접 수집하지 않습니다.</p>
<h3>자동 수집 정보</h3><p class="lead">서비스 개선을 위해 Google Analytics로 방문자 수·페이지뷰 등 익명 통계를 수집하며, Google AdSense와 쿠팡 파트너스는 맞춤 광고를 위해 쿠키를 사용할 수 있습니다. 쿠키는 브라우저 설정에서 비활성화할 수 있습니다. (<a href="https://policies.google.com/privacy">Google 개인정보처리방침</a>, <a href="https://policies.google.com/technologies/ads">Google 광고 정책</a>)</p>
<h3>쿠팡 파트너스</h3><p class="lead">일부 페이지에는 쿠팡 파트너스 활동의 일환으로 광고가 포함되어 있으며 이에 따른 수수료를 제공받을 수 있습니다.</p>
<h3>문의</h3><p class="lead"><a href="mailto:ingmaster83@gmail.com">ingmaster83@gmail.com</a></p>
<p class="note">최종 수정일: 2026년 10월 22일</p>
"""
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "우아산후조리원 개인정보처리방침", body, None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), sitemap=False)

def make_og():
    f = ROOT / "assets" / "og-image.png"
    if f.exists(): return
    try: from PIL import Image, ImageDraw, ImageFont
    except Exception: return
    im = Image.new("RGB", (1200, 630), (219, 39, 119)); dr = ImageDraw.Draw(im)
    def font(sz):
        for n in ("malgunbd.ttf", "malgun.ttf", "NanumGothicBold.ttf"):
            try: return ImageFont.truetype(n, sz)
            except Exception: pass
        return ImageFont.load_default()
    dr.rounded_rectangle((90, 90, 1110, 540), 40, fill=(255, 255, 255))
    dr.text((150, 150), "우아산후조리원", font=font(100), fill=(157, 23, 77))
    dr.text((150, 300), "전국 산후조리원 이용요금", font=font(54), fill=(31, 41, 55))
    dr.text((150, 380), "지역별 요금 · 전화번호 비교", font=font(54), fill=(31, 41, 55))
    dr.text((150, 470), "wooasanhu.wooahouse.com", font=font(34), fill=(107, 114, 128))
    im.save(f)

def main():
    t0 = time.time(); make_og()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for nf in ROOT.glob("naver*.html"): shutil.copy(nf, OUT / nf.name)
    for d in DATA: page_place(d)
    for (s, g_) in sorted(BY_SG): page_sg(s, g_)
    for s in SIDOS: page_sido(s)
    hub_region(); page_rank()
    for b in BANDS: page_band(*b)
    hub_price(); page_public(); page_guide(); page_home(); page_about(); page_privacy()
    today = time.strftime("%Y-%m-%d")
    urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr_) for p, pr_ in WRITTEN)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text("wooasanhu.wooahouse.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    nf = layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><div class="chips"><a class="chip" href="/">홈</a><a class="chip" href="/region/">지역별 산후조리원</a></div>', None, None, noindex=True)
    (OUT / "404.html").write_text(nf, encoding="utf-8")
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")

if __name__ == "__main__":
    main()
