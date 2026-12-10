# 고정 개발 평가의 실제 실행 경로·영속 예약 원장

2026-11-27 KST. 품질 고도화 **4단계 진행 중**. 별도 테스트 전용 실제 실행 경로와 영속 원장 구현/무과금 검사를 완료했다. **이번 세션의 실제 제공자 호출·신규 유료 예약은 0**이며, 실제 모델 의미 품질은 UNJUDGED다.

## 실행 경로

`EvidenceLiveEvaluation` / `EvidenceRunJournal` / `EvidenceLiveEvaluationAcceptanceTest`를 `src/test`에 추가했다. 기존 SDK 어댑터·실행기·고정 manifest/평가자료·제품 코드는 수정하지 않았다. 기존 리허설의 LIVE 상태는 여전히 `LIVE_DISABLED` / opt-in 시 `LIVE_ADAPTER_REQUIRED`다. 새 경로는 별도 `EVIDENCE_LIVE_V1` 프로토콜이다.

- 모델 `gpt-6-luna`, SDK `4.105.0`, 고정 개발 8사례·73후보·20배치, 배치 최대 4후보를 유지한다. 입력은 기존 공개 snapshot이며 서비스 DB/회원/비공개 대화를 읽지 않는다. snapshot 계약 검사는 고정 공개 Map에 대한 검사이고 서비스 DB 재조회가 아니다.
- 실제 SDK 요청은 HTTPS `https://api.openai.com/v1/responses`로만 보낸다. redirect·연결 재시도·SDK 재시도는 꺼져 있고 URL/모델을 환경변수로 바꾸지 않는다. Standard/default, `store=false`, `background=false`, `stream=false`, 도구 없음, 기존 strict schema를 사용한다.
- 호출/검증 대기 최대 20초·루프 deadline 120초(준비/디스크 저장/취소 확인 후처리는 별도)·출력 4,096토큰·최대 20시도다. 예약/검토 후 남은 실행 시간을 다시 계산해 호출 deadline을 줄인다. 첫 실패에서 중단하며 미시도 배치를 남긴다.
- 원시 응답을 SDK parsing 전에 262,144바이트로 제한한다. 모델/tier·상태·사용량 합계/부분집합·출력·거절·잘림을 검사한 뒤 기존 fingerprint/인용/전 후보·그룹 범위/snapshot 계약을 재사용한다. 실패 본문·키·원래 SDK 예외/헤더를 결과에 저장하지 않는다.
- 성공한 계약 결과만 공개 근거와 함께 결과물에 남긴다. **형식/인용 검사를 통과한 모델 선언은 의미 사실 인증이나 서비스 채택이 아니다.** `meaningCertified=false`, `applicationEligible=false`, `semanticQuality=UNJUDGED`를 유지한다.

`scripts/run_evidence_evaluation.ps1`의 기본 명령은 읽기 전용 preflight다:

```powershell
.\scripts\run_evidence_evaluation.ps1
```

기본 호출은 Maven에 `-DevidenceLiveV1=false`를 명시하며 평가 키를 읽거나 묻지 않는다. 실제 `-Run` 경로는 먼저 preflight를 실행하고, 필요할 때만 비공개 터미널에서 숨김 입력으로 전용 키를 받는다. Java의 opt-in 플래그와 launcher의 임시 `EVIDENCE_EVAL_LIVE_LAUNCH` 마커가 모두 있어야 키를 읽는다. 임시 키/마커와 작업 디렉터리는 성공·실패 모두 복구한다. 기존 `CHAT_EVAL_MAX_USD`가 있으면 고정 $0.50를 올리지 않고 더 낮은 한도를 존중하며, 전체 고정 계획을 예약할 수 없으면 호출 전에 거절한다.

**실제 `-Run`은 이번 세션에서 실행하지 않았다.** 소스/Eclipse 모두 실제 기본 launcher를 실행해 `READY_FOR_EXPLICIT_RUN`, `liveRequested=false`, `keyRead=false`, `providerCalls=0`을 확인했다. 이는 계정/키/API schema/모델 품질 수용 결과가 아니다.

## 가격·이력 검토

새 `src/test/resources/chat/evidence-live-v1.json`은 17개 코드/공개 입력 핀과 기존 유료 보고서 10개의 해시를 고정한다. 정책 SHA-256은 `4d84c55b4854c0e5d93a3ca4186a44c999a88f87ef3ecc60c3e1ed9f99850315`다.

양쪽 checkout에서 기존 보고서의 최상위 모델/예약 필드만 읽고 나머지 구조를 건너뛴다. 기존 7자리 반올림 규칙으로 예약 합계 **$1.1838605**를 확인하며, 예상 보고서의 변경·누락·같은 이력 디렉터리의 추가 `pilot/live` 결과가 있으면 중단한다. 과거 원본의 부동소수점 표현은 고치지 않았다. 제품 9핀과 별도 검증 24턴 해시도 확인하며, 24턴 내용은 파싱하지 않는다.

[공식 가격표](https://developers.openai.com/api/docs/pricing)를 확인한 정책 유효 기간은 **2026-11-27 21:50 KST부터 2026-11-28 21:50 KST까지(24시간)**다. 이후에는 `PRICE_REVIEW_REQUIRED`로 막고 새 가격 검토가 필요하다. 실제 경로는 잠금 획득 뒤와 각 예약 전에 가격·양쪽 입력·기존 이력을 다시 검사한다. 정책/전체 계획/이력 binding이 달라지면 진행하지 않는다.

예약은 전체 SDK body의 UTF-8 바이트 +16,384를 입력 proxy로 삼고, 100만 토큰당 $0.55/$0.825(긴 context 최대 cache-write/output 요율과 지역 10% 포함)를 사용한다. 실제 tokenizer 계측이나 청구 상한 인증이 아니다. cached input과 reasoning은 각각 input/output의 부분집합으로 검사하며 중복 가산하지 않는다. 실제 청구액은 계속 UNKNOWN이다.

## 단일 영속 원장

두 checkout이 사용하는 canonical 경로는 하나다:

`C:/Users/jaehyeon/recommend-backend/target/evidence-live-20261127/paid/journal.jsonl`

Eclipse에서도 이 경로를 사용하므로 checkout별 원장으로 중복 지출하지 않는다. 이 원장은 **아직 생성되지 않았다**. 무과금 fixture 원장은 별도 TEST 디렉터리에 생성했다.

1. 같은 디렉터리의 `run.lock`에 OS 파일 잠금을 획득하고 실행 동안 유지한다. 같은 JVM의 중복 owner와 별도 JVM의 동시 진입을 거절한다.
2. 헤더는 정책/전체 계획/이력/모든 배치 wire hash·예약액을 묶는다. 순번·이전 hash·현재 hash가 연결된 JSONL event를 append한다. 크기·형식·순서·UTF-8·hash를 재검사하며 빈/잘린/손상된 파일을 자동 복구하지 않는다.
3. `START`와 각 `RESERVE`는 `FileChannel.force(true)`가 성공한 뒤에만 다음 단계로 간다. 예약의 wire hash와 실제 SDK 직렬화 body가 일치해야 네트워크 호출을 시작한다. 저장/flush 응답 실패 시 호출하지 않고 owner를 차단한다.
4. 예약 후 프로세스 중단·응답 미상·결과 저장 실패가 발생해도 예약을 환급하지 않는다. `START`가 있는 실행은 재개/재실행하지 않는다. 전용 키나 checkout을 바꿔도 같은 원장의 시작 기록을 우회하지 않는다.
5. 결과 event는 상태·응답 hash·검증된 usage·로컬 취소 사실만 기록한다. timeout 이후 worker/peer가 늦게 반환해도 원장을 갱신하는 callback이 없다. 결과 report 저장 실패 후에도 예약과 시작 기록은 남는다.

이는 로컬 파일 잠금/flush ACK와 중단 지점에 대한 검사다. 하드웨어 전원 장애·네트워크 파일시스템·악의적인 파일 삭제/재작성에 대한 인증은 아니다. 다른 평가 도구/외부 계정 사용을 통제하는 전역 결제 시스템도 아니다. 기존 보고서 10개와 이 고정 실행 범위의 원장이다.

## 실제 로컬 HTTP 취소

SDK/OkHttp의 실제 loopback 연결로 헤더 수신 뒤 느린 본문을 읽는 상황을 만들었다. 타임아웃/중단 시 활성 OkHttp Call에 cancel을 전달하고, callEnd/callFailed로 로컬 종료를 최대 750ms 확인한다. 후속 호출을 막고 결과 미상 예약을 유지한다. 동기 요청은 연결을 닫는다는 [공식 취소 규약](https://developers.openai.com/api/docs/guides/background#cancelling-a-background-response)을 따른다.

`localCallTerminated=true`는 로컬 HTTP 호출의 종료 사실이다. 제공자 작업 중단/미청구를 뜻하지 않는다. 실제 제공자 TLS·연결·과금·취소 동작은 실행하지 않았으며 결과 미상 상태를 유지한다. background cancel API를 추가 호출하지 않는다.

## 검사·증거

작업본/Eclipse 각각 **Java 67 PASS + Python 4 PASS**, 실패/오류/건너뜀 0이다. Java는 신규 18개(원장 8 + 실제 loopback/가격/상한 9 + 기본 preflight 1)와 기존 49개다. `AcceptanceTest` 1개는 **읽기 전용 preflight만** 실행했다. Python 4개는 Windows PowerShell/pwsh 두 호스트에서 기본/명시 실행·오류·임시 키/마커 복구를 합성 Maven/키로 검사했다. 반복/기본 launcher의 재실행 결과를 중복 합산하지 않았다.

```powershell
./mvnw.cmd -o '-Dtest=EvidenceRunJournalTest,EvidenceLiveEvaluationTest,EvidenceLiveEvaluationAcceptanceTest,EvidenceSdkAdapterTest,EvidenceEvaluationRunnerTest,EvidenceUnionPrototypeTest,RuntimeModelBudgetTest' '-DevidenceLiveV1=false' test
python -m unittest scripts/test_evidence_evaluation_launcher.py -v
./scripts/run_evidence_evaluation.ps1
```

작업본 초기 HTTP 검사 6개는 sandbox의 loopback 생성 제한으로 오류가 났으며, 로컬 연결 권한으로 재실행해 통과했다. launcher 모의 검사 초기에 비밀값을 제외한 환경 allowlist에서 PATHEXT를 빠뜨려 native cmd 실행이 안 되는 문제를 고친 뒤 두 호스트에서 통과했다. 실제 키를 읽거나 유료 경로를 실행해서 해결하지 않았다.

고정 loopback 20배치 계약 검사: 73후보가 합성 UNKNOWN이며 20회 모두 정상, 실패/미시도 0. TEST 원장의 예약 $0.352910250/누적 사본 $1.536770750은 실제 유료 예약이 아니다. 기존 실제 승인 $3/누적 예약 $1.1838605/실청구 UNKNOWN 불변이다. 실제 모델 호출·DB/Spring·React/브라우저·전체 회귀는 미실행이다.

양쪽 독립 생성 결과가 바이트 단위로 일치한다:

| 파일 (`target/evidence-live-20261127`) | 바이트 | SHA-256 |
| --- | ---: | --- |
| loopback-evaluation.json | 55,255 | `d64964922bad47dce24a8bf5ed1859366a1ca1482e9da46129c12c58fbfef902` |
| journal-fixture-summary.json | 1,232 | `0cd2ee8385ae52e6cc03aefe0f21d31d0f29322ec9ef83172099552b893d7cda` |
| readiness.json | 5,879 | `f8aa062237de0f567581aed450bff275371c796058e843f95aad8d68866e1561` |

총 12파일(테스트 Java 5/정책 1/launcher·검사 2/문서 4)을 선택 동기화한다. 기존 문서 3개는 Eclipse `target/evidence-live-sync-20261127/before/docs`에 백업한다. 기존 무관 431파일·고정 32자료·유료 이력 10개·제품 9핀/CatalogRationale·로컬 설정을 보존한다. 동기화 영수증/최종 검증은 작업본 `target/evidence-live-20261127/{sync-code,sync-docs,verification}.json`에 둔다.

**Eclipse F5만 필요**하다. 백엔드/IDE/실행 앱을 재시작하지 않았다.

다음 단일 기능은 고정 개발 8사례/20배치의 **실제 모델 1회 평가와 결과 검토**다. 실행 전 가격 유효 기간·현재 이력/상한·공동 원장·전용 키 준비를 확인한다. 기존 실패·사람 0/2·별도 24턴 미파싱·과거 오류 3/36·서비스 채택/원래 Phase7 미완료를 보존하며, 이 구현 작업의 자동 후속으로 유료 실행이나 제품 연결을 시작하지 않는다.
