# V6 합성 처리 본체·순수 문서 검증·로컬 준비

2026-12-03 KST. `EXTERNAL_RESEARCH_USAGE_V6`.
**SYNTHETIC_IMPLEMENTATION_ONLY / PREPARED_NOT_APPROVED / liveReady=false / paidExecutionApproved=false.**

[V6 설계 계약](AI_EXTERNAL_RESEARCH_USAGE_V6_CONTRACT_2026-12-03.md)의 부분 구현이다. 자동 승인 검토가 비밀 조회·실제 transport·paid 진입점을 추가하는 패치를 이번 실제 조회/claim/예약 금지 범위를 벗어난다고 거부했다. 그 패치는 적용되지 않았다. 안전한 범위의 공통 SDK/receive·합성 검사·순수 승인 문서 검증·양쪽 로컬 준비만 구현했다. 실제 연결·읽기 수집기·운영 Java driver·실제 claim/fsync/owner/launch·readiness/facts 검증은 **미구현**이다. 따라서 이 준비를 실제 실행 준비 완료로 해석하면 안 된다.

`scripts/external_research_usage_v6.py`는 기본 실행 시 비활성 상태만 출력한다. `--live`, 실제 승인/읽기/계정 단계 옵션은 존재하지 않는다. `external_research_usage_v6_gate.actual_entry`는 인자와 무관하게 IO 전에 거부한다. 기존 V5 활성화 함수를 호출하지 않으며 새로운 실제 승인 파일·registry-v4·readiness·paid 폴더를 생성하지 않는다.

## 구현한 경계

- V6 OFFLINE/가짜 APPROVED는 동일한 `Session.sdk`와 receive 본체를 사용한다. 두 모드 모두 정확한 합성 Lease/메모리 transport·계정1/2만 받으며, 새 고정 합성 경로 아래 독점32hex 폴더를 사용한다. factory·실제 인증·임의 run dir를 주입하는 API는 없다. 모든 행에 V6 scope와 `syntheticOnly=true`를 기록한다.
- frozen `wire_request`가 반환한 이번 요청과 원래 bytes를 같은 transport에 전달한다. 요청 검증→예약→DISPATCHED fsync→공유 마감 잔여시간 계산→전송→기존 안전 투영→frozen usage→요청 출력 한도→기존 Lease 합계/공유 출력 검사 순서를 유지한다. 모델/800 턴 한도/배분/6회60초/20초·WEB5초/900초/예산/재시도는 바꾸지 않는다.
- 같은 caller에서 확정된 usage 거부만 전송 진단 확인 뒤 `USAGE_CONTRACT_DIAGNOSTIC_V1` 최대1행을 기록한다. 내부 `stage`는 `contractStage`로 바꾼다. 이번 검증 wire의 최대값 메타데이터 출처는 `CAPTURED_WIRE`다. raw wire 저장이나 과거 실제 wire 복원을 뜻하지 않는다. 관측 출력과 최대값이 같은 `AT`는 incomplete 증명이 아니다.
- 진단기의 고정 enum/형태/토큰 mask·bounded 정수·32항목 관측/포화2만 사용한다. 원문 응답/질문/검색어/URL/임의 키·값/예외 메시지·args/비밀은 새 진단에 넣지 않는다. PASS·앞선 null usage 투영 실패·뒤 합계 실패에는 새 usage 행이 없다. 기록/확인 실패·timeout/늦은 worker/동시 stop 뒤 추가 행/발송/저장을 막고 합성 예약은 보존한다.
- 읽기13/paid24/prepared18/파생정책13 key 계약을 정확히 검사한다. 승인 문서 검사는 **순수 함수**이며 통과해도 실행 권한을 만들지 않는다. scope/explicit 실제 bool·int/type·양쪽 SHA·만료/미래/naive 시각·계정16/17·고정 한도·정책U0.87·부모3·6개 READY 검사만 수용한다. 실제 readiness/facts 수집/신선도/의미 검증을 대신하지 않는다.
- 합성 전용 독점 디렉터리 primitive로 thread/process 경쟁·부분 생성/실패 뒤 재진입 차단을 검사한다. 이는 운영 claim이나 전원 장애 원자성의 인증이 아니다. 운영 경로·Eclipse paid/read 경로·상대/별칭/링크 경로는 합성 primitive가 거부한다.

## 준비와 보존

새 Java driver/검사를 격리 `target/external-research-usage-v6-work-20261203/classes`에 컴파일·검증한 뒤 양쪽 `target/external-research-usage-v6-preparation-20261203/prepared-v1.json`을 생성한다. 기존 `target/classes`, `target/test-classes`, V5 이하 소스/manifest/bytecode를 수정하거나 재봉인하지 않는다. 신규 파생 정책은 `target/external-research-usage-v6-policy-20261203/historical-billing-policy.json`이다. 기존 정책 U0.85와 원래 확인 시각을 유지하고 V5 실제 journal SHA/보존예약0.02를 결합해 U0.87을 표시한다. 새 승인·현재 청구 인증은 아니다.

준비는 계약·fixture/질문·의존 소스·새 검사·기존 실행물·새 class/jar·정확한 순서의 classpath·오프라인 검사 결과·부모107 exact/10폴더·consumed registry-v1/v2/v3 owner/launch/승인/terminal·정책을 SHA로 결합한다. 양쪽 manifest SHA는 checkout/실행물 경로 때문에 다를 수 있다. AI_PROGRESS는 실행 입력에서 제외한다. 기존 파일 불일치는 거부하며 자동 repin/덮어쓰기는 없다. 이번 준비 뒤 코드를 바꿔 활성화하려면 새 검토와 별도 준비 계약이 필요하다.

과거 확인$0.95·미정산$0.87·실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 산술0.95+0.87+1.50=3.32≤5, 내부예약 최대1.37≤1.50은 현재 잔액 인증이 아니다. 실제 OpenAI/TMDB/원문/서비스DB/사용자 비밀·청구 조회0, 새 실제 claim/예약0이다. 실제 A1 첫 원인/status는 여전히 UNKNOWN이다.

## 검증 명령과 한계

검사와 준비 증거는 **이번 새 work 폴더**에 기록한다. 이전 contract-proof/final-verification은 시점별 역사로 보존하고 재실행/덮어쓰지 않는다.

```text
python -B target/external-research-usage-v6-work-20261203/run_offline.py
python -B target/external-research-usage-v6-work-20261203/run_java.py
python -B target/external-research-usage-v6-work-20261203/process_race.py
python -B scripts/external_research_usage_v6.py --prepare
python -B scripts/external_research_usage_v6.py --check
python -B target/external-research-usage-v6-work-20261203/check_preparation.py
```

Python 검사는 서비스 socket/winreg/프로세스 audit 차단하에 수행한다. 별도 process 경쟁 검사는 고정 Python 합성 worker만 시작한다. Java는 외부 환경 키를 제거하고 loopback/H2/합성 SDK만 사용한다. Windows sandbox의 JVM 내부 loopback 거부는 별도 권한 실행으로 구분한다. 전체 Maven 빌드·의존성 다운로드·사용자 backend 재시작은 하지 않는다. 실제 실행·외부 응답/원문 지지·운영 claim 수명은 검증하지 않았다. 최종 실행 수와 동기화/보존 결과는 AI_PROGRESS와 이번 work의 결과 JSON을 따른다.

다음 단일 기능은 **실제 실행 없이 V6 운영 연결 코드의 범위 재검토/구현**이다. 자동 승인 검토의 거부 사유를 해소하는 별도 명시 승인이 필요하다. 그 전에는 구현된 합성·순수 검증 범위에 머문다. 사용자 계정/키/청구 확인은 필요 없으며 Eclipse F5만 필요하다.
