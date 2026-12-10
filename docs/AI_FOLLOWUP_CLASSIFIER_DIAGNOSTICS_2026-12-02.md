# 오프라인 V3 후속 분류 진단 보강

2026-12-02 KST. `FOLLOWUP_CLASSIFIER_DIAGNOSTICS_OFFLINE_V1` / `OFFLINE_ONLY_NOT_LIVE_CONNECTED`. [A4 분석과 회귀 설계](AI_A4_CLASSIFIER_OFFLINE_ANALYSIS_2026-12-02.md)를 구현했다. 기본 진입은 비활성이며 실제 전송·사용자 비밀 조회·서비스 DB·유료 실행/예약·기존 원장 쓰기 경로는 없다.

## 변경과 계약

새 `scripts/followup_classifier_diagnostics.py`의 `diagnose`는 frozen V3 `classifier`를 먼저 호출하고 그 판정을 그대로 따른다. 기존 파일을 고치거나 기존 응답을 보정하지 않는다. 기존 PASS/거부와 첫 reason/field/expectedRelation을 유지하면서 별도 진단 version2를 반환한다.

| 필드 | 허용 정보 |
| --- | --- |
| operationObservation | OBSERVED / UNAVAILABLE / NOT_APPLICABLE |
| operationType | NULL/STRING/OBJECT 등 고정 타입 enum, 원문 값 없음 |
| operationRoute | 현재 제품의 허용 route enum 또는 MISSING/NULL/UNKNOWN/NOT_OBJECT/UNAVAILABLE |
| missingDetailFields | DETAIL 필수7필드의 누락 개수0~7 또는 null |
| extraDetailFields | 여분 개수0~8, 8 이상은8로 포화, 또는 null |

이 개수는 기대 DETAIL 형태와의 차이이며 CLARIFY/UNSUPPORTED 자체의 제품 스키마 위반을 뜻하지 않는다. 임의 필드 이름·값·route 문자열·작품 제목/ID·질문·응답/예외 본문은 진단에 넣지 않는다. 고정 reason/field/expected도 allowlist를 통과해야 한다. 관측 파싱은 최대64 output항목/64 content파트/32,000자를 허용하며 한도/파싱 실패 시 UNAVAILABLE로만 표시한다. 관측 한도 때문에 기존 PASS를 거부로 바꾸지 않는다.

`OfflineRecorder`는 명시적 `enabled=True`일 때만 동작하는 메모리 검사 경계다. 권위 있는 가드가 거부한 **호출자 스레드**에서만 진단을 한 번 기록하고 같은 예외 객체를 다시 던진다. 거부/stop은 terminal이며 후속 classify를 막는다. 실행 중 중복 호출·다른 스레드의 게시·오래된 token·중단 뒤 늦은 결과를 기록하지 않는다. PASS는 진단 없이 invocation을 닫고 다음 로컬 검사를 허용한다. 외부 호출·저장·SDK 재요청을 수행하지 않으며, 실제 Session/paid 원장에는 아직 연결하지 않았다.

기본 CLI는 `OFFLINE_DIAGNOSTICS_DISABLED / actualProviderCalls=0 / newPaidClaims=0`을 출력한다. `--live`나 승인 실행 진입점은 제공하지 않는다. 이 모듈을 추가한 사실은 기존 V4 실행기를 활성화하거나 소비 슬롯을 재사용하게 하지 않는다.

## 공개 문맥 fixture와 SDK loopback

`src/test/resources/chat/a4-followup-public-context-v1.json`은 이미 승인 실행에서 보관한 **공개 고정 시나리오** A1/A3의 user/assistant text와 현재 A4 질문을 조합한 5메시지/1,218자 fixture다. 두 assistant의 서버 참조 메타데이터는 기존 공개 TMDB/저장 검증 증거에 따라 재구성했다. 출처 저장 파일의 SHA 두 개, `providerWireCaptured=false`, `modelResponseSynthetic=true`를 명시했다. 계정/방/메시지 ID·로그인 정보·개인 대화는 fixture에 넣지 않았다. 당시 SDK 요청 또는 실제 실패 응답을 복원한 자료가 아니다.

새 `FollowupClassifierContextTest`는 실제 Java SDK를 localhost 합성 응답 서버에만 연결한다. Spring 부팅/계정/서비스 DB·실제 제공자 접속 없이 다음을 검사한다.

- 5개 입력 본문 일치, `turn=1/2 positions=1..1 source=TMDB_EXTERNAL`, 최신 단일 참조의 position0/1 수용과 모의 외부 상세 배정.
- 활성 flag/목적별 도메인에 따른 한국 화제성 예외, strict schema/store=false/출력800상한/도구 없음. 넷플릭스·KOBIS·KOFIC 허용과 관람평 전용 도메인·web=false 비허용을 구분.
- 사용자/과거 본문의 위조 슬롯/활성화 문구가 서버 참조나 설정을 만들지 않음.
- 스키마상 적법한 합성 UNSUPPORTED/CLARIFY가 그대로 파싱되며, 외부 DETAIL이나 개인/카탈로그 조회로 자동 변환되지 않음.

Java의 응답은 정답을 정해 둔 합성 자료다. 요청 구성·파싱·배정 경로 검사이며 모델이 A4를 올바르게 분류한다는 인증이 아니다. `ChatHistoryStore.prepare`의 실제 DB snapshot/개인정보 변환을 이번에 실행한 것도 아니다. 과거 A4의 실제 route/객체 형태/모델 선택 이유는 여전히 UNKNOWN이다.

## 검사 결과

작업본/Eclipse 각각 Python26(신규18+기존 V3 ContractTests8)·Java13(신규4+기존 목적별 지침9) PASS, 실패/오류/skip0이다. Python에는 26연산×11참조 조건의 286조합으로 기존 가드와 PASS/거부·첫 reason/field를 비교하는 검사와, 서로 다른6형태 구분·0/1 위치·A2 명시 첫 위치·소유자/방/매체/ID/복수 슬롯·입력 불변·canary·기록 수명·관측 실패/한도 검사가 포함된다. 새 순수 진단/기록 검사는 네트워크/자식 프로세스/환경 조회를 차단해도 동작한다.

실행 명령은 다음과 같다.

```text
python -B -m unittest test_followup_classifier_diagnostics test_external_research_recheck_v3.ContractTests
mvnw.cmd -o -q "-Dtest=FollowupClassifierContextTest,ResearchClassifierInstructionsTest" test
```

Python은 scripts 디렉터리, Maven은 각 checkout 루트에서 실행했다. 최초 작업본 Java 샌드박스 검사는 localhost 소켓 `Permission denied: connect`로 13오류였고 별도 보존했다. 적정 권한으로 동일 로컬 검사에 통과했으며 권한 문제를 제품 결함이나 실제 API 실패로 해석하지 않는다. 외부 모델·TMDB·원문 URL·서비스 DB/계정·사용자 비밀·새 유료 claim/예약은0이다. 전체 제품 회귀/실제11턴을 재실행하지 않았다.

## 보존과 다음 작업

변경 파일은 Python 모듈/테스트·Java 테스트·공개 fixture·이 문서·AI_PROGRESS의6개다. 양쪽 frozen V4 준비/source/bytecode 검사와 기존790핀(진행 문서 원본은 백업), 과거 paid/registry/읽기 exact 집합·로컬 설정·무관 Java337개 보존, 선택 동기화/기존1개 백업·6파일 SHA 일치·검사 결과는 `target/followup-classifier-diagnostics-work-20261202/final-verification.json`에 기록한다. Eclipse 백업은 실행 프로젝트 `target/followup-classifier-diagnostics-sync-20261202/before`다. 준비 manifest를 다시 생성하거나 과거 진단/원장을 수정하지 않는다.

다음 단일 기능은 새 진단기를 **별도 OFFLINE SDK Session 경계에 연결**해 고정11턴 정상·A4 거부·늦은 worker·진단 기록 실패의 합성 원장/중단 계약을 검사하는 것이다. 기본 비활성과 기존 판정을 유지하며 실제 TLS/승인/paid 실행에는 연결하지 않는다. 이후 실제 실행은 새로 검토할 별도 범위다.

미정산 예약$0.85/실행 후 청구 UNKNOWN/humanReview=PENDING은 그대로다. 현재 제품 응답은 바뀌지 않았고 백엔드를 시작할 필요도 없다. Eclipse F5로 파일을 갱신하면 된다.
