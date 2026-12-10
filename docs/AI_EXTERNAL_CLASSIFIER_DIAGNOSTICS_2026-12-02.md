# 분류 계약 거부의 안전한 진단

2026-12-02 KST. **오프라인 진단 모듈·선택형 Session 추가. 실제 유료 실행/재개 없음.** A3 실패의 실제 분류 JSON은 보존되지 않아 이번 변경으로 그 원인 필드를 복원하지 않는다. 기존 브리지·드라이버·허용 규칙·핀과 실패13파일/전역잠금/$0.29 예약을 보존한다.

## 추가한 동작

`scripts/external_integration_v2_classifier_diagnostics.py`의 `diagnose(response, scenario)`는 기존 frozen `bridge.classifier`를 먼저 호출한다. 승인·거부 결정은 기존 검증기가 유일한 기준이다. 거부된 경우에만 구조를 살펴 고정 코드로 첫 거부 지점을 설명한다. 진단의 파싱/설명 실패는 PROJECTION_UNAVAILABLE로 표시하며 성공으로 바꾸지 않는다.

| 구분 | 진단 예 |
| --- | --- |
| 응답·본문 구조 | OUTPUT_TYPE, OUTPUT_ITEM_KIND, CONTENT_PART_KIND, TEXT_TYPE/TEXT_LIMIT, JSON_DECODE, DUPLICATE_JSON_FIELD |
| 루트·계획 | ROOT_FIELDS, CONSTRAINTS_NOT_EMPTY, COMPOSITION_FIELDS, COMPARISON, SPLIT_AFTER, REQUEST_COUNT |
| 작업·작품 식별 | OPERATION_FIELDS, ROUTE, CONTENT_ID, TITLE_IDENTITY, TITLE_MEDIA, TITLE_YEAR |
| 후속 참조 | FOLLOWUP_TITLE/MEDIA/YEAR, REFERENCE_TURN, REFERENCE_POSITION |

진단 객체는 정확히 `diagnosticVersion, decision, reason, field, observedType, observedEnum, expectedRelation`만 가진다. 필드 이름은 코드에 정한 경로만, 타입은 MISSING/NULL/BOOL/INTEGER/NUMBER/STRING/ARRAY/OBJECT/OTHER만 사용한다. route/media/output 종류는 고정된 허용 enum만 표시하고 다른 문자열은 OTHER로 바꾼다. 실제 제목·연도/참조 숫자·알 수 없는 키 이름·constraints 내용·본문·refusal 사유·reasoning·ID·예외 메시지·문자열 해시/길이는 기록하지 않는다. 예를 들어 합성 A3의 referenceTurn=2는 REFERENCE_TURN/INTEGER/TURN_ONE_INTEGER로 설명한다. **이 예는 과거 실제 A3 출력이 아니다.**

[공식 Responses 문서](https://developers.openai.com/api/reference/resources/responses/methods/create)의 메시지 content는 output_text 또는 refusal이 될 수 있다. 진단은 항목 종류만 구분하고 refusal 본문이나 reasoning 내용을 저장하지 않는다. API/모델/SDK 버전이나 출력 계약을 변경하지 않는다.

## Session과 연결 범위

`DiagnosticSession`은 기존 Session을 상속한다. 한 sdk 호출 동안만 transport를 관찰하고 동일한 원래 바이트를 그대로 돌려준다. 추가 요청·재시도·예산 할당은 없다. frozen sdk가 사용량을 검증한 뒤 분류 거부로 stop할 때만 세션 스레드에서 다음 순서로 기록한다.

`RECEIVED → CLASSIFIER_CONTRACT_DIAGNOSTIC → STOPPED_REVIEW_REQUIRED`

관찰 transport의 네트워크 작업 스레드는 journal을 쓰지 않는다. 호출별 별도 상자는 타임아웃 이후 도착한 결과가 다음 호출의 진단을 덮어쓰지 못하게 한다. finally에서 원래 transport를 복원한다. 사용량 미확인/전송 실패는 분류 진단으로 잘못 표시하지 않으며, 진단 저장 실패도 기존 durable journal 규칙에 따라 중단·예약 유지를 적용한다.

새 Session은 합성 11턴과 인증된 loopback HTTP 경계에 연결해 검사한다. **기존 유료 진입점은 자동으로 이 클래스를 사용하지 않는다.** 과거 핀을 수정하거나 이미 끝난 실행에 새 이벤트를 삽입하지 않는다. 향후 실행이 필요하면 별도 검토된 연결 버전에서 DiagnosticSession을 명시적으로 선택하고 새 파일도 핀에 포함해야 한다. 이 모듈 자체에는 유료 진입점·승인 생성·원장 재개 기능이 없다. 인자 없는 실행은 DISABLED다.

## 검증과 한계

새 테스트는 고정11개와 변형517개에서 기존 검증기의 승인·거부가 그대로 유지되는지 대조한다. private canary를 알 수 없는 키/제목/constraints/route/refusal 등에 넣어 진단과 journal/HTTP 오류 본문에 남지 않는지 검사한다. 합성 A3 거부는 사용량 기록 뒤 세부 진단→중단 순서·예약$0.29 유지·추가 transport 호출0을 확인한다. 별도 합성 11턴은 16요청/$1.37 예약과 원문 검토 대기를 유지한다.

검사 명령은 세 모듈을 선택한다: `test_external_integration_v2_classifier_diagnostics`, `test_external_integration_v2_bridge`, `test_external_integration_gate`. 실행 결과는 AI_PROGRESS와 `target/external-v2-classifier-diagnostics-20261202/final-verification.json`에 기록한다. 처음 새 HTTP fixture가 잘못된 경로를 사용해 실패했으며 실제 브리지 경로 `/v1/responses`로 수정했다. 제품/API/서비스DB/키 조회/실제 새 예약은 0이며 Java와 프런트는 변경하지 않는다.

과거 A3 실제 원인 필드, 관람평/순위/내부영화의 실제 품질, 독립 사람 판정은 여전히 미확인이다. 진단 추가가 분류 실패 해결이나 11턴 통합 성공을 뜻하지 않는다. 다음 단일 작업은 새 진단 Session의 실행 연결 버전을 유료 호출 없이 준비·검사하는 것이다. 기존 승인1회를 다시 사용하지 않는다.
