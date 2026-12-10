# 실제 중복 근거 오류 수정 — 단일 근거 요청 계약

2026-11-27 KST. **확인된 중복 필드 오류의 요청 schema 수정/무과금 검증 완료. 새 실제 평가 성공은 아직 미확인이다.** 제품 정책과 기존 validator는 바꾸지 않았다.

## 실제 재시도에서 확인한 원인

이전 EVIDENCE_RETRY_V1 실행은 23:23:08 KST에 acceptance **1 FAIL**, 82.33초(사용자 출력/저장 XML)로 끝났다. 호출7/계약통과6/거절1/미시도13이며 통과한 후보23개는 INSUFFICIENT_EVIDENCE18/SUPPORTED1/CONTRADICTED4다. 이 집계는 독립 의미 평가가 아니다.

원인은 `D06-B02`의 월-E(49), 두 번째 그룹의 근거 배열에 `OVERVIEW`가 두 번 나온 것이다. 저장된 진단은 `EVIDENCE_FIELD_DUPLICATE`, 위치는 `$.judgments[3].groups[1].evidence[1].field`다. 이 배열은 같은 필드를 두 번 사용할 수 없다는 기존 계약을 위반한다. 앞선 D03-B02는 이번에는 통과했다. 본문이 없는 첫 실행의 당시 원인은 여전히 복원할 수 없다.

이 재시도의 입력16,008/캐시0/출력12,157(그중 추론6,331), 사용량 확인7/미상0이다. 신규 예약 **$0.125571050**, 앞선 예약을 포함한 누적 **$1.345262950**, 실제 청구 **UNKNOWN**이다. 최초 실행/재시도 원장과 결과를 모두 보존했다. 원장17항목 체인/회계/실패 본문 해시를 읽기 전용으로 확인한 영수증은 `target/evidence-retry-20261127/live-review.json`이다.

## 수정과 범위

- 새 `EvidenceSingleQuoteProtocol`은 후보 전체 및 각 그룹의 `evidence` 배열에 `maxItems=1`을 지정한다. 지시문에도 정확히 가시적인 인용 한 개를 선택하고, 충분하지 않으면 UNCERTAIN으로 보류하도록 명시한다. 같은 배열의 필드 중복은 항목이 두 개여야 발생하므로 이 요청 계약에서 배제된다.
- 서버도 배열당 1개 제한을 재검사한다. 먼저 기존 `EvidenceContractDiagnostics`와 원래 `EvidenceUnionPrototype.check`를 통과해야 하며 기존 인용·길이·후보/그룹·fingerprint·지지 관계 검증은 유지한다. 모델이 schema를 위반하면 실패로 남긴다.
- 응답의 근거를 자동 삭제/병합/재작성하지 않는다. 실제 거절 응답은 그대로 재현해 중복 오류를 확인했다. 테스트 안에서만 한 인용을 사용한 가상 대조 응답이 원래 validator도 통과함을 확인했다. 이 대조는 실제 모델 성공이나 의미 정확도 근거가 아니다.
- 공개 개발 질문·조건·후보·순서·snapshot은 동일하다. 출력 schema/추가 지시문이 바뀌므로 wire/계획 fingerprint는 새로 계산한다. 서로 다른 버전의 결과를 동일 요청 측정으로 합치지 않는다.
- EVIDENCE_SINGLE_QUOTE_V1은 별도 실행기/원장이다. 이전 실행 코드/정책/원장의 핀을 유지하기 위해 별도 버전으로 준비했다. 두 이전 정책을 재검사하고 새 코드/자료61핀 및 직전 paid 결과/원장 해시·체인·예약 합계를 검사한다.

[OpenAI 공식 Structured Outputs 안내](https://developers.openai.com/api/docs/guides/structured-outputs)는 schema 외 업무 규칙의 서버 검증도 요구한다. 이번 수정은 schema를 서버 계약보다 좁히며 의미 판정 기준을 완화하지 않는다. 한 인용만으로 판단하기 어려운 사례는 보류가 늘어날 수 있다.

## 시간·호출·비용 제한

실측7배치/약82초를 고려해 새 실행 루프의 상한을 **120초에서420초**로 조정했다. 요청당20초/최대20호출/출력4,096토큰/원시응답262,144바이트/자동재시도0/실패 후 중단/로컬 취소·결과미상 예약 유지/공동 잠금·START 재실행 거절은 유지한다. 준비/디스크/취소 정리 시간은 루프420초 밖에 더 걸릴 수 있다. 모델 오류·요청20초 초과·의미 근거 부족이 모두 해결된다고 보장하지 않는다.

기존 실패분까지 포함한 시작 예약은 **$1.345262950**이다. 새 전체20배치 예약 proxy는 **$0.356023250**, 전부 예약하면 누적 **$1.701286200**으로 승인총액$3/세션상한$0.50 안이다. 실제 청구는 UNKNOWN이다. 낮은 기존 `CHAT_EVAL_MAX_USD`는 더 낮은 세션상한으로 적용하며 전체계획을 감당하지 못하면 호출 전 차단한다.

[공식 가격표](https://developers.openai.com/api/docs/pricing.md)와 기존 보수적 단가를 유지한다. 가격 정책은 **2026-11-28 21:50 KST**에 만료되며 이후 새 검토가 필요하다. 입력바이트 proxy·예약은 실제 청구 인증/보장된 지출 상한이 아니다.

## 검사와 실행

작업본/Eclipse 각각 **Java73 PASS/Python4 PASS**, 실패/오류/skip0이다. Java는 새protocol5+새원장8+새실행기5+키 미열람preflight1+진단5+기존SDK/실행기/합집합/예산49다. 실제 실패 재현, 두 evidence 경로의 strict maxItems1·원 요청/모델/안전 설정 보존, 다른 두 필드도 거절, 거짓 인용 거절, 빈 그룹 control, 420초/20초 경계, 20배치 loopback, 오류/사용량/timeout/회계/동시JVM/재실행 차단을 확인했다. 최초 컴파일에서 테스트의 checked exception 선언 누락2곳을 수정한 뒤 전체 통과했다. 최초 실패/집중/반복 검사를 중복 합산하지 않았다.

```powershell
.\mvnw.cmd -o '-Dtest=EvidenceSingleQuoteProtocolTest,EvidenceSingleQuoteJournalTest,EvidenceSingleQuoteEvaluationTest,EvidenceSingleQuoteEvaluationAcceptanceTest,EvidenceContractDiagnosticsTest,EvidenceSdkAdapterTest,EvidenceEvaluationRunnerTest,EvidenceUnionPrototypeTest,RuntimeModelBudgetTest' '-DevidenceSingleQuoteV1=false' test
python -m unittest scripts.test_evidence_single_quote_launcher -v
```

PowerShell/pwsh 테스트는 모의 Maven·합성 키만 사용했다. 실제 preflight는 양쪽 READY_FOR_EXPLICIT_RUN/live=false/keyRead=false/providerCalls0이며 유료 호출 없이 준비한다. 원래 opt-in 실패XML과 이번73개 XML/영수증은 `target/evidence-single-quote-20261127/{prior-retry-acceptance.xml,offline-tests.json,offline-test-reports}`에 보존했다. 정확히 재구성한20개 SDK wire도 `wire-requests.json`에 해시 대조했다. 서비스DB/Spring·React/브라우저·전체회귀는 실행하지 않았다.

실제 새 실행은 비공개 PowerShell의 다음 실행기만 사용한다. 키는 숨김창에 입력하며 채팅/명령행 인자/파일에 넣지 않는다. 기본 실행은 키를 읽지 않는다. 임시 키/실행 마커는 finally에서 복구한다.

```powershell
cd C:\Users\jaehyeon\recommend-backend
.\scripts\run_evidence_single_quote.ps1 -Run
```

새 canonical paid 경로는 **작업본 `target/evidence-single-quote-20261127/paid`**이며 Eclipse도 이를 공유한다. 기존 두 paid 디렉터리를 삭제/초기화/재개하지 않는다. 작성 시 새 유료 호출/예약0이며 사용자 비공개 실행 결과를 기다리는 준비 상태다. 실제 결과는 paid 원장/결과를 기준으로 검토하고 readiness의 호출0을 실행 후 값으로 사용하지 않는다.

이전 고정52자료·과거유료10·제품9핀/CatalogRationale·두 paid의6파일을 보존했다. validation24는 해시만 확인하고 질문을 파싱/실행하지 않았다. 사람0/2·UNJUDGED·applicationEligible=false/meaningCertified=false·제품채택/원래Phase7/실환경종합수용/이전Java앱로드 미확인 유지. Eclipse 총14파일 선택동기화/기존문서3백업·무관작업본455/Eclipse452파일 보존 여부는 `target/evidence-single-quote-20261127/verification.json`에 기록한다. 테스트 전용 변경이므로 Eclipse F5만 필요하며 백엔드/IDE는 재시작하지 않았다.
