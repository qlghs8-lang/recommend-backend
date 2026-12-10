# V9 기본 비활성 운영 사전점검 — 읽기 전용

이번 기능은 운영 연결 상태를 진단한다. 실제 실행/승인/준비 봉인/claim/예약을 만들지 않는다. 기본 CLI는 `V9_PREFLIGHT_DISABLED`, 명시적 읽기 전용 함수의 결과도 항상 `BLOCKED_NOT_OPERATIONAL`/operationallyApproved=false/liveReady=false다. 파일 존재나 합성 검사 통과를 실행 권한으로 바꾸는 분기가 없다.

## 범위와 권위

고정 V9 contract/semantic/lifecycle Python3·binding/lifecycle Java2만 검사한다. V9 namespace의 현재 소스/검사 목록까지 대조하며 새 미검토 파일이 있으면 관측 불가로 차단한다. 다른 이름/경로의 저장소 전체 구현 부재를 증명하는 진단은 아니다.

기존 lifecycle index164의 bytes SHA `937d5de4ed821ab71ce9d6acf7f21fe951b488fee53d52194ddf7dfc4e4242fd`와 semantic digest `8355df0ccb4de88a901ef32f99d5495b8056145dcf677cee58c56f99b680759c`를 고정하고 매번 fresh file/group proof를 실행한다. 기존 frozen index3940의 고정 bytes SHA와 전체 무결성도 다시 대조한다. 이번 proof는 무결성 검사이며 기존 O8.context의 6초 checkpoint 통과나 새로운 운영 준비 검증을 대신하지 않는다. 기존 권위·파일·bytecode·정책·한도는 수정하지 않는다.

읽기 전용 collector는 working/Eclipse 두 고정 checkout만 허용한다. 소스/기존 index/고정 과거 시간 보고서와 존재 검사 대상만 허용한다. 파일 ID·mode·size·mtime/읽기 상한·component canonical성/symlink/junction/reparse를 검사한다. 기존 graph의 두 고정 설정 파일은 inherited opaque SHA 대조뿐이며 값 파싱/비밀 해결은 하지 않는다. 새 코드/승인/설정은 import·eval·exec하거나 실행하지 않는다. 단순 AST/토큰 관측은 고정 소스 pin이 확인된 버전에 한정한다.

## 고정 진단

V9 scope, registry-v7/successor.lock, V9 run.lock, Python command의 JVM property/class/합성 모드, Python consume→handoff→start write와 Java START→RUN→PRODUCT→FINISH 순서를 대조한다. `MATCH_SYNTHETIC_CONTRACT_ONLY`는 운영 연결 성공이 아니다. 변경/불명 소스는 SOURCE_UNREVIEWED/SOURCE_UNOBSERVABLE로 차단하며 입력 문자열/임의 키/URL/예외 메시지는 출력하지 않는다.

현재 고정 V9 경로에서 관측된 차단 이유는 다음과 같다.

- OPERATIONAL_CONSTRUCTOR_MISSING / OPERATIONAL_GRANT_MISSING / OPERATIONAL_SESSION_MISSING.
- PER_SDK_V9_GATE_UNCONNECTED: 제품 callback은 고정 frozen V8 합성 테스트 helper이며 V9 SDK별 gate가 아니다.
- OPERATIONAL_MODE_MISSING: 새 main은 합성 lifecycle 모드만 제공한다.
- PREPARATION/READ_APPROVAL/PAID_APPROVAL/REGISTRY/RUN/READINESS의 존재 상태. absent/present-unvalidated/unobservable을 구분한다.
- TURN_BUDGET_NOT_PROVEN / EXECUTION_NOT_AUTHORIZED.

준비/승인/registry/run/readiness는 lstat만 사용한다. **존재해도 내용을 열거나 승인 시각·비밀·claim을 조회하지 않는다.** PRESENT_UNVALIDATED는 *_PRESENT_REVIEW_REQUIRED로 보고한다. 누락과 권한/redirect로 관측할 수 없는 상태를 같은 값으로 바꾸지 않는다. 어떤 파일도 생성/수정/삭제하지 않는다. 읽기 전용 API는 보고서 dict만 반환하고 helper만 새 work에 공개 결과를 저장한다.

## 시간 관측의 의미

시간 입력은 양쪽 지난 NORMAL lifecycle 보고서에 각각 고정된 bytes SHA를 대조한 후 BEGIN/START/RUN/FINISH와 전체 소요만 선택한다. 합성 제품/URL/질문/메시지/credential·owner 원문은 투영하지 않는다. 상태/단계/숫자 타입·finite·양수·순서·중복·전체≥합계/최대900초를 검증한다. 출력은 밀리초 올림이며 운영 지연의 상한이 아니다.

과거 전체 합성 시간은 working44.434초/Eclipse45.632초다. 이 값에는 준비·시작/종료 fresh proof5회와 합성 제품 검사가 포함된다. 전체 시간을 공유 턴20초에서 빼거나 gate당 시간을 SDK latency로 간주하지 않는다. perSdkGateMs/providerLatencyMs는 null, coldStability=UNVERIFIED, budgetVerdict=NOT_PROVEN을 유지한다. 잘못된 시간은 TIMING_UNOBSERVABLE이며 값/예외를 그대로 출력하지 않는다. 실제 요청의 gate 배치와 남는 응답 여유는 아직 미측정이다.

과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 청구액/확인 시각/추가 사용을 다시 묻거나 조회하지 않는다. 모델·출력800/분류544·공유20초/전체900초·재시도0·SDK/예산 정책 변경0이다.

## 검사와 다음 단일 기능

새 pure 회귀는 scope/registry/run/property/class/mode/order·변경/미관측/큰 소스·AST 순회 한도·누락/null/falsy/truthy·존재 상태·NaN/Infinity/음수/순서/합계·canary 비노출·비밀 경로 차단·기본 비활성을 검사한다. 실제 read-only 점검은 새 work 결과와 final-verification 및 AI_PROGRESS에 기록한다. 기존 봉인/실제186·이전 합성 증거를 보존하며 Eclipse에는 새 코드·검사·문서/helper·공개 SHA metadata만 선택 동기화한다. Java/제품/실제 Session은 이번에 실행하지 않는다.

다음 단일 기능은 V9 SDK별 권한 검증과 공유20초 경계의 배치를 합성 환경에서 검증하는 기본 비활성 연결이다. 운영 Grant/Session·새 실제 승인/준비 봉인·사전 읽기·유료 실행은 별도이며 아직 없다. 직접 제공할 키/계정/청구 정보는 없다.
