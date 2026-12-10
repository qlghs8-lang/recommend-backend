# 계약 거절 진단 및 별도 재시도 실행

2026-11-27 KST. 재시도 코드의 무과금 검증을 완료했다. **기존 실패의 상세 원인은 복원할 수 없으며 실제 재시도 성공은 아직 미확인**이다. 사용자가 새 실행기에 숨김 키를 입력해 실행한 뒤 실제 결과를 검토한다.

## 변경 범위

- `EvidenceContractDiagnostics`는 검증 실패에 서버가 정한 원인 코드와 JSON 경로를 반환한다. 예: `QUOTE_NOT_VISIBLE`, `$.judgments[0].evidence[0].quote`. 예외 메시지·알 수 없는 필드 이름·거절된 값 자체를 진단 문자열에 넣지 않는다.
- 인용/UTF-16 길이/필드 중복/ID/그룹/fingerprint/snapshot/지지 판정 관계를 구분한다. 사전 검사가 통과해도 **원래 `EvidenceUnionPrototype.check`가 최종 수용 여부를 결정**한다. 기존 검증을 완화하거나 모델 선언을 의미 인증으로 바꾸지 않는다.
- `EvidenceRetryEvaluation`/`EvidenceRetryJournal`는 EVIDENCE_RETRY_V1의 별도 실행이다. 원래 실행기·검증기·정책·wire 요청을 그대로 두고 실패분 예약을 포함하는 시작 잔액과 진단을 추가했다. 기존 정책이 실행기 코드와 시작 잔액을 고정하므로 이전 실행을 덮어쓰는 대신 별도 버전으로 만들었다.
- 현재 snapshot이 고정 공개 개발 fixture인 경우에 한해, 계약 거절된 완료 응답 텍스트를 최대 65,536 UTF-16 단위로 `result.json`의 해당 batch `rejectedResponse`에 보존한다. 원장 `responseSha256`과 대조하고 같은 고정 snapshot으로 오프라인 재검사할 수 있다. 성공 배치에는 기존 구조화 판정만 남긴다. API 오류 원문·헤더·키·일반 사용자 대화·refusal 원문·타임아웃 중 미완성 응답을 새 필드에 저장하지 않는다. 이 경로를 제품 대화 로깅으로 사용하지 않는다.
- 같은 원장에 START가 있으면 재개/재실행하지 않는다. 새 경로도 공동 OS 잠금, 강제 저장 후 예약/호출, 실패 시 예약 유지, 재시도 0, 요청 20초/실행 루프 120초, 최대 20호출/출력 4,096 토큰/원시 응답 262,144바이트 제한을 유지한다. 네트워크/사용량/거절/잘림/시간 초과도 중단 사유다. 120초 제한 때문에 전체가 끝나지 않을 가능성도 있으며 자동으로 늘리지 않는다.

[OpenAI 공식 Structured Outputs 문서](https://developers.openai.com/api/docs/guides/structured-outputs)는 JSON schema를 따르는 응답에도 schema로 표현하지 못하는 업무 규칙을 별도로 검증하도록 안내한다. 여기서는 정확한 인용과 후보·그룹 관계가 그 규칙이다. schema/prompt를 추측으로 바꾸지 않았으며, 이번 기능은 상세 원인이 사라지는 진단 문제를 해결한다. 잃어버린 이전 응답을 복원하거나 당시 위반을 해결했다고 주장하지 않는다.

## 비용과 실행 경계

기존 유료 보고서 10개의 예약 $1.1838605와 첫 실행 두 호출의 $0.035831400을 합친 **$1.219691900**에서 시작한다. 새 실행 전/원장 잠금 후/각 예약 전에 원래 가격·양쪽 입력·유료 이력을 검사하고, 첫 실행 결과와 원장 해시/체인/보고서 회계를 대조한다. 새 코드·테스트·스크립트 및 기존 고정 자료 51핀도 양쪽에서 확인한다. 낮은 `CHAT_EVAL_MAX_USD`가 있으면 기존과 같이 더 낮은 세션 상한을 적용한다.

8사례/73후보/20배치 계획 및 wire는 그대로다. 전체 새 예약 proxy는 **$0.352910250**, 전부 예약할 경우 누적 **$1.572602150**이다. 세션 상한 $0.50 및 승인 총액 $3 안이며 실제 청구는 UNKNOWN이다. 미시도 배치는 예약하지 않고 실패/결과 미상 배치는 환불로 처리하지 않는다. 이전 두 호출도 다시 평가할 수 있으므로 그 비용을 차감하지 않는다.

[공식 가격표](https://developers.openai.com/api/docs/pricing.md)를 다시 확인했고 gpt-6-luna/기존 보수적 예약 단가를 유지했다. 기존 가격 검토 만료 시각은 **2026-11-28 21:50 KST**다. 이 시각 이후에는 실행이 차단되며 새 가격/정책 검토가 필요하다. 입력 바이트 proxy와 예약은 실제 청구 상한 인증이 아니다.

| 용도 | 작업본 기준 경로 |
| --- | --- |
| 보존한 최초 실패 원장/결과 | target/evidence-live-20261127/paid |
| 새 재시도 공동 원장/결과 | target/evidence-retry-20261127/paid |
| 무과금 검사/준비 상태/증거 | target/evidence-retry-20261127 |
| 새 정책 | src/test/resources/chat/evidence-retry-v1.json |

Eclipse에서 실행해도 새 유료 원장은 **작업본의 동일한 절대 경로**를 사용한다. 두 실행기를 동시에 실행하지 않는다. 정책/원장/결과를 삭제·초기화해 재실행 제한을 우회하지 않는다. `readiness.json`은 키 읽기 전 준비 기록이며, 실제 호출/결과는 paid 원장과 결과가 기준이다.

## 실행 방법과 현재 상태

준비 상태만 확인하려면 `./scripts/run_evidence_retry.ps1`이다. 기본값은 live=false이며 키를 읽지 않는다. 이미 검토된 실제 재시도는 비공개 PowerShell에서 다음과 같이 실행한다.

```powershell
cd C:\Users\jaehyeon\recommend-backend
.\scripts\run_evidence_retry.ps1 -Run
```

숨김 입력창에 전용 평가 키를 입력한다. 키를 채팅/명령행 인자/저장 파일에 넣지 않는다. 임시로 설정한 키와 실행 마커는 `finally`에서 제거/원상 복구한다. 기존 `run_evidence_evaluation.ps1`은 첫 실행 보존용이며 재시도에 사용하지 않는다.

작성 시점에 재시도 paid 원장/결과는 없고 신규 유료 호출/예약은 0이다. 현재 에이전트 프로세스에는 전용 키가 없어 사용자에게 비공개 새 실행기 실행과 종료 상태만 요청했다. 실제 실행/검토는 진행 중인 후속 작업이며 완료로 표시하지 않는다. 키를 새로 채팅에 요청하지 않는다.

## 실행한 검사

작업본과 Eclipse 각각 Java **68 PASS**, Python **4 PASS**, 실패/오류/건너뜀 0이다. Java는 진단 5+새 원장 8+새 실행기 5+키 미열람 preflight 1+기존 SDK/실행기/합집합/예산 49다. 최초 집중 검사 13개는 이 68개에 포함되며 중복 합산하지 않는다. 실제 모델 정확도나 유료 실행 성공 검사가 아니다.

```powershell
.\mvnw.cmd -o '-Dtest=EvidenceContractDiagnosticsTest,EvidenceRetryJournalTest,EvidenceRetryEvaluationTest,EvidenceRetryEvaluationAcceptanceTest,EvidenceSdkAdapterTest,EvidenceEvaluationRunnerTest,EvidenceUnionPrototypeTest,RuntimeModelBudgetTest' '-DevidenceRetryV1=false' test
python -m unittest scripts.test_evidence_retry_launcher -v
```

합성 loopback에서 20개 교환/UNKNOWN 73, 새 모의 누적 $1.572602150을 확인했다. 위조 인용의 정확한 진단/응답 해시/오프라인 재생, 실패 후 호출 중단, HTTP 429/500 오류 원문 비노출, 잘못된 사용량, timeout 후 예약 유지/늦은 갱신 금지, 이전 이력 변조 거절/가격 만료 차단/낮은 상한을 확인했다. 원장은 강제 저장 실패·잘림/변조·동시 JVM·START 후 재실행 거절을 검사했다. Windows PowerShell과 pwsh의 모의 실행기는 합성 키만 사용해 기본 비활성·임시 키/마커 정리·오류 시 무재시도를 검사했다.

초기 Eclipse 검사 두 명령은 로그 디렉터리가 없어 **실행되지 않았다**. 디렉터리를 만든 뒤 위 Java/Python 검사를 실제 실행해 통과했으며 이 초기 명령을 검사 수에 넣지 않았다. Java loopback 검사는 로컬 소켓이 필요한 실행 권한으로 수행했다. Spring/서비스 DB·React/브라우저·전체 회귀는 실행하지 않았다.

양쪽 준비 상태는 READY_FOR_EXPLICIT_RUN/liveRequested=false/keyRead=false/providerCalls=0이다. 같은 4개 산출물 loopback-evaluation(56,419바이트), journal-fixture-summary(1,235), rejection-replay(3,875), readiness(5,883)의 해시가 일치했다. 실제 실행 후 readiness는 바뀔 수 있다. 검사 영수증과 원래 opt-in 실패 XML은 `target/evidence-retry-20261127/{offline-tests.json,offline-test-reports,prior-acceptance.xml}`에 별도 보존했다.

원래 고정 자료 42개·유료 보고서 10개·제품 9핀/CatalogRationale 및 최초 paid 파일 3개의 해시는 그대로다. 별도 validation24는 해시만 확인하고 질문은 파싱/실행하지 않았다. 사람 0/2·UNJUDGED·applicationEligible=false/meaningCertified=false·과거 오류 3/36·원래 Phase7/실환경 종합 수용/이전 Java 앱 로드 미확인은 유지한다.

Eclipse 새 코드/정책/스크립트 10개와 문서 4개를 선택 동기화했다. 기존 문서 3개는 실행본 `target/evidence-retry-sync-20261127/before`에 백업했고, 무관 작업본 444개/Eclipse 441개를 보존했다. 최종 해시/보존 결과는 `target/evidence-retry-20261127/verification.json`에 남긴다. 테스트 전용 변경이므로 Eclipse F5만 필요하며 백엔드/IDE를 재시작하지 않았다.
