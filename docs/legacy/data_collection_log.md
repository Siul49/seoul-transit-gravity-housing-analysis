# 데이터 수집 로그

## 수집 목표

EDA 수행에 필요한 원자료를 다음 네 묶음으로 수집한다.

1. 아파트 매매 실거래가 원자료
2. 공식 가격지수 및 방법론 참고 자료
3. 교통 접근성 자료
4. 교육환경 또는 교육서비스업 proxy 자료

## 수집 기준

| 항목 | 기준 |
|---|---|
| 실거래가 기간 | 2015년~2025년 완결 연도 기준 |
| 실거래가 권역 | 서울특별시, 경기도 |
| 기본 분석 단위 | 구/시군구 |
| 보조 분석 단위 | 교통 우수 후보 동 |
| 가격 변수 | ㎡당 실거래가, 월별 중앙값, 월별 가격지수 |
| 통제 변수 | 전용면적, 층, 건축연한, 거래월 |
| 확장 변수 | 교통 접근성, 교육환경 |

## 수집한 원자료

| 구분 | 파일/폴더 | 출처 | 상태 |
|---|---|---|---|
| 실거래가 API 메타데이터 | `data/raw/real_transaction/data_go_kr_apt_trade_api.html` | 공공데이터포털 | 수집 완료 |
| 실거래가 다운로드 페이지 | `data/raw/real_transaction/molit_download_page.html` | 국토교통부 실거래가공개시스템 | 수집 완료 |
| 법정동/시군구 코드 | `data/raw/admin/molit_sido.json`, `data/raw/admin/molit_sgg_*.json` | 국토교통부 실거래가공개시스템 | 수집 완료 |
| 서울·경기 실거래가 CSV | `data/raw/real_transaction/molit_apt_trade_*_*.csv` | 국토교통부 실거래가공개시스템 | 스크립트로 수집 |
| 한국부동산원 지수 페이지 | `data/raw/price_index/reb_A_2024_00176.html` | 한국부동산원 R-ONE | 메타데이터 수집 완료 |
| 공공데이터 지수 메타데이터 | `data/raw/price_index/data_go_kr_reb_apt_quarter_sgg_index.html` | 공공데이터포털 | 메타데이터 수집 완료 |
| 도시철도 역사 정보 | `data/raw/transport/kric_urban_rail_station_20260228.xlsx` | 레일포털 | 수집 완료 |
| 서울교통공사 1~8호선 좌표 | `data/raw/transport/seoul_line1_8_station_coord_20250814.csv` | 서울 열린데이터광장 | 수집 완료 |
| 서울교통공사 9호선 2·3단계 좌표 | `data/raw/transport/seoul_line9_station_coord_20260131.csv` | 서울 열린데이터광장 | 수집 완료 |
| 상가/상권 정보 | `data/raw/education/sbiz_store_20260331.zip` | 공공데이터포털·소상공인시장진흥공단 | 수집 완료 |
| 실거래가 수집 manifest | `data/collection_manifest.csv` | 로컬 검증 산출물 | 생성 완료 |
| 교육서비스업 집계 | `data/processed/education_service_counts_202603.csv` | 상가/상권 정보 가공 | 생성 완료 |
| 역별 노선 수 집계 | `data/processed/transport_station_line_counts.csv` | 레일포털 도시철도역사정보 가공 | 생성 완료 |

## 실거래가 수집 검증 요약

| 권역 | 기간 | 파일 수 | 원자료 용량 | 공식 check count 합계 |
|---|---:|---:|---:|---:|
| 서울특별시 | 2015~2025 | 11 | 약 134.5MB | 808,965건 |
| 경기도 | 2015~2025 | 11 | 약 284.2MB | 1,663,125건 |
| 합계 | 2015~2025 | 22 | 약 418.8MB | 2,472,090건 |

`data/collection_manifest.csv`에는 연도·권역별 파일 크기, 비어 있지 않은 줄 수, 다운로드 전 확인된 거래 건수(`cnt`)가 기록되어 있다. 각 CSV는 국토교통부 실거래가공개시스템의 안내문과 검색조건 행이 포함되어 있어, 실제 거래 행 수보다 비어 있지 않은 줄 수가 16줄 많다.

## 수집 시 확인한 실거래가 원자료 주의사항

국토교통부 실거래가공개시스템 CSV에는 다음 취지의 안내가 포함되어 있다.

1. 제공 정보는 법적 효력이 없으며 참고용으로 활용해야 한다.
2. 신고정보가 실시간 변경·해제될 수 있어 제공 시점에 따라 공개 건수와 내용이 달라질 수 있다.
3. 자료는 계약일 기준이다.
4. 외부 공개 시에는 신고일 기준 공식통계를 이용해야 한다.

따라서 본 프로젝트에서는 실거래가 원자료를 EDA와 연구용 분석에 사용하되, 발표에서는 “공식 투자 추천”이나 “미래 수익률 보장”처럼 해석하지 않는다.

## 주요 출처

- 국토교통부 실거래가공개시스템: https://rt.molit.go.kr/
- 국토교통부_아파트 매매 실거래가 자료: https://www.data.go.kr/data/15126469/openapi.do
- 한국부동산원 공동주택 실거래가격지수: https://www.reb.or.kr/reb/cm/cntnts/cntntsView.do?cntntsId=1193&mi=10337&statId=S231520283
- 레일포털 도시철도역사정보: https://data.kric.go.kr/rips/M_01_01/detail.do?id=32
- 서울 열린데이터광장: https://data.seoul.go.kr/
- 소상공인시장진흥공단_상가(상권)정보: https://www.data.go.kr/data/15083033/fileData.do

## 다음 처리 단계

1. 실거래가 CSV를 UTF-8로 정규화한다.
2. 서울·경기 실거래가를 하나의 분석용 테이블로 병합한다.
3. 후보 지역별 거래량과 ㎡당 가격 중앙값을 산출한다.
4. 교통 자료에서 후보 지역의 환승역·노선 수를 집계한다.
5. 상가/상권 정보에서 교육서비스업 또는 학원 관련 업종 수를 지역별로 집계한다.
