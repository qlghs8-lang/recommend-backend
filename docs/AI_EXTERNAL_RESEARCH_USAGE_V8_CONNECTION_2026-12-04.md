# V8 실행기·준비 검증 연결 — 오프라인 한정

2026-12-04 KST. **별도 후계 구현 / PREPARED_NOT_APPROVED / liveReady=false / paidExecutionApproved=false**. 검사 수·양쪽 준비 SHA·실행 결과는 AI_PROGRESS와 V8 work의 결과 JSON을 따른다. 이 문서는 실제 실행 승인이 아니다.

검증된 명령 생성 모듈을 별도 V8 activation/connected/Java driver에 연결한다. 기존 V7의 실패한 읽기를 수정·재개하지 않는다. V7 소스/바이트코드/준비/index/소비 기록은 불변이다. 공통 명령 모듈은 기존 V7 command 동작을 유지하면서 V8 전용 `successor_command`에 정확한 v8.run/Java V8 클래스 쌍을 둔다. V8 run_driver가 이를 직접 호출하며, Java가 고정 모드 선택 ACK를 남겨야만 종료0을 통과시킨다. DISABLED/ACK 부재의 종료0은 성공이 아니다. ACK는 선택된 모드만 증명하며 계정/대화/AI 성공을 대신하지 않는다.

새 scope는 EXTERNAL_RESEARCH_USAGE_V8, 읽기는 그 READONLY_V1이다. 제안 경로는 read=`target/external-research-usage-v8-readonly-v1`, paid=`target/external-research-usage-v8-approved-v1`, registry=`target/external-integration-paid-registry-v6`로 고정한다. 이전 제안 v5도 생성/사용하지 않는다. 이번에는 실제 read/paid 승인·claim·readiness/facts·예약을 만들지 않는다. 기본 CLI는 비활성이며 실제 경로는 전부 부재여야 한다. 기존 승인이나 조건부 승인을 변경된 실행물에 전용하지 않는다.

## 부모와 불변 조건

부모156은 기존142와 실패한 V7 읽기/승인14다. 새 parent map의 고정 SHA를 검사한 뒤 기존 G7 부모 권위를 다시 검증하고, V7 읽기의 exact set/SHA·승인 bytes/owner 결합·STOPPED_NO_RETRY·DISABLED/계정·readiness 부재를 확인한다. paid 부모는 v1~v4 그대로이며 새 paid 승인은 실패 읽기를 보존한다는 별도 필드 `explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly`에 결합한다. 현재 새 실제 승인을 만들거나 승인 예시를 저장하지 않는다.

V7 읽기는 유료 예약0이므로 기존 U0.89 정책을 해시 입력으로 그대로 유지하며 새 정책으로 덮어쓰지 않는다. 과거 확인$0.95/미정산$0.89/실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING을 유지한다. 청구액/시각/추가 사용을 재질문·조회하지 않는다.

모델·고정 공개 질문/순서·사용량 판정·첫 거부·예외·wire·한도·응답은 보정하지 않는다. gpt-6-luna Standard/store=false, CLASSIFY11+WEB5 최대16, 출력800/분류544·공유20초/전체900초·재시도0·내부 예약최대1.37/제안 할당1.50/전체5를 유지한다. 이 금액은 새 지출 승인이 아니다.

## 준비와 검사 경계

새 Java driver/test만 별도 work/classes에 컴파일한다. 과거 C6 isolated-app/isolated-tests와 공개 jars는 기존 실행 bytes 그대로 사용한다. 새 준비는 양쪽 V7 prepared의 고정 SHA·V7 공개 graph 전체·부모156·V8 소스/driver·명령 모듈/검사/helper·공통 classpath·회귀/명령/JUnit/경쟁/시간 결과에 결합한다. inherited leaf/group을 누락·갱신하거나 임의 입력을 추가할 수 없다. 기존 준비를 재봉인하지 않는다.

fresh proof는 호출마다 전체 bytes·정확한 파일 집합·reparse 경로를 다시 검사한다. 호출 간 캐시0/6초 fail-closed checkpoint/원래 공유20초를 유지한다. 처음 준비 뒤 소스/index/검사 결과를 고쳐 repin하지 않는다. 양쪽 전체 prepared gate 비용과 같은 비용의 frozen SDK 합성 잔여 시간을 별도로 측정한다. OS 지연/실제 API 응답의 실시간 상한이나 성공을 보장하지 않는다.

명령 회귀는 실제 새 A8.run_driver→공통 successor_command→실제 Java V8 main을 사용한다. qualification을 위해 route/artifacts precheck만 mock하고 subprocess 작업 경로·환경을 강제로 임시 폴더와 공개 시스템 값으로 제한한다. 올바른 모드는 canonical 가드에서 private loader/자식 Python/계정 처리 전에 거부되고 잘못된 과거 옵션은 DISABLED를 재현해야 한다. 두 모드/ACK 부재·종료0/기본 비활성을 검사한다. 별도 준비/변조 검사는 mock하지 않은 실제 graph/check를 사용한다.

합성 Session·계정 HTTP/JWT/H2는 새 합성 UUID 경로/메모리 DB만 사용한다. 실제 비밀·계정·서비스DB·TMDB/OpenAI·원문에 접근하지 않는다. 실제 진입 함수 trap과 audit로 구분하고 실제 성공으로 승격하지 않는다. 일반적인 자식 JVM sandbox/전원 장애/계정 접근권/전체11턴 실운영/원문 지지/청구 검증은 미검증이다.

## 동기화와 후속 경계

변경 소스·검사·문서/helper·해시 metadata만 Eclipse에 선택 동기화하고 기존 덮어쓰기 파일을 실행본 target 아래 백업한다. 실제 승인/증거 내용·설정 값은 복사하지 않는다. inherited graph의 양쪽 application.properties는 opaque SHA만 대조하며 파싱/키 해결0이다. 기존 backend/JVM은 재시작하지 않는다.

이번 범위는 연결·오프라인 회귀·새 준비까지다. 별도 실제 실행 요청·새 구체적 승인·유효한 새 읽기/현재 공식 facts 검토 없이는 실제 실행하지 않는다. 사용자의 키/계정/청구 확인은 필요 없다.
