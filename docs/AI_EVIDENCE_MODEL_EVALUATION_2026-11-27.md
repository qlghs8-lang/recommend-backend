# 고정 개발 실제 모델 1회 평가 — 중단 결과 검토

2026-11-27 KST. **1회 실행/결과 검토 완료, 8사례 전체 평가는 미완료.** 제품 연결과 의미 품질 수용은 보류한다. 평가 코드·정책·입력·과거 결과는 수정하지 않았다.

- 사용자가 비공개 PowerShell에서 `./scripts/run_evidence_evaluation.ps1 -Run`을 실행했다. Maven 종료 시각은 2026-11-27 22:20:55 +09:00이다. 키를 채팅/보고서로 받지 않았다.
- opt-in acceptance 1개가 24.862초에 실패했다: `STOPPED_CONTRACT_OR_SNAPSHOT_INVALID`. 총 Maven 시간 28.179초는 사용자 터미널 출력이며, 테스트 시간/실패 수는 저장된 Surefire XML과 대조했다.
- 고정 개발 D01/D03/D06/D07/D08/D09/D15/D17의 8사례/73후보/20배치 계획 중 D03-B01 계약 검사 통과, D03-B02 계약 또는 snapshot 검사 거절로 즉시 종료했다. 호출 2, 통과 배치 1, 실패 배치 1, 미시도 배치 18이다. 비어 있지 않은 7사례 중 완전히 평가한 사례는 0이다. D01은 후보가 없는 사례다.
- 후보 단위로 형식 검사를 통과한 판정 4, 거절 배치에 포함돼 사용할 수 없는 후보 4, 미시도 65다. 4/73을 의미 정확도나 추천 성공률로 해석하지 않는다. 자동 재시도/재개/추가 유료 호출은 하지 않았다.

## 확인된 실행 및 비용

| 배치 | 상태 | 입력 | 캐시 입력 | 출력 | 출력 중 추론 | 예약 USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D03-B01 | CONTRACT_CHECKED | 2,285 | 0 | 1,145 | 453 | 0.017876650 |
| D03-B02 | CONTRACT_OR_SNAPSHOT_INVALID | 2,281 | 0 | 1,765 | 831 | 0.017954750 |
| 합계 | 호출 2 / 사용량 확인 2 | 4,566 | 0 | 2,910 | 1,284 | 0.035831400 |

추론 토큰은 출력의 부분집합이며 다시 더하지 않는다. 모델/tier·완료 상태·사용량 검사를 통과한 후 두 번째 응답의 근거 계약 검사 단계에서 거절됐다. 응답 완료는 추천 적합성이나 청구 인증이 아니다. 정상 완료 호출의 `localCallTerminated=false`는 취소 대기 검사를 요청하지 않았다는 값이며, 진행 중 호출을 나타내는 값으로 쓰지 않는다.

승인 총액 $3, 과거 예약 $1.1838605에 이번 두 예약 **$0.035831400**을 유지해 누적 예약은 **$1.219691900**이다. 실제 청구는 **UNKNOWN**이며 예약 금액은 청구 금액이 아니다. 이번 세션 상한 $0.50 및 승인 총액 안이다. 미시도 18개에는 새 예약이 없다. 기존 유료 보고서 10개는 수정하지 않았고 새 원장 예약을 별도로 합산했다. 과거 오류 3/36은 과거 지표 그대로이며 이번 실패를 그 분모에 섞지 않는다.

가격은 실행 전 [OpenAI 공식 가격표](https://developers.openai.com/api/docs/pricing.md)를 확인했고 고정 정책의 유효 기간(2026-11-28 21:50 KST 이전) 안에 실행됐다. 바이트 기반 입력 proxy와 보수적 예약 단가는 실제 청구 상한 인증이 아니다.

## 실패 원인에 관해 알 수 있는 범위

`EvidenceLiveEvaluation.java`는 decode 이후 현재 snapshot 취득과 `EvidenceUnionPrototype.check(...)`에서 발생한 모든 예외를 `CONTRACT_OR_SNAPSHOT_INVALID` 하나로 변환한다. 거절 응답은 본문 없이 SHA-256만 남기며 예외 사유/검증 위치도 기록하지 않는다. **따라서 특정 인용, 길이, ID, 그룹, fingerprint, 판정 관계 또는 snapshot 중 무엇이 거절됐는지는 현재 자료로 확정하거나 재생할 수 없다.** 원인 없는 schema/prompt 수정은 하지 않았다.

이 경로의 snapshot은 고정 공개 fixture를 반환하며 서비스 DB를 조회하지 않는다. 검토 시 양쪽 고정 입력 해시는 일치했다. 이 사실만으로 특정 응답 위반을 추정하지 않는다. 두 번째 배치에 코코(41)가 포함됐지만 판정 본문을 보존하지 않았으므로 지지/오판 여부를 알 수 없다.

`readiness.json`의 READY_FOR_EXPLICIT_RUN/liveRequested=true/keyRead=false/providerCalls=0은 키 읽기 **전** preflight 기록이다. 실행 후 실제 호출/결과는 `paid/journal.jsonl`과 `paid/result.json`을 기준으로 한다. 오래된 readiness를 호출 0/재실행 가능 상태로 해석하지 않는다. START와 END가 있는 이번 원장을 삭제·초기화·재사용하지 않는다.

다음 단일 기능은 **무과금 계약 거절 진단 경로**다. 공개 개발 자료의 합성 위반으로 검증 위치/안전한 원인 코드를 남기는 방식을 검사하고, 필요하면 제한된 공개 평가 응답 보존 정책을 검토한다. 비밀/일반 사용자 대화 원문은 기록하지 않는다. 기존 원장/응답 해시/고정 평가를 보존하며 이 개선만으로 잃은 본문을 복원하거나 이번 결과를 통과로 바꿀 수 없다. 새 유료 실행은 그 작업에 포함하지 않는다.

## 통과한 4판정의 잠정 검토

원 질문은 “가수가 되는 꿈과 가족의 기대 사이에서 고민하는 영화가 보고 싶어.”이다. D03-B01은 기묘한 가족(325), 브레이크 더 사일런스: 더 무비(155), 너의 이름은.(100), 하울의 움직이는 성(146) 모두 INSUFFICIENT_EVIDENCE/UNCERTAIN으로 보류했다. 공개 가시 줄거리에서 각각 가족 사업, 공연/가수, 몸 교환의 꿈, 가족 걱정은 확인되지만 요청한 가수의 꿈과 가족 기대 사이 갈등을 확정하지 않는다는 이유다. 검토한 인용은 모두 해당 가시 필드의 정확한 부분문자열이고 길이/중복 필드 제한도 맞았다.

이 4개 보류 이유에는 공개 근거와 명백한 충돌을 발견하지 않았다. 이는 Codex의 사후 잠정 검토이며 독립 정답/전체 의미 평가가 아니다. 사람 0/2, semanticQuality=UNJUDGED, applicationEligible=false, meaningCertified=false를 유지한다. 별도 validation24는 해시만 확인했고 질문 파싱/실행은 하지 않았다.

## 재현 증거와 보존 검사

유료 실행 결과는 양쪽 checkout이 공유하는 작업본의 `target/evidence-live-20261127/paid`에만 보존한다. Eclipse에 복제하거나 원장/결과를 다시 쓰지 않았다.

| 파일 | 바이트 | SHA-256 |
| --- | ---: | --- |
| paid/journal.jsonl | 7,099 | e6a9fb59fb7f9134538a3e0d5ea16e85966daa2282fd5b5b618055e57f25639b |
| paid/result.json | 13,242 | 8de4385728db76fb9c37c3936a473ee362f1fe9aa0e6a087d4cfed65dec17fcd |

읽기 전용 명령 `python target/evidence-model-evaluation-20261127/review_receipt.py`가 7개 원장 항목의 순서/해시 체인, START/END, 예약→결과 순서, 보고서 일치, 20개 wire/계획/정책/과거 이력 binding, 토큰 부분집합, 금액/상한, 통과한 4판정의 정확한 인용을 확인했다. 결과는 같은 디렉터리 `review-verification.json`이다. 제공자 서명이나 실제 청구를 검증하는 도구는 아니다. 리뷰 스크립트의 외부 호출은 0이다.

양쪽 고정 자료 42개·과거 유료 보고서 10개·제품 코드 9핀/CatalogRationale 해시를 유지했다. 이번 변경은 이 보고서와 AI_PROGRESS/AI_ROADMAP/AI_QUALITY_UPGRADE_PLAN의 문서 4개뿐이다. Eclipse 기존 문서 3개를 `target/evidence-model-evaluation-sync-20261127/before/docs`에 백업한 뒤 4개를 선택 복사/해시 비교했다. 작업본 기존 무관 443개, Eclipse 기존 무관 440개 파일을 보존했다. 자세한 최종 영수증은 `target/evidence-model-evaluation-20261127/verification.json`과 `sync-docs.json`이다.

이번 세션 실제 평가 acceptance는 **1 FAIL**이며 이전 무과금 Java67/Python4 PASS는 과거 구현 검증 이력이다. 이번에 Maven/acceptance를 다시 실행해 실패 기록이나 readiness를 덮어쓰지 않았다. DB/Spring·React/브라우저·전체 회귀는 실행하지 않았다. Eclipse F5만 필요하며 백엔드/IDE를 재시작하지 않았다. 4단계 및 원래 Phase7/실환경 종합 수용/이전 Java 앱 로드 확인은 미완료다.
