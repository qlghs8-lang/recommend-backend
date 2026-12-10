# 사용량 계약 순수 오프라인 진단기

2026-12-03 KST. `OFFLINE_ONLY_DISABLED_BY_DEFAULT`. [분석·안전 계약](AI_USAGE_CONTRACT_OFFLINE_ANALYSIS_2026-12-03.md)의 다음 구현이다. 실제 Session/전송/유료 원장에는 연결하지 않는다. 기존 frozen 파일·준비/승인·registry-v1/v2/v3·실제 실행 증거는 수정하거나 재봉인하지 않는다.

## 호출 계약

`scripts/external_usage_contract_diagnostics.py`의 `validate(response, kind, request, observation=None, request_origin='UNSPECIFIED')`는 frozen `external_integration_v2_bridge.usage`를 한 번 호출한 뒤 기존 `outputTokens <= request['max_output_tokens']` 검사를 수행한다. 성공 결과를 그대로 반환하고 예외는 같은 객체로 다시 올린다. `Observation(enabled=True)`를 명시한 경우에만 같은 호출의 거부를 메모리에 투영한다. 기본 Observation/성공은 거부 보고서0이다. 모듈 직접 실행은 입력을 읽지 않고 비활성 상태만 출력한다.

```python
observation = Observation(enabled=True)  # 합성 decoded JSON 한 호출에만 사용
try:
    usage = validate(response, 'CLASSIFY', {'max_output_tokens': 544},
                     observation=observation, request_origin='CODE_RECONSTRUCTED')
except Exception:
    safe_report = observation.report  # 원본 예외를 교체하지 않음
    raise
```

위 예시는 실제 실행 연결 지시가 아니다. 요청 출처는 호출자가 명시하는 구분이며 wire 캡처를 수행하거나 인증하지 않는다. 저장된 요청/독립 코드 재구성/미지정은 각각 CAPTURED_WIRE/CODE_RECONSTRUCTED/UNSPECIFIED다. 과거 실제544는 코드 재구성이며 캡처한 wire가 아니다.

이 함수의 판정 범위는 **B.usage → 이번 요청 출력 한도**다. X.receive의 앞선 HTTP/JSON/기존 안전 투영·기록 실패, 이후 Lease의 합계/공유 출력/호출 종류별 검사는 포함하지 않는다. 특히 합계 불일치는 이 함수에서 새로 거부하지 않는다. 이 범위를 실제 receive 전체의 첫 실패로 확대해 주장해서는 안 된다.

## 안전 투영

- authorityDecision은 REJECTED이며, 설명 가능한 경우 decision=REJECTED, 관측 불가면 UNAVAILABLE다. ACCEPTED는 frozen 성공 반환으로만 표현하며 성공의 거부 보고서는 없다.
- 고정 stage/condition/legacyReason/exceptionType만 기록한다. status는 COMPLETED/INCOMPLETE/FAILED/OTHER/MISSING/NULL/TYPE_MISMATCH다. error/incomplete는 MISSING/NULL/FALSY/TRUTHY와 고정 JSON 타입을 구분한다. `{}`/`[]`/false/0/빈 문자열의 기존 수용 의미를 유지한다.
- incomplete reason은 MAX_OUTPUT_TOKENS/CONTENT_FILTER/OTHER/MISSING/NULL/TYPE_MISMATCH다. 토큰 세 필드는 고정 상태와 3비트 유효성 mask를 사용하고 0..2,000,000,000의 실제 int만 값으로 투영한다. bool/음수/과대/비정수는 값 없이 상태만 보인다. 이 관측 상한을 frozen의 새 거부 조건으로 쓰지 않는다.
- output은 MISSING/NULL/LIST/TYPE_MISMATCH, 최대32항목 관측, 초과·접근 불가 표식, web_search 개수 포화2와 최대2개의 고정 status/action enum만 보인다. 본문/content·검색어·URL·임의 키/값·ID는 탐색/기록하지 않는다.
- 요청 최대값은 실제 int 16..800만 기록하고 bounded 관측 출력과 BELOW/AT/ABOVE/UNAVAILABLE를 비교한다. AT는 incomplete의 증명이 아니다.
- frozen list comprehension은 모든 항목 접근을 끝낸 뒤 도구 조건을 검사한다. 앞에 web 항목이 있어도 뒤의 잘못된 항목이 먼저 예외를 낼 수 있다. 32초과의 미관측 suffix가 있으면 첫 도구 거부를 추정하지 않고 OUTPUT_LIMIT/UNAVAILABLE로 남긴다. frozen 검사는 관측 한도와 독립적으로 원래대로 실행된다.
- 예외 메시지/args/traceback을 읽거나 보존하지 않는다. 알 수 없는 Python 객체는 관측 불가다. projection/관측 시작 실패가 원래 반환/거부/예외를 바꾸지 않는다.

Observation은 단일 호출 슬롯으로 성공 뒤나 거부 뒤 재사용/동시 재사용해도 추가 보고서를 만들거나 덮어쓰지 않는다. `report`는 독립된 bounded snapshot이다. 파일/로그/원장 쓰기·transport·Session·예약·재시도는 없다. 이 슬롯은 run-stop/timeout/late-worker의 실제 원장 수명 보장을 대신하지 않는다. 그 연결은 이번 범위 밖이다.

## 회귀와 증거

실행 명령은 `python -B -m unittest discover -s scripts -p test_external_usage_contract_diagnostics.py -v`와 별도 target의 `run_offline.py`다. 후자는 socket/winreg/subprocess/os.system audit 차단하에 신규14 + 기존 transport19 + 분류진단18 + V3계약8 + V5 오프라인 실패수명11 = **70**개를 검사한다. 원본21경로·다중 실패 우선순위·missing/null/falsy/truthy·비문자/bool/과대 토큰·malformed output·32/33/1000경계·포화2·16/544/800 비교·PASS 불변·예외 동일성·projection 실패·단일 슬롯 수명·임의 긴 문자열/키/예외 canary 비노출을 포함한다.

검사·동기화·보존 결과는 `target/external-usage-contract-diagnostics-20261203/{baseline.json,regression.json,regression.log,sync-receipt.json,final-verification.json}`에 보존한다. 기존 analysis/budget-proof/final-verification은 덮어쓰지 않는다. 양쪽 최종 실행 결과와 선택 동기화 여부는 최신 [AI_PROGRESS](AI_PROGRESS.md)를 따른다. 전체 제품 Java/Maven/실제 제공자·서비스DB 검사는 이번에 실행하지 않는다.

실제 A1 첫 원인/status·incomplete/max_output_tokens는 여전히 UNKNOWN이다. 과거 확인 누적$0.95·미정산 예약$0.87·실제 청구UNKNOWN·humanReview=PENDING을 유지한다. 청구 재질문/조회·외부 API/TMDB/원문/서비스DB/사용자 비밀 접근·새 실제 claim/예약0이다. 모델/출력 한도/예산/재시도 정책·응답은 변경하지 않는다.
