# 분류 진단의 오프라인 SDK Session 연결

2026-12-02 KST. `FOLLOWUP_CLASSIFIER_SESSION_OFFLINE_V1` / `OFFLINE_ONLY_NOT_PAID_CONNECTED`. [오프라인 진단기](AI_FOLLOWUP_CLASSIFIER_DIAGNOSTICS_2026-12-02.md)를 별도 SDK Session과 합성 원장에 연결했다. 제품/기존 실행기·판정·준비·유료 증거는 그대로이며 실제 제공자·TMDB·원문·서비스 DB·사용자 비밀·유료 claim/예약은0이다.

## 연결과 경계

새 `followup_classifier_session.py`는 기존 V4의 wire 검증·공유 절대 마감·표준 HTTP 본체·안전 전송/사용량 진단, V3의 classifier·dispatch·참조/출처 계약을 재사용한다. 연결 factory는 메모리 `SyntheticConnection`으로 닫혀 있고, Session은 정확한 합성 transport/새 Lease 타입 및 OFFLINE만 허용한다. 실 TLS factory/운영자 key/승인/서비스 DB를 받는 진입점은 없다.

기본 CLI는 `OFFLINE_SESSION_DISABLED`를 출력할 뿐이다. 명시적 `--offline-bridge`도 현재 checkout의 `target/followup-classifier-session-offline-v1/<32자리 소문자hex>`에만 쓸 수 있다. 실제 paid 경로·경로 우회·기존 폴더 재사용을 거부한다. run.lock은 새 scope·`syntheticOnly=true / SYNTHETIC_NO_PAID_CLAIM`으로 표시한다. 가상 원장의 CLAIMED/$예약 이벤트는 합성 한도 검사이며 새 실제 유료 claim/예약이 아니다.

새 실행 scope와 `protocolScope`는 `FOLLOWUP_CLASSIFIER_SESSION_OFFLINE_V1`이다. localhost 제어 API의 hello만 기존 Java OFFLINE driver와 호환되는 `EXTERNAL_RESEARCH_DIAGNOSTIC_V4` wire 프로토콜을 재사용하며, binding의 `wireProtocol`에 명시한다. 이를 V4 유료 실행 승인으로 해석하지 않는다. Java는 새 scope/OFFLINE/합성/미승인 binding을 확인한 뒤 기존 driver를 OFFLINE 모드로만 호출한다.

시작 binding에는 양쪽 기존 frozen V4 준비 해시, 새 Session/테스트/Java 및 이전 진단기/공개 fixture의 소스7개와 관련 Java bytecode를 묶는다. hello/각 dispatch 전에 같은 해시를 다시 검사한다. 결과 문서와 진행 기록은 실행 입력에 넣지 않는다. localhost capability는 소유 Java 자식 프로세스와 메모리에서만 교환하고 파일에 보관하지 않는다.

## 진단과 중단 순서

1. 기존 질문/종류/날짜/입력 해시/시간 가드를 확인하고, reserve-before-dispatch 원장을 fsync한다.
2. 남은 동일 턴 시간을 다시 계산해 합성 HTTP로 전송한다. 전송/사용량 검증 뒤 RECEIVED를 기록한다.
3. CLASSIFY만 새 `OfflineRecorder`로 기존 가드에 전달한다. PASS는 추가 분류 진단 없이 원래 응답 바이트를 돌려준다.
4. 기존 가드가 거부하면 호출자만 `FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2`를 한 번 기록한 뒤 `CLASSIFICATION_MISMATCH / STOPPED_REVIEW_REQUIRED`로 멈춘다. operation 타입·허용 route·누락/여분 개수 외 원문/임의값은 보관하지 않는다.
5. 진단 원장 쓰기 실패는 `DURABLE_JOURNAL_FAILED`로 멈추며 이미 예약한 합성 금액을 유지한다. 쓰기 전 실패와 쓰기 후 fsync 미확인 실패를 모두 검사했다. 남은 파일을 지우거나 그 실행에서 복구/재개하지 않는다.

중단 뒤 SDK/public/control 재호출은 추가 발송/진단/stop 행을 쓰지 않는다. 타임아웃·동시 중단 뒤 worker가 끝나도 이후 사용량/분류 진단을 원장에 반영하지 않는다. 웹 응답의 UNKNOWN/사용량 실패를 분류 실패로 바꾸지 않는다.

## 실행한 검사

작업본/Eclipse 각각 Python39(신규 Session13+진단18+V3 계약8), Java15(신규 Session2+문맥4+목적별 지침9) PASS, 실패/오류/skip0이다. 초기 Python 합성 요청의 필수 지침 표시 누락과 가짜 시계 불일치, 새 Java 테스트의 Java17 미지원 List 메서드는 이번 새 테스트에서 수정했다. 초기 로그/결과는 작업 증거로 보존했고 기존 제품/가드를 바꾸지 않았다. 최종 코드/입력 해시로 통합 검사를 다시 실행했다.

```text
python -B -m unittest test_followup_classifier_session test_followup_classifier_diagnostics test_external_research_recheck_v3.ContractTests
mvnw.cmd -o -q "-Dtest=FollowupClassifierSessionTest,FollowupClassifierContextTest,ResearchClassifierInstructionsTest" test
```

Python은 각 scripts, Maven은 각 checkout 루트에서 실행했다. SDK/H2 통합 검사는 localhost 허용 권한으로 실행했다. 전체 제품 회귀나 실제 제공자 검증은 실행하지 않았다.

| 합성 흐름 | 검증 결과 |
| --- | --- |
| 정상 고정11턴 | CLASSIFY11+WEB5, dispatch/receive16, finish11, 전송 진단16, 추가 거부 진단0, 합성예약$1.37 |
| 정상 저장/권한 | H2 신규방4/메시지22(A10/B8/C2/D2), 저장·소유자 API 재조회·JDBC 참조 대조, 비소유자 GET/POST404·무인증 POST401·그 요청의 SDK 증가0, Content352 불변 |
| A4 합성 UNSUPPORTED | 분류3+웹1 dispatch/receive4, finish2, 합성예약$0.29, A1/A3 저장·재조회 후 A4 중단 |
| A4 진단/저장 | RECEIVED→진단1→STOP 순서, OBJECT/UNSUPPORTED/누락6/여분0, H2 A4메시지/B0/C0/D0, A4 이후 성공 저장0 |
| 추가 연산 형태 | 합성 null과 media 누락 DETAIL도 동일 거부를 유지하며 각각 NULL, OBJECT/DETAIL/누락1로 구분 |
| 사용량/늦은 결과 | 사용량 없음·timeout·동시 stop에서 분류 진단0, 늦은 worker 뒤 원장 바이트 불변, 재시도/환급 없음 |
| 원장 실패/경계 | 예약 쓰기 실패의 전송0, 진단 쓰기 전/후 실패의 중단·예약 유지·재호출 시 추가 행0, APPROVED/외부 transport/경로 우회/기존 폴더 거부 |

단위 정상 흐름은 socket/자식 프로세스/환경 조회를 차단해도 동작했다. Java 통합 흐름은 실제 애플리케이션·SDK·HTTP/JWT와 H2를 사용하고, 제공자/메타데이터/출처 응답은 전부 합성했다. 기존5개 웹 사례의 OFFLINE 출처 판정은 합성 SAFE_ABSTENTION이며 실제 원문 지지나 모델 의미 분류 개선을 인증하지 않는다.

## 증거·보존·인계

변경 파일은 새 Session·Python 테스트·Java 테스트·이 문서·AI_PROGRESS의5개다. 새 합성 실행의 binding·run.lock·해시 체인 원장·H2 관측/완료 파일은 각 checkout의 새 OFFLINE 경로에 남긴다. 최초 미완성 테스트 입력의 합성 실행도 지우거나 다시 봉인하지 않고, 최종 입력과 일치하는 실행을 구분한다. 기존 V4 paid13/registry-v2 1/읽기20 exact 집합 및 이전 실제 증거/미승인 준비 보존은 별도 확인한다.

양쪽 최종 입력 binding/원장 체인·검사 결과·기존800핀(진행 원본 백업)·이전 진단 bytecode·준비 검사·5파일 선택 동기화/기존1백업·무관 Java338개/설정 보존은 `target/followup-classifier-session-work-20261202/final-verification.json`을 따른다. Eclipse 백업은 실행 프로젝트 `target/followup-classifier-session-sync-20261202/before`다.

다음 단일 기능은 **이 진단을 실제 실행에 반영하기 위한 별도 실행 계획**을 작성하는 것이다. 기존 consumed-v1/v2와 미정산$0.85를 보존하고, 새 단일 후계·전송 연결·최신 읽기/청구·호출/원문/비용 한도를 검토 가능하게 구체화한다. 이번 세션은 실제 연결/새 승인/유료 실행을 만들지 않는다. 과거 A4의 route/객체/원인은 UNKNOWN, 실행 후 청구 UNKNOWN/humanReview=PENDING이다. 사용자 계정/키/백엔드 작업은 필요 없으며 Eclipse F5만 하면 된다.
