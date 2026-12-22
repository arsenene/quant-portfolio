# Forma | 국내 대형주 모의운용

독립형 로컬 연구 프로젝트입니다. 화면에 사용하는 결과는 frontend/app/results.json에 있어 분석 없이도 빌드할 수 있습니다. 원천 자료는 로컬 data/raw에만 보관합니다. 공개 전에 데이터 이용 조건을 검토하세요.

## 웹앱

Node 24로 확인했습니다. 프로젝트 루트에서 실행합니다.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend start
```

http://127.0.0.1:8791 에서 확인합니다. 배포 대상은 frontend/out 디렉터리입니다. 개발할 때는 npm.cmd --prefix frontend run dev 를 사용합니다.

## 백테스트 재현

Python 3.12 환경에서 실행합니다. 이미 패키지가 설치된 환경에서는 설치 단계를 생략합니다.

```powershell
python -m pip install -r requirements.txt
python src/backtest.py krx_20261221
python tests/check_weights.py krx_20261221
python tests/audit_snapshot.py krx_20261221
python tests/verify.py
npm.cmd --prefix frontend run build
```

기본 스냅샷 krx_20261221은 2022년 1월~2026년 12월 21일 구간입니다. 초기 결과로 돌아가려면 python src/backtest.py initial 실행 후 다시 빌드하세요. 최초 자료에는 2023~2024년 일별 시가·종가와 2023년 8월~2024년 12월 월초 KOSPI 시총 상위 50종목이 들어 있습니다. 삼성전자 거래일을 기준 달력으로 씁니다. 초기 자료는 Git에서 제외하므로 별도 백업이 필요합니다. [산출 방식](research/methodology.md)을 참고하세요.

## 별도 자료 수집

사용 권한이 있는 KRX 계정의 KRX_ID, KRX_PW를 현재 셸 환경변수로 설정한 뒤 실행합니다. 인증정보를 저장소에 넣지 마세요. 다음은 예시입니다.

```powershell
python src/inputs.py study01 2023-08 2024-12-30
python src/backtest.py study01
python tests/verify.py
npm.cmd --prefix frontend run build
```

새 이름으로만 수집하며 기존 초기 자료를 덮어쓰지 않습니다. 마지막 월은 최소 두 거래일이 필요합니다. 수집원 장애, 상장폐지 종목 조회 실패, 기업행사 및 장기 거래정지는 별도 검토가 필요합니다. 결과 갱신 시 results.json이 교체됩니다. 일별 자료가 누락되면 백테스트가 중지될 수 있습니다. 실주문은 실행하지 않습니다.

선택 테스트는 미리보기 실행 후 python tests/browser.py 입니다. Edge, Playwright, Pillow가 필요합니다.

## 2026-12-21 고정 표본의 추가 검증

기본 결과를 생성한 뒤 KRX 인증 환경에서 `python src/collect_reference.py`와 `python src/research.py`를 순서대로 실행합니다. 수집 파일은 로컬에만 보관합니다. 4개 포트폴리오의 일별 평가액이 기존 결과와 일치해야 비교 결과를 저장합니다.

- KOSPI와 KOSPI 200은 첫 체결일 시가부터 마지막 종가까지 계산한 가격지수입니다. 자체 비교군과 달리 거래비용을 차감하지 않습니다.
- 매월 거래 가능 종목의 목표 비중을 자체 비교군 대비 ±2%p 이내로 제한합니다. 매매 정지 종목과 체결 이후 가격 변동으로 실제 비중은 달라질 수 있습니다.
- 삼성전자 제외 실험은 양쪽의 편입 대상에서 해당 종목을 빼고 팩터 순위와 가중치를 다시 계산합니다. 연도별 분할은 표본 외 검증이 아닙니다.
- Yahoo Finance 배당락일의 주당 배당금을 해당 공급자의 당일 종가로 나눈 뒤 KRX 수정종가 기준으로 환산합니다. 전일 보유분의 세전 배당을 당일 종가로 포트폴리오에 비례 재투자합니다. 지급 시차와 재투자 비용은 생략했습니다. 개별 배당의 완전성은 보장되지 않습니다.
