# A4 분류 실패 오프라인 분석과 회귀 설계

2026-12-02 KST. `OFFLINE_ANALYSIS_PASS_NOT_PROVIDER_REPRODUCTION`. 추가 OpenAI/TMDB/원문/서비스 DB 호출·사용자 비밀 조회·예약·유료 claim은 모두 0이다. 제품 코드와 기존 frozen 실행기/계획/준비/실행 증거는 변경하지 않았다.

## 확인된 결론

[V4 실제 실행](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_RUN_2026-12-02.md)의 A4는 HTTP200·완료 사용량을 확보한 뒤 `OPERATION_FIELDS`에서 중단됐다. **기록된 `observedType=NULL`은 원응답의 operation이 null이었다는 증거가 아니다.** V3 가드가 실패한 실제 `op`를 진단 함수에 전달하지 않아 생기는 기본값이다. 모델의 실제 route와 연산 객체 형태는 UNKNOWN으로 유지해야 한다.

`scripts/external_research_recheck_v3.py`의 `expect`와 `ContractError`는 `value=None`을 기본값으로 사용한다. `classifier`의 필수 필드 검사에서는 `expect(type(op) is dict and set(op) == fields, 'OPERATION_FIELDS', 'operation')`만 호출한다. 따라서 연산 객체가 존재하고 타입이 dict여도 실패 시 실제 객체 대신 None이 `diagnostic._report`에 전달된다. 하위 `_report`의 타입 투영은 정상적으로 None을 NULL로 분류한다. 문제는 호출 경계에서 관측값이 사라지는 것이다.

앞선 보고서의 “누락과 명시적 null을 구분할 수 없다”는 한계보다 범위가 넓다. **유효한 다른 route 객체나 DETAIL 필드 집합 불일치도 같은 NULL 진단**이다. 앞선 실행 원문/보고서/원장을 수정하지 않고 이 문서에 해석을 정정한다. 이 진단 손실이 실제 분류 실패를 일으켰다는 뜻은 아니며, 실패 원인을 좁히지 못하게 하는 별도 문제다.

## 실행 증거와 문맥 경로

- 실제 원장38행과 paid13/registry1/읽기20파일의 기존 exact 집합/SHA를 대조했다. A1/A3 `SAVED_AND_RELOADED`, 외부 단일 슬롯1/assistant ordinal1→2, A3 `SAFE_ABSTENTION`, A4 분류 수신·거부·중단을 확인했다.
- A1/A3의 계정16·방31·외부 TV261145 참조/본문/소유권은 승인 실행기가 저장 및 재조회했다. A3 assistant ID162가 최신이고 A1 ID160이 이전이다. 저장 JSON은 `serverLocator`를 제거해 보관하므로 새로 DB에서 locator를 읽거나 원본 attestation을 복원했다고 주장하지 않는다.
- `ChatHistoryStore.prepare`는 소유권 확인 후 최대12메시지/12,000자에서 완전한 턴만 포함하고 현재 질문을 붙인다. 개인 반응/취향 스냅샷을 제거하며 서버 저장 참조를 `AiMessage`에 넣는다. `OpenAiClient`는 assistant를 역순으로 세어 최근 답변을 turn1, 그 전 답변을 turn2로 표기한다.
- 저장된 공개 고정 시나리오 A1/A3와 현재 A4 질문을 조합하면 5메시지/변환 전1,218자다. 이 두 턴은 한도 안에 있으며, 저장 증거와 현재 코드에서 기대되는 슬롯은 각각 `turn=1/2 positions=1..1 source=TMDB_EXTERNAL`이다. 이는 **오프라인 재구성**이며 당시 SDK wire 캡처가 아니다. 개인 스냅샷 변환을 실제 Java 메서드로 재실행하거나 당시 DB snapshot을 복원하지 않았다.
- 실행기의 `/prior`는 최신 소유 슬롯과 완전 일치를 요구하고 그 뒤 분류를 호출한다. A4에서 분류 발송까지 도달한 사실은 이 실행 순서와 일치한다. 다만 실제 classifier 거부는 필드 검사에서 먼저 발생하므로, 그 뒤의 locator 비교를 이번 A4가 통과했다고 말할 수 없다.

## 지침·스키마와 가설의 구분

고정 A4 질문은 `그 작품 넷플릭스 한국 인기 순위 알려줘`다. 현재 `OpenAiClient`에는 일반 실시간 순위 UNSUPPORTED 규칙과, 활성화된 목적만 그 규칙을 재정의하는 예외가 함께 있다. web=true이고 운영자 도메인에 netflix.com 또는 kobis.or.kr/kofic.or.kr이 있으면 한국 box-office/attention 예외를 넣고, 식별 가능한 단일 작품에는 DETAIL을 요구한다. 외부 참조가 있으면 TMDB_EXTERNAL도 동일 DETAIL/ordinal 참조를 지원한다는 문장과 서버 슬롯을 추가한다.

`ClassifierPlan.operationSchema`는 DETAIL뿐 아니라 UNSUPPORTED·CLARIFY 등 여러 route를 허용한다. 따라서 스키마상 적법한 UNSUPPORTED/CLARIFY 객체도 이 고정 A4 평가의 DETAIL 전용 계약에서는 거부될 수 있다. 스키마 준수와 이 시나리오의 의미상 정답은 다르다. 실제 A4가 어느 route를 골랐는지는 기록되지 않았다.

`WebResearchDetailEnrichment.purpose`에는 `인기\s*순위`를 TREND_KR로 선택하는 경로가 있다. 그러나 이번 A4는 DETAIL 배정 전 중단돼 이 경로와 웹 호출을 실제 검증하지 못했다. 분류를 결정적으로 강제하는 새 키워드 우회나 UNSUPPORTED를 DETAIL로 바꾸는 처리는 이번 분석에 포함하지 않는다.

지침 우선순위의 혼동, A3 확인 불가 답변이 후속 판단에 미친 영향, 모델의 잘못된 route 선택은 가능한 가설이다. 원응답·당시 wire가 없으므로 어느 것도 이번 원인으로 확정하지 않는다. 새 유료 호출로 가설을 시험하지 않았다.

## 실행한 오프라인 반례

`target/external-a4-offline-analysis-20261202/replay.py`가 기존 frozen V3 `classifier`를 그대로 호출한다. 응답은 합성 Responses envelope이며 원응답을 복원하거나 대체하지 않는다. socket 생성·자식 프로세스·private lookup은 차단했고, 입력 불변성과 임의 canary 비노출을 확인했다.

| 합성 사례 | 기존 가드 결과 |
| --- | --- |
| DETAIL, 최신 단일 외부 슬롯, position1 | PASS |
| 같은 슬롯 position0 | PASS |
| null 연산 | OPERATION_FIELDS / NULL |
| 문자열 연산 | OPERATION_FIELDS / NULL |
| 객체 `{route: UNSUPPORTED}` | OPERATION_FIELDS / NULL |
| 일반 CLARIFY 객체 | OPERATION_FIELDS / NULL |
| media 필드 없는 DETAIL 객체 | OPERATION_FIELDS / NULL |
| 여분 필드가 있는 DETAIL 객체 | OPERATION_FIELDS / NULL |
| DETAIL 필드 집합에 route RATIONALE | ROUTE / STRING / KNOWN_RATIONALE |
| referenceTurn2 | REFERENCE_TURN |
| boolean position | REFERENCE_POSITION |
| 다른 소유자 locator | SERVER_LOCATOR |
| 오래된 locator | SERVER_LOCATOR |

13사례가 예상과 일치했고, OPERATION_FIELDS 6사례의 7필드 진단은 실제 A4 진단과 같았다. 이는 **여러 입력의 진단 구분 불가능성을 재현한 것**이며 모델의 행동 재현이나 품질 개선 검증이 아니다. 양쪽 `python -B -m unittest test_external_research_recheck_v3.ContractTests`도 각각8개 PASS였다. 제품/Java 변경이 없으므로 Maven·실제 JVM·전체 회귀는 실행하지 않았다.

## 다음 회귀 구현의 인수 기준

다음 단일 기능은 **기본 비활성인 별도 오프라인 V3 후속 분류 진단 보강과 회귀 검사**다. 기존 frozen 파일·준비·paid/registry를 고치거나 재봉인하지 않고 새 sibling 모듈에서 기존 판정을 그대로 호출해야 한다. paid 실행/새 승인 진입점은 만들지 않는다.

| 범위 | 필요한 회귀와 기대 결과 |
| --- | --- |
| 실제 객체 투영 | null/문자열/객체를 각각 NULL/STRING/OBJECT로 구분. 기존 OPERATION_FIELDS 거부 유지 |
| route 투영 | 허용된 UNSUPPORTED/CLARIFY/DETAIL/RATIONALE을 고정 enum으로만 기록. 누락/알 수 없는 문자열은 별도 고정 enum, 원문 출력 금지 |
| 필드 집합 | DETAIL 필수 필드의 누락/여분 개수를 제한된 숫자로 구분. 임의 키/값·제목·ID·질문·모델 원문은 기록 금지 |
| 판정 동일성 | 위13사례 및 기존 거부 행렬에서 기존 가드와 PASS/거부·첫 거부 reason/field 일치. 0/1 단일 슬롯 등 기존 허용 범위 유지 |
| 최신 문맥 | 실제 A1→A3 확인 불가 안내→A4 순서의 공개 고정 5메시지를 SDK loopback fixture로 검사. 두 슬롯/turn1·활성 TREND 예외·strict/store=false/800상한/도구 없음 확인 |
| 활성화 경계 | web=false·TREND 허용 도메인 없음이면 예외 없음. 사용자 문구만으로 활성화/서버 슬롯 생성 불가 |
| 참조 보안 | 소유자/방/최신 assistant/단일 작품/매체·ID·순서·bool/멀티 슬롯 음성 사례, 거부 뒤 저장·후속 호출0 |
| 기록 수명 | 진단은 기존 거부가 확정된 호출자 경계에서만 생성. 중단 후/늦은 worker/중복 진단으로 원장 변경 금지 |
| 비밀 경계 | 예외/임의 route·키·필드값에 canary를 넣어 노출0. 사용자 비밀 조회·서비스 DB·외부 API·유료 claim0 |

이후 지침을 수정할지는 안전 진단과 동일 문맥 loopback 검사 결과를 본 뒤 별도 한 기능으로 판단한다. 합성 fixture가 정답 route를 반환하는 것은 모델 의미 분류를 고친 증거가 아니다. 기존 `ResearchClassifierInstructionsTest`는 단일 과거 assistant 중심으로 예외 삽입을 검사하므로 A1→A3→A4 다중 턴은 추가 범위다.

## 보존·인계

이번 변경은 이 문서와 `AI_PROGRESS.md` 두 개다. 양쪽 준비v2 검사, 기존 보존786핀·paid/registry/읽기 exact 집합·로컬 설정·무관 Java337개, 문서2개 SHA 일치와 기존 진행 문서 백업은 `target/external-a4-offline-analysis-20261202/final-verification.json`에서 확인한다. Eclipse 백업은 실행 프로젝트 `target/external-a4-offline-analysis-sync-20261202/before`다.

확인 누적 $0.95는 과거 사용자 확인값이며 최신 청구를 뜻하지 않는다. 미정산 예약 $0.85/실행 후 청구 UNKNOWN을 유지한다. 이번 호출·비용·저장 증가0, 서버 실행·계정/키 재설정 불필요다. 문서 확인은 Eclipse F5만 하면 된다.
