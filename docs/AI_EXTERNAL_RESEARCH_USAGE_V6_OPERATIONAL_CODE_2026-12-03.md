# V6 운영 연결 코드 구현 — 실제 실행 승인 없음

2026-12-03 KST. `EXTERNAL_RESEARCH_USAGE_V6`.
**CODE_IMPLEMENTED / OFFLINE_VERIFIED / PREPARED_NOT_APPROVED / liveReady=false / paidExecutionApproved=false.**

사용자가 비동기 질문에 **“연결 코드 작성만 승인, 실제 실행은 금지”**라고 명시적으로 답했다. 이는 비밀 설정 조회·TMDB/서비스DB·registry claim·유료 launch 기능의 코드 추가에 대한 승인이다. 이번에는 실제 진입점을 호출하거나 비밀/외부 데이터 조회·새 실제 claim/예약/승인·유료 실행을 하지 않는다. 과거 자동 승인 검토 거부는 역사로 보존하며 현재 코드 작성 승인을 실제 실행 승인으로 해석하지 않는다.

[원래 V6 계약](AI_EXTERNAL_RESEARCH_USAGE_V6_CONTRACT_2026-12-03.md)과 [격리 준비 보완](AI_EXTERNAL_RESEARCH_USAGE_V6_COMPLETION_2026-12-03.md)의 승인·보존/진단/한도를 유지한다. 이전 봉인 파일은 수정하지 않고 별도 운영 프로필 `external_research_usage_v6_operational.py`, 검증기 `external_research_usage_v6_activation.py`, 공통 처리 본체 `external_research_usage_v6_connected.py`와 새 Java ConnectedCheck/Test를 추가한다.

## 별도 프로필과 기본 비활성

새 검토 폴더는 `target/external-research-usage-v6-operational-work-20261203`, 준비는 `target/external-research-usage-v6-operational-preparation-20261203/prepared-v1.json`이다. 기존 양쪽 격리 prepared SHA를 고정하고 검증한 뒤 새 코드/검사/driver·classpath/jar·결과/계약 SHA를 별도 prepared18 필드에 결합한다. 기존 prepared와 bytecode를 재컴파일·재봉인하지 않는다. 새 driver만 새 work/classes에 컴파일하며 이전 격리 app/test 복사본을 그대로 사용한다. AI_PROGRESS는 실행 입력에서 제외한다.

Python/Java 기본 진입은 비활성 상태만 출력한다. 실제 모드는 새 고정 승인 파일·양쪽 prepared·계약/정책/부모107 SHA·소비 상태·신선도·owner 검증 없이는 비밀/claim/전송에 도달할 수 없다. Eclipse는 실제 작업 전에 거부한다. --live/old scope/누락·false 플래그/unknown key·임의 경로·부분 소비·미검토 후계·만료·미래/naive 시각·잘못된 type·모델/한도/예산 변경을 수용하지 않는다. 현재 실제 승인 파일은 생성하지 않았다.

## 구현한 수명

- **읽기:** 실제 코드의 canonical root는 작업본 하나다. 새 읽기 승인13필드를 검증하고 고정 읽기 폴더를 exclusive 생성/fsync한 뒤에만 allowlist 비밀을 메모리로 조회한다. 원본 승인 bytes SHA와 복사본을 결합한다. TMDB4/공개 READ ONLY SQL2/계정HTTP5를 유지하며 시도 receipt fsync 뒤 만료/핀을 다시 확인한다. 계정 driver도 app/private configuration 전에 단일 account-driver 표식을 소비한다. 실패/빈 폴더/부분 기록/키 누락은 영구 소비이고 삭제·재개·자동 갱신하지 않는다.
- **readiness/facts:** 정확한 report/evidence/receipt 집합, claim·승인 bytes·양쪽 manifest/계약/정책, SQL 최초/최종 공개 사실, TMDB 작품3·순서4, 계정16/17·JWT·5개HTTP, type/시각/순서·extra field·중단 표식을 검사한다. pricing/source는30분 신선도를 유지한다. 청구는 역사 $0.95/U0.87 정책과 원래 확인 시각을 사용하며 freshness 재확인이나 현재 청구 인증을 하지 않는다. 실제 pricing/operator/source 확인은 이번에 하지 않았다.
- **paid:** 새 paid24필드·후계v1/v2/v3·부모107/terminal·readiness/facts·정확한 한도/계정/금액·6개 READY·30분 승인을 검증한 뒤 고정 v4 registry를 exclusive 생성/fsync한다. 별도 run.lock/owner/launch/승인 bytes를 결합한 다음에만 OpenAI 키를 메모리로 읽는다. 첫 발송 전 실패도 소비 상태로 남는다. 새 v4 뒤에는 과거 V5의 known_runs/check를 현재 승인 권위로 호출하지 않는다.
- **driver:** Maven/재컴파일/다운로드 없이 봉인된 Java classpath로 실행한다. Java는 private configuration/app 시작 전에 Python gate와 단일 driver-start 표식을 확인한다. 두 번째 시작은 거부한다. hello scope/mode/synthetic flag·계정·owner/launch/승인 SHA를 결합하고 각 dispatch에서도 다시 검사한다. 키는 argv/파일/진단으로 내보내지 않는다. 실제 앱은 고정 MySQL URL·DDL none, 새 방4개만 사용하며 finally에도 신규 방 메시지 수만 관측한다.
- **공통 SDK/receive:** OFFLINE/가짜 APPROVED/향후 실제 APPROVED가 같은 sdk/receive/frozen wire·usage·Lease 합계·분류/저장 본체를 쓴다. 실제 transport는 유효한 real Grant만 받고, 합성 transport는 메모리 factory만 받는다. raw bytes 동일성, 이미 DISPATCHED된 permit, caller 소유·stop 수명을 확인한다. 실제 transport/auth·H2/전용 계정만 다르다. fsync/핀 검사 비용도 원래20초/WEB여유5초에 포함하고 전송 직전 잔여 시간을 다시 계산한다. 검증 결과는 한 gate 호출 안에서만 공유하며 다음 gate/dispatch에는 다시 검증한다.
- **안전 진단:** 기존 순수 진단/첫 거부 권위와 투영→usage→요청 최대→Lease 합계 순서를 유지한다. 전송 진단 확인 후 caller의 확정 usage 거부만 새 V1 최대1행, contractStage 분리·CAPTURED_WIRE는 이번 검증 bytes의 최대값 메타데이터만 뜻한다. 원문 응답/질문/검색어/URL/임의 키·값/예외 메시지·args/비밀은 새 진단에 저장하지 않는다. 앞선 투영 실패/뒤 합계 실패/PASS에는 새 usage 진단0이다.

정확한12개 LIMITS·모델/출력800/배분·20초/900초·6회60초·SDK11+5/재시도0·방4/메시지22·기존 입력/본문/공식 페이지/원문/표본 상한을 바꾸지 않는다. 코드상의 실제 수행 가능성과 실제로 수행한 것은 구분한다.

## 합성 검사와 미검증 사항

새 테스트는 전용 `target/external-research-usage-v6-operational-offline-v1/<32hex>`와 synthetic-only marker를 강제한다. 승인/readiness/facts는 모두 그 안의 합성 fixture이며 실제 승인 경로를 사용할 수 없다. 같은 claim/owner/receipt/expiry/driver-start 본체를 검사하되 모든 원장·소비 기록은 syntheticOnly=true다. actual Claim/collect/private/driver 진입 함수는 Python 회귀의 trap과 socket/winreg/process audit가 차단한다. Java 검사는 메모리 SDK·loopback/H2만 사용하고 실제 Java 모드는 호출하지 않는다.

정상11턴/SDK16/22메시지·두 합성 모드, A1/A4 거부와 null/합계 구분, 늦은 worker/기록 확인 실패/stop 뒤 추가 발송0, 실제 CodeSource, 승인·policy·type·receipt·owner·launch·만료/부분 소비·중복 driver, 읽기/paid 각각 thread·process 경쟁을 검사한다. 링크/별칭 거부는 canonical 경로와 가상 link flag로 검사하며 실제 NTFS 링크 생성/전원 장애 원자성을 인증하지 않는다. 원래 actual107/10폴더·v1/v2/v3·기존39 class/모든 봉인 입력은 그대로 보존한다.

```text
python -B target/external-research-usage-v6-operational-work-20261203/run_offline.py
python -B target/external-research-usage-v6-operational-work-20261203/run_java.py
python -B target/external-research-usage-v6-operational-work-20261203/process_race.py
python -B scripts/external_research_usage_v6_connected.py --prepare
python -B scripts/external_research_usage_v6_connected.py --check
python -B target/external-research-usage-v6-operational-work-20261203/check_preparation.py
```

이 목록은 로컬 합성/준비 명령뿐이다. 실제 실행 명령·승인 예시·임의 미래 시각·실제 READY/facts는 생성하지 않는다. 실행 수·수정·동기화/백업·해시·보존 결과는 AI_PROGRESS와 이번 work의 JSON을 따른다.

실제 네트워크/서비스DB/사용자 비밀/실제 Java 모드·운영 claim·전원 장애·실제 IO 지연에서의20초 성공 여부는 미검증이다. 모든 실제 접근은 별도 새 승인/준비가 필요하며 현재 요청은 그것을 허용하지 않는다. 실제 A1의 과거 첫 원인/status는 여전히 UNKNOWN, $0.95/U0.87/실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING을 유지한다. Eclipse는 F5만 필요하고 사용자 backend/기존 JVM을 재시작하지 않는다.
