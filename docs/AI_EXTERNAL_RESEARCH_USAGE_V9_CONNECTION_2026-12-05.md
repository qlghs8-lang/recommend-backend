# V9 운영 Grant/Session 연결 코드 — 기본 비활성

이번 기능은 독립적으로 승인·claim된 V9 기록을 검증한 뒤 Grant→Lease→transport→Session으로 연결하는 별도 코드다. 기존 frozen/V8/V9 합성 모듈과 준비/실제 증거를 수정하지 않는다. CLI는 인수와 무관하게 V9_CONNECTION_DISABLED이며 실제 실행·준비·승인/claim 생성·수집·서버/Java launcher는 제공하지 않는다. `connect(..., enabled=True)`는 미래의 별도 승인된 운영 caller용 함수이며 이번 작업에서는 호출하지 않는다.

## 권한과 단일 소비

운영 root/cwd는 canonical working checkout만 허용한다. exact V9 EvidenceAuthority와 양쪽 신규 소스 coverage, 별도 신뢰 경로의 prepared bytes SHA가 필요하다. 가짜 root·시계·transport/factory 주입을 운영 분기에 허용하지 않는다. 기존 v1/v2/v3/v4/v6와 현재 독립 v7만 허용하며 v5/미검토 successor를 거부한다. 기존 v1~v4/v6는 부모 SHA 권위로 매번 검증하고 재사용/삭제/재개하지 않는다.

registry-v7/successor.lock은 반드시 별도 승인 경계에서 이미 생성되어 있어야 한다. 이 모듈은 registry 디렉터리나 successor.lock을 생성·보정하지 않는다. 기본 root/인수/claim 정체성을 확인한 뒤 기존 registry 아래 connection-start.lock을 xb/flush/fsync로 배타 작성한다. 이후 freshness/proof 또는 run 생성 전 실패도 연결 시도가 소비된다. 빈/부분 lock을 복구하지 않으며 두 번째 Grant 객체도 거부한다. PAID 디렉터리도 exclusive mkdir하며 이미 있는 run을 복원하는 API는 없다.

처음과 매 SDK에서 준비/읽기·유료 승인→readiness 의미/receipt→facts→claim 결합→원래 fresh 준비/부모/후보 proof→원래 bytes 전체 재읽기→시각/의미 재검사를 수행한다. 원래 PublicReader.inspect_binding과 EvidenceAuthority.verify, frozen exact-type/usage 판정 권위를 재사용한다. Grant 입력 bytes와 연결/owner/activation/driver-start identity가 계속 같아야 한다. 승인 만료·변조/관측 불가·검증 실패는 고정 실패 코드와 소비 상태만 남긴다. source hash 캐시/준비 재봉인은 없다.

## Session과 비밀 경계

Lease는 frozen reserve/dispatch/finish·USD cap/rate/count 권위를 상속하고 새 run.lock/activation/driver-start를 묶는다. 실제 transport 생성 전에 durable 연결/run/owner/driver 기록과 전체 검증을 마친다. 미래 운영 분기는 검증 전후를 통과한 exact 실제 Grant에서만 기존 사용자 환경의 OPENAI_API_KEY와 APP_TMDB_READACCESSTOKEN 두 값만 메모리로 읽는다. DB/JWT/전용 계정 설정은 이 연결에서 조회하지 않는다. 비밀 값/길이/해시·원문·예외 메시지를 출력하거나 파일/argv에 남기지 않는다. 실제 조회/transport 생성은 이번 검사에서 수행하지 않았다.

Session SDK는 원래 wire/kind/date 검사 뒤, reserve 전에 전체 Grant 검증을 실행한다. reserve와 DISPATCHED fsync 뒤 남은 시간을 다시 계산한다. receive는 기존 V8의 scope-free `_receive`/usage 진단·첫 실패 순서를 그대로 호출하며 실제/메모리 transport와 새 Lease의 exact provenance를 별도 확인한다. 응답 수정이나 예외 보정은 없다. control/public은 변하지 않은 공개 입력 bytes·owner/연결/시작/종료 및 현재 승인 시각을 새로 확인하며 실행물 전체 proof는 매 SDK에서 수행한다. 공개 worker는 원래 turn deadline을 줄여 사용할 뿐 새 시간을 만들지 않는다.

gpt-6-luna Standard/store=false, 분류11+웹5 최대16·SDK6/60초·재시도0·턴800/분류544·공유20초(WEB reserve5)/전체900초·내부1.37/새 cap1.50/전체5를 유지한다. 정상 종료도 11턴/16 gate/16호출·원래 한도와 마지막 전체 재검증을 확인한 뒤 COMPLETED_PENDING_HUMAN_REVIEW만 기록한다. 실패/부분 terminal·stopped 파일은 overwrite/repair/retry하지 않는다. 이미 정상 종료된 기록에 stop marker를 추가하지 않는다. 전원 손실 시 directory 영속성은 인증하지 않는다.

## 실행한 검사와 남은 범위

검사는 marked UUID 공개 fixture에서만 exact 새 Grant/Lease/Session과 닫힌 memory transport를 실행한다. 원래 공개 claim/run schema의 false·16/17은 fixture 안에서만 재현하며, 별도 연결/binding/journal은 syntheticOnly=true다. 세션 계정1/2·가속 rate clock은 합성 전용이다. 이 fixture Grant를 실제 transport가 거부하고 canonical reader는 fixture 경로/marker를 거부한다. 기록을 운영으로 복사·승격하는 함수는 없다.

회귀는 기본 비활성, malformed enable/정확 타입/경로/시계, 비밀 조회 이전 검증, claim 보존, 배타 연결/부분 파일/중복·재개/미검토 successor 차단, 매 SDK fresh 권위·wire 우선순서·공유20초/WEB reserve, usage/분류 첫 거부 순서·관측 불가/canary, 조기/정상 종료를 포함한다. 별도 fresh 인수에서는 proof mock 없이 기존 준비/부모/새 무결성 인덱스를 실제로 읽어 11턴과 중단 조건을 검사한다. 결과는 AI_PROGRESS 및 target/external-research-usage-v9-connection-20261205의 결과/보존 보고서에 기록한다. 이는 운영 준비/승인이 아니다.

현재 canonical v7/paid/readiness/preparation을 만들거나 읽지 않았다. 실제 API/TMDB/서비스DB/설정·비밀·계정/청구 조회·실제 claim/예약0이다. 과거 확인0.95/미정산0.89/청구UNKNOWN, currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING을 유지한다. 운영 branch의 성공·실제 지연/cold·새 Grant의 Java driver 연결·독립 준비/읽기/승인/claim 발급·실제 실행은 미검증/미구현이다. 다음 단일 기능은 별도 비활성 Java 운영 driver/launcher 연결 코드이며 실제 실행 계획/호출은 포함하지 않는다.
