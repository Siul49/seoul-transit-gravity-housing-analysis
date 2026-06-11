from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from string import Template


ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "outputs" / "web"
INDEX = WEB_DIR / "index.html"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def as_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def as_int(value: str | None) -> int:
    number = as_float(value)
    return int(number) if number is not None else 0


def fmt_int(value: int | float | None) -> str:
    if value is None:
        return "-"
    return f"{int(round(value)):,}"


def fmt_mb(value: int | float | None) -> str:
    if value is None:
        return "-"
    return f"{value / 1024 / 1024:,.1f}MB"


def fmt_num(value: str | int | float | None, digits: int = 1) -> str:
    number = as_float(str(value)) if value is not None else None
    if number is None:
        return "-"
    return f"{number:,.{digits}f}"


def fmt_pct(value: str | int | float | None, digits: int = 1) -> str:
    number = as_float(str(value)) if value is not None else None
    if number is None:
        return "미회복"
    return f"{number:,.{digits}f}%"


def rel(path: Path) -> str:
    return path.relative_to(WEB_DIR).as_posix() if path.is_relative_to(WEB_DIR) else Path("..", *path.relative_to(ROOT / "outputs").parts).as_posix()


def rel_root(path: Path) -> str:
    return Path("..", "..", *path.relative_to(ROOT).parts).as_posix()


def file_count_and_bytes(path: Path) -> tuple[int, int]:
    files = [p for p in path.rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def table_html(rows: list[dict[str, object]], columns: list[tuple[str, str]], limit: int | None = None) -> str:
    body_rows = rows[:limit] if limit else rows
    head = "".join(f"<th>{esc(label)}</th>" for _, label in columns)
    body = []
    for row in body_rows:
        tds = "".join(f"<td>{esc(row.get(key, '-'))}</td>" for key, _ in columns)
        body.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def top_rows(rows: list[dict[str, str]], limit: int = 12) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for idx, row in enumerate(rows[:limit], start=1):
        result.append(
            {
                "rank": idx,
                "display_name": row["display_name"],
                "kind": row["kind"],
                "scope": row["scope"],
                "final_score": fmt_num(row["final_score"], 1),
                "tx_count": fmt_int(as_int(row["total_tx_count"])),
                "monthly_tx": fmt_num(row["median_monthly_count"], 1),
                "growth": fmt_pct(row["cumulative_return_pct"], 1),
                "drawdown": fmt_pct(row["max_drawdown_pct"], 1),
                "recovery": fmt_num(row["recovery_months"], 0) if row.get("recovery_months") else "미회복",
                "stability": row["index_stability"],
            }
        )
    return result


def source_cards() -> list[dict[str, str]]:
    return [
        {
            "title": "아파트 매매 실거래가",
            "source": "국토교통부 실거래가공개시스템 / 공공데이터포털",
            "url": "https://rt.molit.go.kr/",
            "local": "data/raw/real_transaction/molit_apt_trade_*_*.csv",
            "used_for": "2015~2025년 서울·경기 후보지 거래량, ㎡당 가격, 월별 중앙값, 가격지수 계산",
            "audit": "collection_manifest.csv의 expected_trade_count와 non_empty_lines로 연도·권역별 수집 상태 확인",
        },
        {
            "title": "법정동·시군구 코드",
            "source": "국토교통부 실거래가공개시스템",
            "url": "https://rt.molit.go.kr/",
            "local": "data/raw/admin/molit_sido.json, data/raw/admin/molit_sgg_*.json",
            "used_for": "서울·경기 권역과 후보 시군구 단위 매칭 기준",
            "audit": "candidate_regions.csv의 sgg_code와 후보 지역명 검증에 사용",
        },
        {
            "title": "가격지수·방법론 참고",
            "source": "한국부동산원 R-ONE / 공공데이터포털",
            "url": "https://www.reb.or.kr/reb/cm/cntnts/cntntsView.do?cntntsId=1193&mi=10337&statId=S231520283",
            "local": "data/raw/price_index/*.html",
            "used_for": "실거래 기반 자체 가격지수의 해석 기준과 발표 문맥 보강",
            "audit": "원자료 자체 계산값과 공식 지수의 성격을 분리해 표현",
        },
        {
            "title": "도시철도 역사·좌표",
            "source": "레일포털 / 서울 열린데이터광장",
            "url": "https://data.kric.go.kr/rips/M_01_01/detail.do?id=32",
            "local": "data/raw/transport/*, data/processed/transport_station_line_counts.csv",
            "used_for": "교통 후보군의 대표역·노선 수와 transport_score 산출",
            "audit": "현재 노선과 예정 노선을 분리해 해석",
        },
        {
            "title": "교육서비스업 proxy",
            "source": "공공데이터포털·소상공인시장진흥공단",
            "url": "https://www.data.go.kr/data/15083033/fileData.do",
            "local": "data/raw/education/sbiz_store_20260331.zip, data/processed/education_service_counts_202603.csv",
            "used_for": "다음 모델링 단계의 교육환경 proxy 후보",
            "audit": "이번 EDA 순위에는 보조 맥락으로만 두고, 확장 모델에서 별도 투입 예정",
        },
    ]


def chart_catalog() -> list[dict[str, str]]:
    base = ROOT / "outputs" / "share_package" / "chart_images_readable"
    items = [
        ("데이터 건강", "거래량", "01_volume_median_monthly_count_readable.png", "후보별 월별 거래량 중앙값", "분석 가능한 후보와 주의 후보를 구분"),
        ("데이터 건강", "거래 안정성", "02_low_volume_rate_readable.png", "저거래월 비율", "월 거래량 부족이 가격지수 안정성에 미치는 위험 확인"),
        ("전처리 검증", "가격 분포", "03_price_distribution_range_readable.png", "㎡당 가격 분포 범위", "후보별 가격 수준과 분포 폭 확인"),
        ("전처리 검증", "이상치", "04_mean_median_gap_readable.png", "평균-중앙값 괴리율", "중앙값 기반 가격지수를 쓰는 근거"),
        ("가격 흐름", "서울", "05_price_index_seoul_readable.png", "서울 후보 월별 가격지수", "서울 상위·중위·하위 흐름 비교"),
        ("가격 흐름", "경기", "06_price_index_gyeonggi_readable.png", "경기 후보 월별 가격지수", "경기 상위·중위·하위 흐름 비교"),
        ("가격 흐름", "교통 후보", "07_price_index_transport_candidates_readable.png", "교통 우수 후보군 가격지수", "동 단위 교통 후보의 흐름과 변동성 확인"),
        ("성과", "상승력", "08_cumulative_return_readable.png", "누적 상승률", "기준월 대비 상승력 비교"),
        ("위험", "하락 방어", "09_max_drawdown_readable.png", "고점 대비 최대 하락률", "하락장 방어력 비교"),
        ("위험", "회복 속도", "10_recovery_months_readable.png", "회복 소요 기간", "하락 후 기존 고점 회복 여부와 속도 확인"),
        ("연동성", "상급지", "11_upper_correlation_heatmap_readable.png", "상급지 연동성 heatmap", "서울·경기 상위 기준지와 가격 흐름 유사성 확인"),
        ("점수화", "교통 후보", "12_transport_candidate_score_readable.png", "교통 후보 적합성 점수", "교통 후보 안에서 중간 기착지 가능성 비교"),
        ("점수화", "최종 순위", "13_final_route_ranking_readable.png", "상급지 이동 적합성 최종 순위", "7개 지표 평균으로 산출한 종합 결과"),
    ]
    return [
        {
            "stage": stage,
            "tag": tag,
            "file": rel(base / filename),
            "title": title,
            "why": why,
            "exists": str((base / filename).exists()).lower(),
        }
        for stage, tag, filename, title, why in items
    ]


def raw_group_rows() -> list[dict[str, object]]:
    rows = []
    for label, folder in [
        ("admin", ROOT / "data" / "raw" / "admin"),
        ("education", ROOT / "data" / "raw" / "education"),
        ("price_index", ROOT / "data" / "raw" / "price_index"),
        ("real_transaction", ROOT / "data" / "raw" / "real_transaction"),
        ("transport", ROOT / "data" / "raw" / "transport"),
    ]:
        count, size = file_count_and_bytes(folder)
        rows.append({"folder": f"data/raw/{label}", "files": count, "size": fmt_mb(size)})
    return rows


def build() -> None:
    manifest = read_csv(ROOT / "data" / "collection_manifest.csv")
    ranking = read_csv(ROOT / "outputs" / "eda" / "tables" / "final_route_ranking.csv")
    metrics = read_csv(ROOT / "outputs" / "eda" / "tables" / "eda_metrics_by_candidate.csv")
    candidates = read_csv(ROOT / "data" / "candidate_regions.csv")
    transport = read_csv(ROOT / "data" / "transport_candidates.csv")
    monthly = read_csv(ROOT / "outputs" / "eda" / "tables" / "monthly_price_index_candidates.csv")
    tx_counts = read_csv(ROOT / "outputs" / "eda" / "tables" / "transaction_count_by_candidate.csv")

    expected_total = sum(as_int(row.get("expected_trade_count")) for row in manifest)
    manifest_bytes = sum(as_int(row.get("bytes")) for row in manifest)
    scopes = sorted({row["scope"] for row in manifest})
    chart_items = chart_catalog()
    top = ranking[0]

    source_card_html = "\n".join(
        f"""
        <article class="source-item">
          <div>
            <span class="eyebrow">{esc(card["source"])}</span>
            <h3>{esc(card["title"])}</h3>
          </div>
          <p>{esc(card["used_for"])}</p>
          <dl>
            <dt>Local evidence</dt><dd><code>{esc(card["local"])}</code></dd>
            <dt>Audit note</dt><dd>{esc(card["audit"])}</dd>
          </dl>
          <a href="{esc(card["url"])}" target="_blank" rel="noreferrer">공식 출처 열기</a>
        </article>
        """
        for card in source_cards()
    )

    raw_table = table_html(raw_group_rows(), [("folder", "raw folder"), ("files", "files"), ("size", "size")])
    source_table = table_html(
        [
            {
                "scope": row["scope"],
                "year": row["year"],
                "file": Path(row["file"]).name,
                "bytes": fmt_mb(as_int(row["bytes"])),
                "expected_trade_count": fmt_int(as_int(row["expected_trade_count"])),
            }
            for row in manifest
        ],
        [
            ("scope", "권역"),
            ("year", "연도"),
            ("file", "원자료 파일"),
            ("bytes", "용량"),
            ("expected_trade_count", "공식 check count"),
        ],
        limit=8,
    )
    candidate_table = table_html(candidates, [("scope", "권역"), ("level", "계층"), ("region_name", "후보"), ("notes", "역할")])
    transport_table = table_html(transport, [("candidate_name", "후보"), ("representative_station", "대표역"), ("current_lines", "현재 노선"), ("future_or_expected_lines", "예정/기대 노선")])
    top_table = table_html(top_rows(ranking, 10), [("rank", "순위"), ("display_name", "후보"), ("kind", "유형"), ("final_score", "점수"), ("tx_count", "총거래"), ("growth", "누적상승"), ("drawdown", "최대하락"), ("recovery", "회복")])

    chart_contact_sheet = rel(ROOT / "outputs" / "share_package" / "chart_images_readable" / "00_readable_charts_contact_sheet.png")
    slide_contact_sheet = rel(ROOT / "outputs" / "share_package" / "final_slide_images" / "00_final_slide_contact_sheet.png")
    readability_note = "\n".join(read_text(ROOT / "outputs" / "share_package" / "chart_images_readable" / "CHART_READABILITY_CHECK.md").splitlines()[2:10])

    js_metrics = []
    for row in metrics:
        js_metrics.append(
            {
                "name": row["display_name"],
                "kind": row["kind"],
                "scope": row["scope"],
                "final_score": as_float(row["final_score"]),
                "scores": {
                    "진입 가능성": as_float(row["entry_score"]),
                    "상승력": as_float(row["growth_score"]),
                    "하락 방어": as_float(row["defense_score"]),
                    "회복 속도": as_float(row["recovery_score"]),
                    "상급지 연동": as_float(row["linkage_score"]),
                    "거래 안정": as_float(row["stability_score"]),
                    "교통": as_float(row["transport_score"]),
                },
                "facts": {
                    "총 거래": fmt_int(as_int(row["total_tx_count"])),
                    "월 거래 중앙값": fmt_num(row["median_monthly_count"], 1) + "건",
                    "최신 중앙값": fmt_num(row["median_price_latest"], 1) + "만원/㎡",
                    "누적 상승": fmt_pct(row["cumulative_return_pct"], 1),
                    "최대 하락": fmt_pct(row["max_drawdown_pct"], 1),
                    "회복 기간": fmt_num(row["recovery_months"], 0) + "개월" if row.get("recovery_months") else "미회복",
                    "상태": row["volume_judgement"] + " / " + row["index_stability"],
                },
            }
        )

    substitutions = {
        "generated_at": "2026-05-28",
        "raw_file_count": fmt_int(len([p for p in (ROOT / "data" / "raw").rglob("*") if p.is_file()])),
        "manifest_file_count": fmt_int(len(manifest)),
        "expected_total": fmt_int(expected_total),
        "manifest_size": fmt_mb(manifest_bytes),
        "scope_summary": " / ".join(scopes),
        "base_candidate_count": fmt_int(len(candidates)),
        "transport_candidate_count": fmt_int(len(transport)),
        "month_count": fmt_int(len({row["month"] for row in monthly})),
        "chart_count": fmt_int(len(chart_items)),
        "top_name": esc(top["display_name"]),
        "top_score": fmt_num(top["final_score"], 1),
        "source_card_html": source_card_html,
        "raw_table": raw_table,
        "source_table": source_table,
        "candidate_table": candidate_table,
        "transport_table": transport_table,
        "top_table": top_table,
        "chart_contact_sheet": chart_contact_sheet,
        "slide_contact_sheet": slide_contact_sheet,
        "readability_note": esc(readability_note).replace("\n", "<br>"),
        "ranking_json": json.dumps(js_metrics, ensure_ascii=False),
        "charts_json": json.dumps(chart_items, ensure_ascii=False),
        "tx_count": fmt_int(sum(as_int(row["tx_count"]) for row in tx_counts)),
        "data_log_link": rel_root(ROOT / "docs" / "data_collection_log.md"),
        "eda_plan_link": rel_root(ROOT / "03_EDA_수행_계획.md"),
        "script_link": rel_root(ROOT / "scripts" / "run_eda_report.py"),
        "report_link": rel(ROOT / "outputs" / "share_package" / "report" / "수도권_상급지_이동_루트_EDA_보고서.docx"),
        "ppt_link": rel(ROOT / "outputs" / "share_package" / "ppt" / "수도권_상급지_이동_루트_EDA_최종발표자료.pptx"),
    }

    WEB_DIR.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(HTML.safe_substitute(substitutions), encoding="utf-8")
    print(f"Wrote {INDEX}")


HTML = Template(
    r"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>수도권 상급지 이동 EDA 프로세스 트래커</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f5f7fa;
      --surface: #ffffff;
      --ink: #142033;
      --muted: #5d6878;
      --line: #d9e0ea;
      --teal: #0f766e;
      --blue: #2563eb;
      --amber: #c76b16;
      --rose: #be3455;
      --shadow: 0 12px 34px rgba(20, 32, 51, 0.08);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Malgun Gothic", "Apple SD Gothic Neo", system-ui, sans-serif;
      background: var(--bg);
      color: var(--ink);
      letter-spacing: 0;
    }

    a { color: var(--blue); text-decoration: none; }
    a:hover { text-decoration: underline; }
    code {
      font-family: Consolas, "SFMono-Regular", monospace;
      font-size: 0.92em;
      background: #eef3f8;
      border: 1px solid #d9e4ef;
      padding: 0.08rem 0.32rem;
      border-radius: 5px;
      word-break: break-word;
    }

    .shell {
      display: grid;
      grid-template-columns: 260px minmax(0, 1fr);
      min-height: 100vh;
    }

    .sidebar {
      position: sticky;
      top: 0;
      height: 100vh;
      overflow: auto;
      background: #121a28;
      color: #f4f7fb;
      padding: 24px 18px;
      border-right: 1px solid #263143;
    }

    .brand {
      font-size: 1rem;
      font-weight: 800;
      line-height: 1.45;
      margin-bottom: 20px;
    }

    .nav {
      display: grid;
      gap: 6px;
      margin: 18px 0 28px;
    }

    .nav a {
      color: #dce6f4;
      padding: 10px 11px;
      border-radius: 7px;
      font-size: 0.92rem;
    }

    .nav a:hover {
      background: #1e2a3c;
      text-decoration: none;
    }

    .side-note {
      color: #aebbd0;
      font-size: 0.82rem;
      line-height: 1.6;
      border-top: 1px solid #2a3548;
      padding-top: 16px;
    }

    main {
      min-width: 0;
      padding: 28px clamp(18px, 4vw, 48px) 56px;
    }

    section {
      margin: 0 0 42px;
      scroll-margin-top: 28px;
    }

    .topbar {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 18px;
      margin-bottom: 22px;
    }

    h1 {
      font-size: clamp(1.9rem, 3vw, 3.1rem);
      line-height: 1.12;
      margin: 0 0 12px;
    }

    h2 {
      font-size: clamp(1.25rem, 2vw, 1.72rem);
      line-height: 1.25;
      margin: 0 0 12px;
    }

    h3 {
      font-size: 1.04rem;
      line-height: 1.35;
      margin: 0 0 8px;
    }

    p {
      color: var(--muted);
      line-height: 1.7;
      margin: 0 0 12px;
    }

    .eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      color: var(--teal);
      font-size: 0.78rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0;
      margin-bottom: 8px;
    }

    .button-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 36px;
      padding: 8px 12px;
      border-radius: 7px;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--ink);
      font-weight: 700;
      font-size: 0.88rem;
      cursor: pointer;
      box-shadow: 0 1px 0 rgba(20, 32, 51, 0.04);
    }

    .btn.active,
    .btn:hover {
      border-color: #9fc7bf;
      background: #e8f5f2;
      text-decoration: none;
    }

    .summary-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 20px;
    }

    .metric {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      box-shadow: var(--shadow);
      min-height: 110px;
    }

    .metric strong {
      display: block;
      font-size: clamp(1.45rem, 2.6vw, 2.25rem);
      line-height: 1.1;
      margin-bottom: 8px;
    }

    .metric span {
      color: var(--muted);
      font-size: 0.86rem;
      line-height: 1.45;
    }

    .panel {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: clamp(16px, 2vw, 22px);
      box-shadow: var(--shadow);
    }

    .panel + .panel { margin-top: 14px; }

    .two-col {
      display: grid;
      grid-template-columns: minmax(0, 1.08fr) minmax(300px, 0.92fr);
      gap: 16px;
      align-items: start;
    }

    .three-col {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
    }

    .source-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(220px, 1fr));
      gap: 12px;
      overflow-x: auto;
      padding-bottom: 4px;
    }

    .source-item {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      min-width: 220px;
    }

    .source-item p { font-size: 0.9rem; }
    .source-item dl {
      margin: 12px 0;
      display: grid;
      gap: 6px;
      font-size: 0.84rem;
    }
    .source-item dt {
      color: var(--ink);
      font-weight: 800;
    }
    .source-item dd {
      margin: 0;
      color: var(--muted);
      line-height: 1.45;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
    }

    th, td {
      border-bottom: 1px solid var(--line);
      padding: 10px 9px;
      text-align: left;
      vertical-align: top;
      line-height: 1.45;
    }

    th {
      color: #334155;
      background: #f0f4f8;
      font-weight: 800;
      position: sticky;
      top: 0;
      z-index: 1;
    }

    .table-scroll {
      max-height: 440px;
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 8px;
    }

    .pipeline {
      display: grid;
      grid-template-columns: repeat(7, minmax(150px, 1fr));
      gap: 10px;
      overflow-x: auto;
      padding-bottom: 6px;
    }

    .step {
      min-width: 150px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-top: 4px solid var(--teal);
      border-radius: 8px;
      padding: 14px;
    }

    .step:nth-child(2n) { border-top-color: var(--blue); }
    .step:nth-child(3n) { border-top-color: var(--amber); }
    .step strong {
      display: block;
      font-size: 0.92rem;
      margin-bottom: 7px;
    }
    .step span {
      color: var(--muted);
      font-size: 0.82rem;
      line-height: 1.5;
    }

    .rule-list {
      display: grid;
      gap: 10px;
      margin: 0;
      padding: 0;
      list-style: none;
    }

    .rule-list li {
      border-left: 4px solid #9fc7bf;
      background: #f8fbfd;
      padding: 12px 14px;
      border-radius: 0 8px 8px 0;
      color: var(--muted);
      line-height: 1.55;
    }

    .question-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }

    .question {
      background: #fbfcfe;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
    }

    .question b {
      display: block;
      margin-bottom: 7px;
    }

    .question span {
      display: block;
      color: var(--muted);
      font-size: 0.87rem;
      line-height: 1.55;
    }

    .gallery-layout {
      display: grid;
      grid-template-columns: 290px minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }

    .chart-list {
      display: grid;
      gap: 8px;
      max-height: 650px;
      overflow: auto;
    }

    .chart-pick {
      width: 100%;
      text-align: left;
      border: 1px solid var(--line);
      background: var(--surface);
      border-radius: 8px;
      padding: 11px;
      cursor: pointer;
    }

    .chart-pick.active {
      outline: 2px solid #9fc7bf;
      background: #f0faf7;
    }

    .chart-pick small {
      display: block;
      color: var(--teal);
      font-weight: 800;
      margin-bottom: 4px;
    }

    .chart-pick span {
      color: var(--muted);
      font-size: 0.82rem;
      line-height: 1.42;
    }

    .chart-view img,
    .contact img {
      width: 100%;
      height: auto;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: white;
    }

    .score-layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(310px, 0.7fr);
      gap: 16px;
      align-items: start;
    }

    .search {
      width: 100%;
      min-height: 40px;
      padding: 9px 12px;
      border: 1px solid var(--line);
      border-radius: 7px;
      font: inherit;
      margin: 0 0 10px;
    }

    .ranking-table tbody tr {
      cursor: pointer;
    }

    .ranking-table tbody tr:hover {
      background: #f0faf7;
    }

    .score-bars {
      display: grid;
      gap: 10px;
      margin-top: 14px;
    }

    .score-bar {
      display: grid;
      gap: 5px;
    }

    .score-bar .label {
      display: flex;
      justify-content: space-between;
      color: #334155;
      font-size: 0.84rem;
      font-weight: 800;
    }

    .track {
      width: 100%;
      height: 10px;
      border-radius: 999px;
      background: #e6ecf3;
      overflow: hidden;
    }

    .fill {
      height: 100%;
      background: linear-gradient(90deg, var(--teal), var(--blue));
      border-radius: inherit;
    }

    .fact-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-top: 12px;
    }

    .fact {
      background: #f8fbfd;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
    }

    .fact b {
      display: block;
      font-size: 0.78rem;
      color: var(--muted);
      margin-bottom: 4px;
    }

    .fact span {
      font-weight: 800;
    }

    .callout {
      border-left: 5px solid var(--amber);
      background: #fff8ed;
      color: #57381a;
      padding: 14px 16px;
      border-radius: 0 8px 8px 0;
      line-height: 1.65;
    }

    .link-list {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }

    .link-list a {
      display: inline-flex;
      align-items: center;
      min-height: 34px;
      padding: 7px 10px;
      border-radius: 7px;
      background: #eef3f8;
      border: 1px solid #d9e4ef;
      color: #1f3b63;
      font-weight: 800;
      font-size: 0.84rem;
    }

    @media (max-width: 1120px) {
      .shell { grid-template-columns: 1fr; }
      .sidebar {
        position: static;
        height: auto;
      }
      .nav {
        grid-template-columns: repeat(4, minmax(0, 1fr));
      }
      .summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .two-col,
      .gallery-layout,
      .score-layout { grid-template-columns: 1fr; }
      .question-grid,
      .three-col { grid-template-columns: 1fr; }
    }

    @media (max-width: 680px) {
      main { padding: 20px 14px 42px; }
      .topbar { display: grid; }
      .summary-grid { grid-template-columns: 1fr; }
      .nav { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .fact-grid { grid-template-columns: 1fr; }
      .metric { min-height: auto; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">수도권 상급지 이동<br>EDA 프로세스 트래커</div>
      <nav class="nav" aria-label="페이지 목차">
        <a href="#overview">요약</a>
        <a href="#sources">출처</a>
        <a href="#pipeline">처리 흐름</a>
        <a href="#preprocess">전처리</a>
        <a href="#eda">EDA 질문</a>
        <a href="#charts">도표</a>
        <a href="#scores">점수화</a>
        <a href="#handoff">산출물</a>
      </nav>
      <p class="side-note">생성일: $generated_at<br>현재 checkout의 로컬 자료만 사용했습니다. 표와 그래프는 `outputs/eda`와 `outputs/share_package`의 산출물을 기준으로 합니다.</p>
    </aside>

    <main>
      <section id="overview">
        <div class="topbar">
          <div>
            <span class="eyebrow">Audit dashboard</span>
            <h1>출처부터 EDA 결론까지 한 화면에서 역추적</h1>
            <p>이 페이지는 자료 수집, 검증, 전처리, EDA 질문, 최종 점수화가 어떻게 연결되는지 확인하기 위한 웹 추적판입니다. 결론 자체보다 “왜 그 결론이 나왔는가”를 확인하는 데 맞췄습니다.</p>
          </div>
          <div class="button-row">
            <a class="btn" href="$data_log_link">수집 로그</a>
            <a class="btn" href="$eda_plan_link">EDA 계획</a>
            <a class="btn" href="$script_link">분석 스크립트</a>
          </div>
        </div>

        <div class="summary-grid">
          <div class="metric"><strong>$expected_total</strong><span>실거래가 공식 check count 합계</span></div>
          <div class="metric"><strong>$manifest_file_count</strong><span>서울·경기 연도별 실거래가 CSV</span></div>
          <div class="metric"><strong>$base_candidate_count + $transport_candidate_count</strong><span>기본 후보 + 교통 후보</span></div>
          <div class="metric"><strong>$month_count</strong><span>월별 가격지수 기간 수</span></div>
          <div class="metric"><strong>$chart_count</strong><span>EDA 검토 도표</span></div>
        </div>

        <div class="panel">
          <h2>현재 결론의 가장 앞줄</h2>
          <p>현재 점수화 기준에서 1위는 <b>$top_name</b>, 최종 점수는 <b>$top_score점</b>입니다. 이 점수는 가격 진입 가능성, 상승력, 하락 방어, 회복 속도, 상급지 연동성, 거래 안정성, 교통 점수를 단순 평균한 결과입니다.</p>
          <div class="callout">주의: 이 순위는 투자 권유가 아니라 과거 실거래가 기반 EDA 지표의 조합입니다. 예정 교통망과 교육 proxy는 현재 접근성과 분리해 해석해야 합니다.</div>
        </div>
      </section>

      <section id="sources">
        <span class="eyebrow">1. Provenance</span>
        <h2>어떤 자료들이 있는가</h2>
        <p>원자료는 실거래가, 행정코드, 가격지수 참고, 교통, 교육서비스업 proxy로 나뉩니다. 아래 카드는 각 자료가 어디에서 왔고 이번 EDA에서 어떤 역할을 했는지 보여줍니다.</p>
        <div class="source-grid">$source_card_html</div>

        <div class="two-col" style="margin-top:16px;">
          <div class="panel">
            <h3>raw 폴더 규모</h3>
            <div class="table-scroll">$raw_table</div>
          </div>
          <div class="panel">
            <h3>실거래가 manifest 샘플</h3>
            <p>전체 원자료 용량은 $manifest_size, 권역은 $scope_summary입니다. CSV의 안내문/검색조건 행 때문에 실제 거래 행보다 non-empty line이 16줄 많다는 점을 기록했습니다.</p>
            <div class="table-scroll">$source_table</div>
          </div>
        </div>
      </section>

      <section id="pipeline">
        <span class="eyebrow">2. Pipeline</span>
        <h2>수집 자료가 결론으로 바뀌는 흐름</h2>
        <div class="pipeline" aria-label="분석 파이프라인">
          <div class="step"><strong>자료 수집</strong><span>MOLIT CSV, 행정코드, 교통, 교육 proxy, 지수 메타데이터 확보</span></div>
          <div class="step"><strong>수집 검증</strong><span>연도·권역별 파일 크기, non-empty lines, official check count 기록</span></div>
          <div class="step"><strong>후보군 확정</strong><span>서울·경기 계층 후보 17개와 교통 후보 5개를 분리</span></div>
          <div class="step"><strong>거래 정제</strong><span>해제 거래 제외, 금액·면적·월·건축연한 변환</span></div>
          <div class="step"><strong>월별 집계</strong><span>후보별 월 거래량과 ㎡당 가격 중앙값 산출</span></div>
          <div class="step"><strong>EDA 지표</strong><span>상승률, 최대하락률, 회복기간, 연동성, 안정성 계산</span></div>
          <div class="step"><strong>점수화</strong><span>7개 점수 min-max scaling 후 최종 평균 순위 산출</span></div>
        </div>
      </section>

      <section id="preprocess">
        <span class="eyebrow">3. Preprocessing</span>
        <h2>어떻게 전처리했는가</h2>
        <div class="two-col">
          <div class="panel">
            <h3>핵심 전처리 규칙</h3>
            <ul class="rule-list">
              <li><b>해제 거래 제외:</b> `해제사유발생일`이 `-`인 거래만 분석에 사용했습니다.</li>
              <li><b>㎡당 가격:</b> `거래금액(만원) / 전용면적(㎡)`로 후보 간 가격 수준을 비교 가능하게 만들었습니다.</li>
              <li><b>월별 중앙값:</b> 고가·저가 이상치 영향을 줄이기 위해 평균보다 중앙값을 가격지수의 기준값으로 사용했습니다.</li>
              <li><b>가격지수:</b> 후보별 첫 유효 월 중앙값을 100으로 두고, 이후 월별 흐름을 비교했습니다.</li>
              <li><b>저거래월 표시:</b> 월 거래량 5건 미만 비율을 별도 지표로 두어 동 단위 후보의 불안정성을 드러냈습니다.</li>
              <li><b>점수화:</b> 방향이 다른 지표는 역방향 처리하고, 0~100 min-max scaling 후 평균했습니다.</li>
            </ul>
          </div>
          <div class="panel">
            <h3>후보군 정의</h3>
            <p>기본 후보는 구/시군구 단위로 안정성을 확보하고, 교통 후보는 동 단위로 별도 추적했습니다.</p>
            <div class="table-scroll" style="max-height:260px;">$candidate_table</div>
            <h3 style="margin-top:18px;">교통 후보 정의</h3>
            <div class="table-scroll" style="max-height:240px;">$transport_table</div>
          </div>
        </div>
      </section>

      <section id="eda">
        <span class="eyebrow">4. EDA Lens</span>
        <h2>어떤 시각으로 데이터를 봤는가</h2>
        <div class="question-grid">
          <div class="question"><b>거래량은 충분한가?</b><span>월 거래량 중앙값과 저거래월 비율로 후보별 가격지수 신뢰도를 먼저 점검합니다.</span></div>
          <div class="question"><b>평균 대신 중앙값이 필요한가?</b><span>평균-중앙값 괴리와 분포 범위를 확인해 이상치 영향을 설명합니다.</span></div>
          <div class="question"><b>가격 흐름은 안정적인가?</b><span>서울, 경기, 교통 후보를 나누어 월별 가격지수 선그래프로 비교합니다.</span></div>
          <div class="question"><b>얼마나 올랐는가?</b><span>누적 상승률은 성장력을 보여주지만, 낮은 출발 가격 효과를 함께 봅니다.</span></div>
          <div class="question"><b>얼마나 덜 빠졌는가?</b><span>고점 대비 최대 하락률과 회복기간으로 위험을 분리합니다.</span></div>
          <div class="question"><b>상급지와 같이 움직이는가?</b><span>서울 상위·경기 상위 기준지와의 가격지수 상관으로 연동성을 봅니다.</span></div>
          <div class="question"><b>교통 후보가 실제로 의미 있나?</b><span>현재 노선 수와 가격 흐름을 연결하되 예정 노선은 보조 해석으로 둡니다.</span></div>
          <div class="question"><b>왜 최종 순위가 나왔나?</b><span>7개 점수 분해를 통해 각 후보가 어떤 장단점으로 점수를 받았는지 확인합니다.</span></div>
          <div class="question"><b>다음 모델로 어떻게 이어지나?</b><span>EDA에서 확인한 지역 계층, 교통, 교육 proxy를 회귀 모델의 설명 변수로 연결합니다.</span></div>
        </div>
      </section>

      <section id="charts">
        <span class="eyebrow">5. Visual Evidence</span>
        <h2>EDA 도표 갤러리</h2>
        <p>왼쪽 목록에서 도표를 선택하면 오른쪽에서 확인할 수 있습니다. 모든 이미지는 발표용으로 재생성한 readable chart를 사용합니다.</p>
        <div class="button-row" id="stageFilters"></div>
        <div class="gallery-layout panel" style="margin-top:12px;">
          <div class="chart-list" id="chartList"></div>
          <div class="chart-view">
            <h3 id="chartTitle">도표 선택</h3>
            <p id="chartWhy"></p>
            <img id="chartImage" alt="선택한 EDA 도표" src="$chart_contact_sheet">
          </div>
        </div>
        <div class="two-col" style="margin-top:16px;">
          <div class="panel contact">
            <h3>개선 도표 전체 미리보기</h3>
            <img src="$chart_contact_sheet" alt="readable chart contact sheet">
          </div>
          <div class="panel">
            <h3>가독성 점검 메모</h3>
            <p>$readability_note</p>
          </div>
        </div>
      </section>

      <section id="scores">
        <span class="eyebrow">6. Scoring</span>
        <h2>어떤 결론에 어떻게 데이터를 구현했는가</h2>
        <p>최종 점수는 단일 지표가 아니라 7개 관점의 평균입니다. 표에서 후보를 선택하면 오른쪽에서 점수 분해와 핵심 수치를 확인할 수 있습니다.</p>
        <div class="score-layout">
          <div class="panel">
            <input id="rankSearch" class="search" type="search" placeholder="후보명, 권역, 유형 검색">
            <div class="table-scroll">
              <table class="ranking-table" id="rankingTable">
                <thead>
                  <tr>
                    <th>후보</th>
                    <th>유형</th>
                    <th>권역</th>
                    <th>최종점수</th>
                  </tr>
                </thead>
                <tbody></tbody>
              </table>
            </div>
          </div>
          <aside class="panel" id="scoreDetail">
            <h3>후보를 선택하세요</h3>
            <p>왼쪽 표를 클릭하면 점수 분해가 표시됩니다.</p>
          </aside>
        </div>

        <div class="panel" style="margin-top:16px;">
          <h3>상위 10개 결과표</h3>
          <div class="table-scroll">$top_table</div>
        </div>
      </section>

      <section id="handoff">
        <span class="eyebrow">7. Outputs</span>
        <h2>확인해야 할 최종 산출물</h2>
        <div class="two-col">
          <div class="panel contact">
            <h3>최종 발표자료 미리보기</h3>
            <img src="$slide_contact_sheet" alt="final slide contact sheet">
          </div>
          <div class="panel">
            <h3>바로 열 파일</h3>
            <p>세부 설명은 보고서, 발표 흐름은 PPT와 slide contact sheet, 수치 검증은 tables 폴더를 보면 됩니다.</p>
            <div class="link-list">
              <a href="$ppt_link">최종 PPT</a>
              <a href="$report_link">EDA 보고서</a>
              <a href="../share_package/tables/final_route_ranking.csv">최종 순위 CSV</a>
              <a href="../share_package/tables/eda_metrics_by_candidate.csv">지표 CSV</a>
              <a href="../share_package/README_공유자료_목록.md">공유자료 목록</a>
            </div>
            <div class="callout" style="margin-top:16px;">다음 단계는 기본 모델 `log(㎡당 실거래가) = 지역 계층 + 전용면적 + 층 + 건축연한 + 거래월 고정효과`에서 시작하고, 교통 접근성과 교육 proxy를 추가해 EDA 순위와 충돌하는지 확인하는 것입니다.</div>
          </div>
        </div>
      </section>
    </main>
  </div>

  <script>
    const scoreRows = $ranking_json;
    const charts = $charts_json;
    const scoreLabels = ["진입 가능성", "상승력", "하락 방어", "회복 속도", "상급지 연동", "거래 안정", "교통"];

    function fmtScore(value) {
      if (value === null || Number.isNaN(value)) return "-";
      return value.toFixed(1);
    }

    function renderRanking(filterText = "") {
      const tbody = document.querySelector("#rankingTable tbody");
      const needle = filterText.trim().toLowerCase();
      const rows = scoreRows
        .filter((row) => {
          const haystack = [row.name, row.kind, row.scope].join(" ").toLowerCase();
          return haystack.includes(needle);
        })
        .sort((a, b) => b.final_score - a.final_score);
      tbody.innerHTML = "";
      rows.forEach((row) => {
        const tr = document.createElement("tr");
        tr.innerHTML = "<td><b>" + row.name + "</b></td><td>" + row.kind + "</td><td>" + row.scope + "</td><td>" + fmtScore(row.final_score) + "</td>";
        tr.addEventListener("click", () => renderScoreDetail(row));
        tbody.appendChild(tr);
      });
      if (rows.length) renderScoreDetail(rows[0]);
    }

    function renderScoreDetail(row) {
      const detail = document.querySelector("#scoreDetail");
      const bars = scoreLabels.map((label) => {
        const value = row.scores[label];
        const width = Math.max(0, Math.min(100, value || 0));
        return "<div class='score-bar'><div class='label'><span>" + label + "</span><span>" + fmtScore(value) + "</span></div><div class='track'><div class='fill' style='width:" + width + "%'></div></div></div>";
      }).join("");
      const facts = Object.entries(row.facts).map(([key, value]) => {
        return "<div class='fact'><b>" + key + "</b><span>" + value + "</span></div>";
      }).join("");
      detail.innerHTML = "<span class='eyebrow'>" + row.scope + " / " + row.kind + "</span><h3>" + row.name + " · " + fmtScore(row.final_score) + "점</h3><p>선택 후보의 지표별 강약입니다. 100에 가까울수록 해당 관점에서 유리하게 반영되었습니다.</p><div class='score-bars'>" + bars + "</div><div class='fact-grid'>" + facts + "</div>";
    }

    function renderFilters() {
      const target = document.querySelector("#stageFilters");
      const stages = ["전체", ...Array.from(new Set(charts.map((chart) => chart.stage)))];
      target.innerHTML = "";
      stages.forEach((stage, index) => {
        const button = document.createElement("button");
        button.className = "btn" + (index === 0 ? " active" : "");
        button.type = "button";
        button.textContent = stage;
        button.addEventListener("click", () => {
          document.querySelectorAll("#stageFilters .btn").forEach((item) => item.classList.remove("active"));
          button.classList.add("active");
          renderCharts(stage);
        });
        target.appendChild(button);
      });
    }

    function renderCharts(stage = "전체") {
      const list = document.querySelector("#chartList");
      const filtered = charts.filter((chart) => stage === "전체" || chart.stage === stage);
      list.innerHTML = "";
      filtered.forEach((chart, index) => {
        const button = document.createElement("button");
        button.className = "chart-pick" + (index === 0 ? " active" : "");
        button.type = "button";
        button.innerHTML = "<small>" + chart.stage + " · " + chart.tag + "</small><b>" + chart.title + "</b><span>" + chart.why + "</span>";
        button.addEventListener("click", () => {
          document.querySelectorAll(".chart-pick").forEach((item) => item.classList.remove("active"));
          button.classList.add("active");
          setChart(chart);
        });
        list.appendChild(button);
      });
      if (filtered.length) setChart(filtered[0]);
    }

    function setChart(chart) {
      document.querySelector("#chartTitle").textContent = chart.title;
      document.querySelector("#chartWhy").textContent = chart.why;
      const img = document.querySelector("#chartImage");
      img.src = chart.file;
      img.alt = chart.title;
    }

    document.querySelector("#rankSearch").addEventListener("input", (event) => renderRanking(event.target.value));
    renderRanking();
    renderFilters();
    renderCharts();
  </script>
</body>
</html>
"""
)


if __name__ == "__main__":
    build()
