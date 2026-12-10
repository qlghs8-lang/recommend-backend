# V7 별도 재실행 준비 — V6 소비 상태 보존

2026-12-03 KST. **별도 후계 구현/오프라인 검증 계약 / PREPARED_NOT_APPROVED / liveReady=false / paidExecutionApproved=false**. 이 문서는 실제 실행 승인이 아니다. 실제 결과/검사 수와 준비 SHA는 AI_PROGRESS 및 V7 work의 검증 JSON을 따른다.

사용자는 V6 A1의 HEADERS/TIMEOUT 뒤 “재시도 해줘”라고 요청했다. 이미 소비된 v4/paid/읽기 승인 재개나 기록 삭제로 실행하지 않는다. 기존 v1/v2/v3/v4와 실제142파일을 부모로 삼는 **단 하나의 새 V7/v5 후계**를 별도로 준비하고 구체적인 재실행 범위를 마지막에 확인한다. 새 고정 경로는 registry=`target/external-integration-paid-registry-v5`, paid=`target/external-research-usage-v7-approved-v1`, read=`target/external-research-usage-v7-readonly-v1`이다. 다른 번호/임의 경로/자동 후계 선택을 허용하지 않는다. 준비 중 이 실제 경로·승인·claim/예약/외부 접근은 생성하지 않는다.

## 확인한 V6 결과와 부족했던 검사

V6는 실제 사전 TMDB4/공개 SQL READ ONLY2배치/전용 계정 HTTP5를 통과했으나 A1 CLASSIFY1 DISPATCHED 뒤 HTTP 응답 헤더 대기에서 TIMEOUT, status=null, usage미관측, RECEIVED0/완료0/후속0으로 중단했다. 신규방4개 메시지는 모두0이다. 전송에 남은 budget4485ms·elapsed4492ms·remaining0이 기록됐다. 이전 V5의 USAGE_CONTRACT 첫 조건/status는 복원되지 않았다.

별도 cProfile 측정에서 V6 O.artifacts20.667초 중 fixed 경로 검증 누적16.697초, is_symlink69,262회/is_junction68,590회/resolve9,216회/SHA7,848회가 관측됐다. cProfile 오버헤드가 포함된 별도 실행이며 V6 실제 턴의 독립 span이 아니다. 잔여 시간으로부터 전송 전 약15.5초 사용을 추론할 수 있지만 각 구간의 실제 비용/원격 최종 결과는 미확정이다.

새 합성 시간 회귀는 frozen SDK/Lease/receive를 사용하고 동일 가짜 시계를 caller·HTTP에 공급한다. 두 guard7.75초→전송4.5초, 첫 guard 소진→예약/전송0, 두 번째 guard/dispatch fsync 소진→예약0.02 보존·HTTP0, 잔여4.485초→합성 HEADERS timeout·usage 진단0을 검사한다. 원래 오류/순서/출력/20초를 보정하지 않는다. 별도 순수 Timing Observation은 기본 비활성/메모리만/최대16행·20,000ms 포화·고정 단계/상태만 투영하며 반환 객체·같은 예외·호출 횟수를 유지한다. 기록 불가/clock 오류·late worker/overflow는 원래 연산을 바꾸지 않는다.

## 새 실행물 검증

기존 frozen 파일/manifest/bytecode는 수정하지 않는다. V7는 새 gate/operational/activation/connected와 별도 Java ConnectedCheck/Test를 사용하며 usage·wire·Lease 합계·분류·저장 본체는 같은 frozen 모듈을 그대로 호출한다. SDK의 두 guard 위치·예약/dispatch/fsync/잔여 시간 재계산 순서를 유지한다. 실제와 합성이 같은 본체를 사용하되 정확한 transport/Grant 타입과 scope를 결합한다.

기존 O6.artifacts 권위가 통과한 뒤 실제로 읽은 실행 입력을 계측하고, 추가로 정확한 클래스/격리 리소스/부모 증거 집합을 포괄한 immutable 그래프를 만든다. 최종 새 준비를 만들기 전에 기존 권위를 다시 실행한다. 새 graph는 이전 준비를 재봉인하거나 파일 SHA를 바꾸는 것이 아니다. 기존 Java 실행물·공개 리소스는 이전 격리 app/test의 CodeSource를 그대로 사용하고 새 driver만 새 V7 work/classes에 컴파일한다. 실행 중 Maven/재컴파일/다운로드0이다.

각 실제 gate 호출은 다음을 새로 검사한다. **호출 간 성공/해시/경로 캐시는 없다.**

1. 양쪽 V7 index bytes/manifest 결합과 고정 source/bytecode/정책/계약/검사 입력을 확인한다.
2. 같은 호출 안에서 중복 조상 경로를 하나의 component 집합으로 구성하고, 시작과 끝에 각 component의 fresh lstat로 모든 reparse point(심볼릭 링크·junction 포함)를 거부한다.
3. 파일 집합을 해시 전후 두 번 열거하고 각 파일 bytes를 새로 SHA256한다. 파일 별칭은 canonical 부모 경로와 실제 directory-entry 이름의 결합으로 거부한다. 부모의 canonical 확인을 같은 호출 안에서 공유할 뿐, 파일/링크 검사나 SHA를 생략하지 않는다.
4. 공통 검증 후 새 context 안의 검증된 부모/정책 결과만 그 한 gate에서 재사용한다. 다음 gate/dispatch에는 전체 검증을 다시 수행한다. JSON은 읽은 bytes를 index와 대조해 파싱한다.
5. 실제 graph 검증의 각 단계/읽기 chunk에서 monotonic6초 경계를 확인하고 초과 시 fail closed한다. 이는 기존 공유20초를 늘리는 정책이 아니며 OS 호출 자체의 실시간 지연 상한을 인증하지 않는다. 고정 전체900초/WEB여유5초/재시도0도 유지한다.

초기 fresh graph는10.333초로 부족했으며, 중복 OS 조회를 줄인 후 별도 측정은3.896초였다. 이는 실행 성공 보장이 아니다. 양쪽 전체 prepared gate 측정·현실적 guard 비용의 합성 SDK 회귀가 추가로 통과해야 실제 승인 검토가 가능하다. 준비 뒤 검사 결과/소스/index를 고쳐 자동 repin하지 않는다.

원래 그래프가 포함하던 양쪽 `src/main/resources/application.properties`는 **값을 파싱하지 않는 opaque SHA 입력**으로만 같은 식별을 유지한다. 로컬 설정을 출력·복사·수정하지 않는다. 그 밖의 .env/.key/비밀 폴더는 proof 입력에서 거부한다. 공개 증거 내용이나 비밀을 Eclipse에 복사하지 않으며, 필요한 해시 인덱스/부모 원장 식별 메타데이터만 동기화한다.

## 부모·예산·새 승인

부모142 = 원래107/10폴더 + V6 읽기22 + V6 paid13이다. 고정 증거 폴더는13개이며 읽기/paid 승인 root 파일2개를 따로 포함한다. 네 registry의 launch/owner/승인/terminal·원장 chain과 exact set/SHA를 보존한다. v4의 REMOTE_OUTCOME_UNKNOWN 및 새 예약0.02를 환급·미과금·성공으로 표시하지 않는다.

V6의 과거 U0.87 정책 파일을 불변 보존하고 별도 V7 정책이 그 SHA와 V6 예약0.02/journal SHA를 결합해 **U0.89**를 유지한다. 과거 확인B0.95/원래 수신 시각/실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED를 그대로 사용한다. 청구액/시각/추가사용 재질문·조회0이다. 새 할당 제안1.50/내부 최대1.37/전체5.00은 유지한다. **0.95+0.89+1.50=3.34≤5.00**은 역사 정책 산술이며 현재 잔액/실제 청구 인증이 아니다.

read 승인13필드는 기존 이름을 유지하되 새 V7_READONLY scope·양쪽 새 prepared·계약/부모142/정책 SHA·4/2/5·새30분 유효기간에 결합한다. paid24필드는 기존 이름 중 `explicitSuccessorOfConsumedV1V2V3`만 `explicitSuccessorOfConsumedV1V2V3V4`로 바꾸고 새 scope·부모v1/v2/v3/v4·U0.89·새 read/facts·양쪽 준비·새30분 승인을 결합한다. unknown key/type/bool-int/부분 소비/미검토 후계/만료·미래·naive 시각/변경된 한도·계정·금액을 거부한다.

실제 읽기/paid는 canonical 작업본만 허용한다. 새 read exclusive mkdir/fsync와 승인 bytes/owner 결합 뒤에만 필요한 TMDB/JWT/전용 계정/DB 설정을 메모리로 조회한다. 새 paid 공개 검증→v5 exclusive claim/fsync→새 run.lock/owner/launch 결합 뒤에만 OpenAI 키를 메모리로 조회한다. 실패/부분 기록/키 누락·첫 발송 전 중단도 소비이며 삭제·재개·자동 재시도하지 않는다. Eclipse는 실제 claim 전에 거부한다.

## 실제로 별도 승인할 범위

실제 실행 승인은 이 준비·검사·시간 예산 결과가 구체적으로 확인된 후에만 요청한다. 그 범위는 원래 고정11턴/CLASSIFY11+WEB5최대16·gpt-6-luna Standard/store=false/턴 공유800·20초/전체900초/SDK6회60초·retry0이다. 사전 TMDB4/공개SQL READ ONLY2배치/계정HTTP5, 새 방4·메시지22, 제품 TMDB33/공식 제목4/수동 고유URL15·사례3을 유지한다. 기존 계정16/17·과거 방/대화·DDL을 변경하지 않는다. 모델/출력/질문/예약/응답을 보정하지 않는다.

전송 목적지와 데이터·비밀 사용은 [V6 실제 검토 문서](AI_EXTERNAL_RESEARCH_USAGE_V6_READONLY_RUN_2026-12-03.md)와 같으며 승인 관계/새 부모142/정책U0.89·실행물·경로만 이 문서의 새 V7로 결합한다. OpenAI에는 고정 공개 테스트 질문·규칙·공개 작품 정보·이번 새 테스트 대화만, TMDB에는 고정 공개 검색/ID와 TMDB 토큰만, 전용 계정 자격증명/JWT·DB 인증은 로컬 검사 앱/DB에만 사용한다. 새 비밀 값 제출은 요청하지 않는다.

목적별 allowlist/원문 수동 지지 확인·안전한 abstention·각 웹 저장 뒤 다음 발송 대기를 유지한다. 공개 공식 모델·요금·sourceReview 사실을 새30분 범위로 확인해야 하며 humanReview=PENDING이다. 전체 원문 접근/주장 지지/실제11턴 성공/계정 접근/실제 청구는 합성/준비 통과로 인증하지 않는다. 같은 timeout/usage/분류/저장/권한/원문/시간 실패는 그대로 전체 중단한다.

기본 CLI는 비활성이다. 이 준비 과정에서 실제 read/paid 승인 샘플·임의 READY/facts·claim·예약을 만들지 않는다. 모든 합성 fixture/원장은 새32hex 전용 폴더와 syntheticOnly=true로 실제 경로와 분리한다.
