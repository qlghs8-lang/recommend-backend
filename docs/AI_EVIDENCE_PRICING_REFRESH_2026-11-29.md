# 가격 검토 만료 차단 확인과 현재 평가 준비 복구

## 2026-11-29 실제 평가 종료·결과 검토

**새 실제 평가가 20/20배치 계약 검사를 완료했다.** canonical 결과는 EVALUATION_COMPLETE_CONTRACT_ONLY, domain=LIVE, API호출20/미시도0/실패0이다. 개발8사례 중 후보가 있는7사례/73후보를 모두 검사했고 D01은 후보가 없는 control이다. 이전 중복 오류 D06-B02도 통과했다. 실제 opt-in acceptance는 **1 PASS**, 테스트200.588초이며 기본 준비/무과금74개와 구분한다. 새 모델 호출/자동 재시도는 더 하지 않았다.

| 사례 | 후보 | SUPPORTED | INSUFFICIENT_EVIDENCE | CONTRADICTED |
| --- | ---: | ---: | ---: | ---: |
| D01 (빈 후보) | 0 | 0 | 0 | 0 |
| D03 | 19 | 1 | 18 | 0 |
| D06 | 12 | 1 | 8 | 3 |
| D07 | 12 | 1 | 11 | 0 |
| D08 | 1 | 1 | 0 | 0 |
| D09 | 16 | 0 | 15 | 1 |
| D15 (장르 control) | 12 | 4 | 8 | 0 |
| D17 | 1 | 0 | 1 | 0 |
| 합계 | 73 | 8 | 61 | 4 |

SUPPORTED는 모델 선언이다. 의미 요청4개(코코41/월•E49/마스크117/프리솔로47)와 장르control4개(364/358/344/379)이며 정확도8/73이나 추천 성공률로 해석하지 않는다. 사람0/2, semanticQuality=UNJUDGED, applicationEligible=false, meaningCertified=false를 유지한다.

사용량은 입력44,150/캐시0/출력29,617이고 추론15,672는 출력의 부분집합이다. 사용량확인20/미상0이다. 이번 예약 **$0.356023250**, 누적 **$1.701286200**, 승인총$3/실청구UNKNOWN이다. 이전 실패 예약을 차감하지 않았다.

읽기 전용 `python target/evidence-single-quote-20261127/review_live.py`는 원장43항목 해시체인/START·END/예약·결과순서/20wire·정책·계획·이력binding/사용량·금액/전후보·정확한인용·evidence최대1을 확인했다. 결과영수증은 해당target의 live-review.json이다. 원장SHA256=6e48f494eb56301981f544bdba1b363e49b76624663395acd98b14eec60f4e59, 결과SHA256=2c7e6ab65d54591ef90d7d542666328cd5cfc9a1c874f330b9d34e4625b05601이며 보존한다. Eclipse에paid원장을 복사하지 않고 같은canonical경로를 공유한다.

사후 Codex 잠정 검토는 다음 문제를 남겼다. D15에서 같은 type=MOVIE/허용장르/공포제외 조건을 만족하는12개 중 첫배치4개는구조화type을신뢰해지지했지만,다음8개는허용인용필드로영화임을증명할수없다며보류했다. 구조조건을서버가이미검사한사실과텍스트인용의역할이혼재한다. 또한 D06의인간존재만으로사람이떠난세계와모순이라고단정한3건(105/160/179)은시간·공간해석상증거강도를독립검토할필요가있다. 이관찰은새정답/라벨/서비스수정으로적용하지않았다. 자료는 target/evidence-pricing-refresh-20261129/provisional-review.json이다.

이번 실행으로 **중복 오류 수정/실제 기술 평가 완료**를 확인했으나 의미 품질 수용/제품 연결/4단계 전체 완료를 뜻하지 않는다. 다음 단일 기능은 서버의 구조조건 검증과 모델의 의미 인용을 분리하는 개발 평가 계약 설계·오프라인 검증이다. 새 유료 실행/제품 연결은 새 요청 없이 시작하지 않는다. 아래 준비·키입력대기 기록은 이번 결과 이전의 이력이다.


2026-11-29 KST. 사용자 완료 알림 후 확인한 실행 상태는 **PRICE_REVIEW_REQUIRED**였다. 단일 근거 평가의 paid 원장/결과는 없고 liveRequested=false/keyRead=false/providerCalls=0이다. **이번 실행은 실제 모델 평가 완료가 아니며 키 입력 전 준비 단계에서 차단됐다.** 차단 당시 readiness는 `target/evidence-pricing-refresh-20261129/blocked-readiness.json`에 보존했다.

## 원인과 변경

기존 가격 검토는 2026-11-28 21:50 KST에 만료됐다. 새 단일 근거 실행기도 과거 평가 실행기의 preflight를 현재 시각으로 호출해 그 만료에 걸렸다. 과거 원장/정책은 재현 가능한 기록으로 보존해야 하므로 해당 정책의 날짜를 덮어쓰지 않았다.

현재 실행기의 **가격 검증과 과거 이력 검증을 분리**했다. 단일 근거 평가의 자체 정책에 현재 가격 검토를 추가하고, 최신 유효기간을 먼저 확인한 뒤 고정 공개 계획/코드/과거 결과를 당시 가격 시각(2026-11-27 14:00 UTC)으로 재검증한다. 이 과거 재검증은 HTTP를 보내지 않는다. 실제 LIVE 호출은 START/각 예약 전에 현재 시각의 최신 가격과 코드·계획·이력 binding을 다시 검사하므로 만료 차단을 우회하지 않는다.

현재 가격 검토는 **2026-11-29 03:06:09 KST부터 2026-11-30 03:06:09 KST까지**다. 미래 검토 시각·만료 시각 도달·0/음수 또는24시간 초과 기간·형식 오류·입력/출력 예약 단가 불일치를 PRICE_REVIEW_REQUIRED로 차단한다. 테스트 기준 시각도 현재 정책에서 읽어, 향후 새 검토를 갱신할 때 테스트 코드의 날짜를 고칠 필요가 없도록 했다.

[공식 OpenAI 가격표](https://developers.openai.com/api/docs/pricing.md)를 확인한 결과 gpt-6-luna Standard의 백만 토큰당 단가는 단기 입력$0.10/출력$0.50, 장기 최대 캐시쓰기$0.50/출력$0.75로 기존 검토와 같다. 보수적인 장기 최대값에 지역10%를 더한 예약 입력$0.55/출력$0.825를 유지한다. 실제 청구는 UNKNOWN이며 이 바이트 기반 proxy 예약은 실제 청구 상한 인증이 아니다.

아직 시작되지 않은 단일 근거 평가의 실행기·테스트·정책3파일만 바꾸었다. maxItems1, 원래 validator, 질문/조건/후보/snapshot,20개 wire/계획, 모델/Standard,요청20초/루프420초/최대20호출/출력4,096/자동재시도0,공동 원장 잠금과 START 재실행 금지는 유지한다. 이전 두 유료 실행 코드/정책/원장은 수정하지 않았다. 현재 단일 근거 paid가 없음을 확인한 후 수정했으며, 시작된 원장의 정책을 바꿔 재개하지 않는다.

## 검증 결과

작업본/Eclipse 각각 **Java74 PASS**, 실패/오류/skip0이다. 기존73개와 새 가격 경계 검사1개(미래/만료/25시간/단가변경/잘못된형식/빈정책·경계2곳)를 실행했다. 실제 실패 응답의 OVERVIEW중복 재현·새 strict근거1개·원래 검증기·20배치 합성 loopback·원장/사용량/timeout도 재검사했다. 합성 UNKNOWN73은 실제 의미 성능이 아니다.

```powershell
.\mvnw.cmd -o '-Dtest=EvidenceSingleQuoteProtocolTest,EvidenceSingleQuoteJournalTest,EvidenceSingleQuoteEvaluationTest,EvidenceSingleQuoteEvaluationAcceptanceTest,EvidenceContractDiagnosticsTest,EvidenceSdkAdapterTest,EvidenceEvaluationRunnerTest,EvidenceUnionPrototypeTest,RuntimeModelBudgetTest' '-DevidenceSingleQuoteV1=false' test
.\scripts\run_evidence_single_quote.ps1
```

양쪽 실제 기본 launcher도 READY_FOR_EXPLICIT_RUN/liveRequested=false/keyRead=false/providerCalls=0으로 복구됐다. 기본 실행기 내부 acceptance 반복은74개에 다시 합산하지 않는다. PowerShell 모의 테스트4개는 이전 구현의 PASS 이력이며 이번에는 스크립트를 변경하거나 모의 검사를 재실행하지 않았다. 서비스DB/Spring·React/브라우저·전체회귀·실제 모델은 실행하지 않았다.

로그/74개 XML/수정 전 소스·정책·문서·차단 readiness·보존 검증은 `target/evidence-pricing-refresh-20261129`에 보관한다. Eclipse 기존 소스/정책3개와 문서3개를 실행본 `target/evidence-pricing-refresh-sync-20261129/before`에 백업하고 관련7파일만 선택 동기화/해시 대조했다. 기존52자료/유료보고서10/제품9핀/CatalogRationale/두paid6파일 및 무관 작업본463/Eclipse460파일을 보존했다. 최종 영수증은 같은 target의 `verification.json`이다.

## 남은 실제 실행

현재 누적 예약 **$1.345262950**/실청구UNKNOWN은 그대로다. 새20배치의 전체 예약proxy **$0.356023250**, 전부 예약할 경우 누적 **$1.701286200**/승인총$3/세션상한$0.50도 유지한다. 이번 갱신 작업의 신규 유료 호출/예약은0이다.

실제 평가 성공은 아직 미확인이다. 유효기간 안에 비공개 PowerShell에서 기존과 같은 새 실행기를 실행하면 숨김 키 입력 후 진행한다. 키를 채팅/명령행 인자/파일에 넣지 않는다.

```powershell
cd C:\Users\jaehyeon\recommend-backend
.\scripts\run_evidence_single_quote.ps1 -Run
```

종료 후 작업본 `target/evidence-single-quote-20261127/paid/{journal.jsonl,result.json}`을 검토한다. Eclipse도 같은 canonical 경로를 공유한다. 기존 두 paid 및 새 START 원장을 삭제/초기화/재개하지 않고, 실패 시 새 호출을 자동 시작하지 않는다. 독립 사람0/2·UNJUDGED·applicationEligible=false/meaningCertified=false·validation24해시만/질문미파싱·과거오류3/36·서비스채택/원래Phase7/실환경종합수용/이전Java앱로드 미확인은 유지한다. Eclipse F5만 필요하며 백엔드/IDE는 재시작하지 않았다.
