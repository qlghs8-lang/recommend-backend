# V6 격리 실행물과 양쪽 준비 계약 보완

2026-12-03 KST. `EXTERNAL_RESEARCH_USAGE_V6`.
**ISOLATED_SYNTHETIC_RUNTIME / PREPARED_NOT_APPROVED / liveReady=false / paidExecutionApproved=false.**

이번 사용자 지시는 남은 로컬 분석·준비·운영 연결 코드와 후속 검증을 계속 진행하라는 것이다. 단일 기능마다 다시 요청받는 제한은 이 지시의 범위에서 연속 수행하도록 해석한다. 실제 OpenAI/TMDB/원문/서비스DB/사용자 비밀 조회·청구 확인·새 실제 claim/예약·유료 실행 금지는 유지한다. 기존 소비 승인/registry-v1/v2/v3·준비/bytecode/실제 증거를 재사용·복원·재컴파일·재봉인하지 않는다.

## Eclipse의 기존39개 차이 분석

직전 작업 시작 baseline과 현재 해시가 같은39개 class가 역사 V5 manifest와 다르다. 작업본/Eclipse의 대응 소스39개 SHA와 `javap -p -s` public/protected 선언39개가 모두 같다. Eclipse OpenAiClient에는 `$SWITCH_TABLE$` 생성 필드/메서드가 있어 Eclipse 계열 컴파일 산출물의 특징을 관측했다. 원래 컴파일러/컴파일 시각·semantic equivalence를 확정할 수는 없다. 단순 해시 갱신으로 이를 역사 실행물과 동일하다고 인증하지 않는다.

근거는 새 `target/external-research-usage-v6-completion-20261203/bytecode-analysis.json`이다. 원래39개와 나머지 기존 class는 수정하지 않는다. 이전 strict V6 준비 검사는 그대로 거부 상태를 유지한다. 작업본의 이전 V6 prepared-v1과 Eclipse의 미생성 상태도 보존한다.

## 별도 격리 경계

새 `scripts/external_research_usage_v6_completion.py`는 canonical 작업본의 역사 V5 bytecode pins와 새 작업 시작 baseline SHA를 먼저 검증한다. 이후 기존 class를 **바이트 그대로** 새 work의 `isolated-app`, `isolated-tests`에 복사한다. 운영 class 전체를 재컴파일하거나 Eclipse class를 덮어쓰지 않는다. 기존 파일과 다른 복사본이 이미 있으면 거부하고 자동 갱신하지 않는다.

복사하는 리소스는 공개 fixture `chat/external-integration-v2.json`, 공개 `catalog/metadata-search-v1.json`, Redis Lua 코드3개뿐이다. application.properties·.env·launch 설정·사용자 비밀은 복사하지 않는다. 격리 classpath의 순서는 새 driver classes → 격리 test classes/fixture → 격리 app classes/공개 리소스 → 기존 jar exact 목록이다. 원래 target/classes와 target/test-classes는 classpath에 넣지 않는다. 두 Java 검사는 실제 CodeSource가 이 격리 폴더인지를 직접 확인한다.

새 `external_research_usage_v6_runtime.py`와 `ExternalResearchUsageV6RuntimeCheck/Test.java`는 기존 V6를 수정하지 않는 별도 합성 실행기/driver다. 현재 transport는 정확한 메모리 타입만 허용하며 OFFLINE/가짜 APPROVED 모두 syntheticOnly=true다. 기존 공통 SDK/receive·frozen usage/요청 출력/Lease 합계·caller 진단/전송 확인·순서/한도는 유지한다. 실제 승인/읽기/계정/--live CLI는 존재하지 않는다. 실제 사용량 진단의 첫 원인이나 과거544 wire를 복원했다고 주장하지 않는다.

## 새 준비의 의미와 봉인

새 경로는 `target/external-research-usage-v6-completion-preparation-20261203/prepared-v1.json`이다. 이전 준비를 갱신하거나 이전의 거부를 우회하는 실제 승인 파일이 아니다. 기존 prepared18 필드 집합을 유지하되 `contractSha256`는 이 보완 문서를, sourceSha256는 원래 계약과 모든 관련 소스/검사/공개 fixture/새 helper를 포함한다. 부모107 exact/10폴더·consumed registry3개·기존 역사 정책/새 파생U0.87 정책도 검증한다.

양쪽 새 Java를 별도 classes에 컴파일해 합성 검사와 실제 class 로딩 위치를 확인한 **뒤** 양쪽 준비를 만든다. 새 class/격리 복사본/jar/순서/소스/fixture/계약/검사 결과를 봉인한다. AI_PROGRESS는 제외한다. 불일치는 거부하며 재컴파일/repin으로 통과시키지 않는다. 두 prepared SHA가 같다고 가정하지 않는다. 이 준비는 **격리 합성 구현만** 인증하며 운영 연결 구현·실행 가능 상태를 인증하지 않는다.

## 운영 연결 코드의 별도 승인 상태

운영 승인 검증·readiness/facts·실제 claim/owner·transport/Java launch 코드 추가 패치는 적용 전에 자동 승인 검토가 거부했다. “실제 외부 조회·claim·예약·유료 실행 금지가 유지되고 해당 위험에 대한 명시적 재승인이 없다”는 사유다. 실제 실행 없이 이런 기능을 수행할 수 있는 **코드를 작성만 하는 범위**에 대한 구체적 확인을 사용자에게 비동기로 요청했다. 답변은 승인으로 추정하지 않는다.

따라서 현재 신규 준비의 운영 연결 단계는 미구현이다. 기본/기존 승인/old scope/읽기만 승인된 상태에서 실제 키·claim·전송으로 이어지는 새 경로는 없다. 향후 명시적 코드 작성 승인이 있더라도 실제 공개 읽기·유료 실행은 별도 승인과 새 readiness/facts/만료 검증이 필요하다. 새 코드를 이미 봉인된 준비에 자동 추가하거나 과거 승인을 소비하는 방식으로 진행하지 않는다.

## 검증과 보존

```text
python -B scripts/external_research_usage_v6_completion.py --stage-isolated
python -B target/external-research-usage-v6-completion-20261203/run_offline.py
python -B target/external-research-usage-v6-completion-20261203/run_java.py
python -B target/external-research-usage-v6-completion-20261203/process_race.py
python -B scripts/external_research_usage_v6_completion.py --prepare
python -B scripts/external_research_usage_v6_completion.py --check
python -B target/external-research-usage-v6-completion-20261203/check_preparation.py
```

Python 서비스 접근 audit 차단, Java 비밀 환경 제거·loopback/H2·메모리 SDK, 원래 classpath 배제/CodeSource, 정상11턴/SDK16/메시지22 및 A1/A4 거부·늦은 worker/기록 실패·합성 claim 경쟁·준비 변조 거부를 검사한다. 실행 수와 양쪽 결과는 AI_PROGRESS와 이번 work의 JSON에 기록한다. 전체 Maven 빌드·의존성 다운로드·기존 JVM 중지/재시작은 하지 않는다.

과거 확인$0.95·미정산$0.87·실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 실제 A1 첫 원인/status·원문 지지·운영 환경/claim 원자성은 미검증이다. 이번 실제 API/TMDB/원문/서비스DB/사용자 비밀 조회·새 실제 승인/claim/예약0을 유지한다. Eclipse 선택 동기화·덮어쓸 진행 문서 원본 백업·SHA/기존 파일 보존을 확인하며 사용자에게 필요한 작업은 F5 새로고침뿐이다.
