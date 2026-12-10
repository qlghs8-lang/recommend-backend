# 의미 검증 SDK 어댑터 — 무과금 호환 검사

2026-11-27 KST. 품질 고도화 **4단계 진행 중**. 테스트 전용 SDK 어댑터와 메모리 내 요청/응답 검사를 완료했다. 실제 모델 실행·의미 품질 수용·제품 연결은 완료하지 않았다.

## 구현 범위

- `src/test/java/.../config/EvidenceSdkAdapter.java`: 기존 `openai-java:4.105.0`의 실제 Responses 서비스·직렬화·역직렬화를 사용한다. 설치된 생성 경로는 주입한 메모리 HTTP와 합성 키, 예약 도메인 `evidence-sdk.invalid`뿐이다. 환경 키/서비스 설정을 읽는 live factory, Spring bean, 실행 launcher는 없다.
- `EvidenceSdkAdapterTest.java`: 신규 14검사. 별도 모델 mock 객체를 반환하는 대신 실제 SDK가 만든 HTTP body를 포착하고, 원시 합성 JSON을 SDK로 역직렬화한다. HTTP 소켓을 열지 않는다.
- `src/test/resources/chat/evidence-sdk-adapter-v1.json`: 모델 `gpt-6-luna`, SDK/가격 확인일·출처, 제한·모의 예산, 기존 실행기/계약/개발자료 해시를 고정했다. manifest SHA `2de7214b352316eef72f66ab1c4049ed4554c768d1dfd29e81ff5666c775dbb9`.
- 기존 실행기·질문·배치·fingerprint·정답/실패 이력·제품 코드를 수정하지 않았다. 기존 `LIVE`는 기본 `LIVE_DISABLED`, opt-in에도 `LIVE_ADAPTER_REQUIRED`이며 호출/예약 0이다. 새 어댑터는 이 작업의 합성 리허설에서만 사용했다.

Structured Outputs는 요청한 JSON 구조를 모델 출력에 지정하는 기능이다. 이번 schema는 fingerprint, 허용 ID, 모든 후보/필수 그룹 수, 판단·관계·중심성 enum, 인용/이유 길이와 추가 필드 금지를 명시한다. 원 요청·카탈로그는 별도 user 데이터로 보내고 신뢰하는 instructions와 분리한다. **형식에 맞는 의미 선언은 사실 인증이 아니다.** 기존 서버 계약 검사가 인용·중복·누락·snapshot을 다시 검사하며 `meaningCertified=false`, `applicationEligible=false`를 유지한다.

## 제한·실패·취소

- `store=false`, `background=false`, `stream=false`, Standard/default tier, 도구/이전 응답 연결 없음. 출력 최대 4,096토큰, 요청 최대 20초. SDK 4.105의 동기 builder에는 `stream(boolean)`이 없어 명시적인 추가 body 속성으로 false를 보낸다.
- 전체 SDK body의 UTF-8 바이트/hash를 예약에 묶고 실제 직렬화된 body와 일치해야 한 번만 dispatch한다. SDK 재시도 0; `x-should-retry:true`가 붙은 429/500/503도 메모리 transport 시도 1회다.
- 원시 응답은 SDK parsing 전 262,144바이트로 제한한다. 본문·원래 예외·헤더를 실패 결과에 보존하지 않고 고정 오류 코드만 반환한다. 원시 실패 응답을 artifact에 저장하지 않는다.
- 완료 상태, 모델/tier, 사용량 합계·부분집합·예약/출력 상한을 검사한다. 누락/불일치 사용량은 UNKNOWN으로 남기고 실패한다. incomplete는 잘린 출력으로 전달한다. 거절/실패 상태/도구 출력/빈 출력은 수용하지 않는다. reasoning item 자체는 답변에 포함하지 않는다.
- SDK connect/read/write/request timeout과 별도로 기다리는 스레드에 전체 요청 deadline을 적용한다. 실패하면 어댑터를 닫힌 상태로 바꾸어 후속 호출을 막는다. 시간 초과 시 interrupt를 무시하고 늦게 반환하는 transport로도 반환 상한·취소 요청 전달·후속 호출 금지·예약 유지·늦은 관측 갱신 금지를 검사했다.
- 이는 **대기 종료와 로컬 취소 요청의 검사**다. 실제 TCP/OkHttp 취소 완료, 제공자 작업 중단/미청구를 확인한 결과가 아니다. 영속 재실행 원장과 실제 네트워크 실행 경로는 후속 기능이다.

## 사용량·가격·예약 구분

공식 [모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna)와 [가격표](https://developers.openai.com/api/docs/pricing)를 2026-11-27 확인했다. Standard 짧은 context의 100만 토큰당 input/cached input/output은 $0.10/$0.01/$0.50다. 긴 context의 최대 cache write $0.50와 output $0.75에 지역 처리 10%를 더한 $0.55/$0.825를 **모의 예약**에 사용한다. 일반 input보다 큰 cache-write 요율까지 보수적으로 포함하지만, 이것이 실제 청구 상한을 인증하지는 않는다.

`DryRunLedger`는 기존 승인 $3/누적 예약 $1.1838605의 **사본**이다. 세션 모의 한도 $0.50, 최대 20시도이며 실제 기존 원장/예약을 갱신하지 않는다. 예약 입력 proxy는 `직렬화한 전체 body UTF-8 바이트 + 16,384`, 최대 272,000이다. 실제 tokenizer 계측이 아니다. 동기 journal callback이 예약을 받은 뒤에만 dispatch하며, journal 실패도 호출을 막고 해당 메모리 예약을 유지한다. 실패·타임아웃·사용량 미상에서도 예약을 환급하지 않는다. 독립 어댑터 사이에서도 같은 모의 원장을 공유하면 21번째 시도를 거절한다. 이 callback 검사는 디스크 영속성/동시 프로세스 잠금을 검증한 것이 아니다.

cached input은 input의 부분집합이고 reasoning은 output의 부분집합이다. 합계에 다시 더하지 않는다. 유효 usage가 있는 거절/상태 실패도 사용량은 관측할 수 있지만, 모델/tier가 다르면 이 가격 추정을 적용하지 않는다. 표준 토큰 추정은 cache write/실제 tier·지역 조정을 포함하지 않으며 **실제 청구는 UNKNOWN**이다.

## 실행 결과

양쪽에서 실행한 동일 명령:

```powershell
./mvnw.cmd -o '-Dtest=EvidenceSdkAdapterTest,EvidenceEvaluationRunnerTest,EvidenceUnionPrototypeTest,RuntimeModelBudgetTest' test
```

작업본/Eclipse 각각 **49 PASS / 실패 0 / 오류 0 / 건너뜀 0**: 신규 14 + 기존 실행기 16 + 합집합 계약 16 + 예산 3. 초기의 지원되지 않는 builder 호출, SDK 상태 identity 비교, 빈 필수그룹 0개인 D15의 schema 거절을 수정한 뒤 최종 통과했다. 원래 D15 입력을 변경하거나 새 의미 그룹을 만들지 않았다. 반복 실행 수를 합산하지 않았다.

고정 개발 8사례·73후보·20배치: 20개 메모리 내 SDK 교환, 계약 검사 20, 비어 있지 않은 7사례 전체 범위/빈 1사례, UNKNOWN 73, 실패/미시도 0. 응답은 모두 합성이며 새로운 모델 의미 판정이 아니다.

| 항목 | 결과 | 의미 |
| --- | ---: | --- |
| 모의 신규 예약 | $0.352910250 | SDK body 기반 proxy·최대 출력 예약 |
| 모의 누적 예약 | $1.536770750 | 기존 예약 사본 + 모의 신규 예약 |
| 합성 usage | input 2,000 / cached 400 / output 1,000 / reasoning 200 | SDK decoding 검사; 하위 항목은 중복 가산 안 함 |
| 표준 토큰 추정 | $0.00066400 | 합성 usage 계산; 실제 비용 아님 |
| 실제 신규 유료 예약/외부 제공자 호출 | 0 / 0 | 기존 실제 누적 예약 $1.1838605 불변 |
| 실제 청구·의미 품질 | UNKNOWN / UNJUDGED | 모델 호출·사람 수용 미실행 |

기존 실행기의 합성 비용 단위와 가상 20ms는 이전 정의를 유지하며 USD/실측 성능으로 바꾸지 않았다. 서비스 DB·Spring·React/브라우저·실제 SDK 네트워크·전체 회귀는 실행하지 않았다. 별도 검증 24턴은 해시만 확인했고 내용을 파싱하지 않았다. 독립 사람 0/2, 과거 오류 3/36, 원래 Phase7/실환경 종합 수용 미완료를 유지한다.

## 증거·Eclipse 동기화

작업본/Eclipse의 `target/evidence-sdk-adapter-20261127`에서 독립 생성한 2개 파일이 바이트 단위로 일치한다.

| 파일 | 바이트 | SHA-256 |
| --- | ---: | --- |
| wire-requests.json | 255,773 | `17b13b3db4dace194dd79c0f14ee1b5b63835124ced897533241ab11ff56954a` |
| compatibility.json | 62,245 | `a2fcf7d20de7bc435f3f973c36dab26825c9a269a33a2a7df0047589f5fcfc11` |

코드/manifest 3 + 새 보고서/기존 문서 4 = 총 7파일만 선택 동기화한다. 덮어쓰는 기존 문서 3개는 실행본 `target/evidence-sdk-adapter-sync-20261127/before/docs`에 원본을 보관한다. 기존 무관 427파일·제품/resource 9핀·CatalogRationale·고정 27자료·설정을 해시로 확인한다. 영수증/최종 결과는 작업본 `target/evidence-sdk-adapter-20261127/{sync-code,sync-docs,verification}.json`, 검사 로그는 양쪽 동일 디렉터리에 둔다.

Eclipse에서 **F5 새로고침만 필요**하다. 테스트/문서 변경으로 백엔드·IDE·실행 앱을 재시작하지 않았다.

다음 단일 기능은 고정 개발 평가용 **기본 비활성 live 실행 경로와 영속 비용 예약 원장**이다. 재실행/동시 실행 방지, 신선한 가격·누적 예약 확인, 실제 transport 취소/결과 미상 처리를 준비한다. 이 작업의 자동 후속으로 실제 유료 평가·제품 연결을 시작하지 않는다.

공식 규약 근거: [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Java SDK의 retries/timeouts](https://github.com/openai/openai-java), [reasoning 사용량](https://developers.openai.com/api/docs/guides/reasoning). 이번에는 현재 로컬에 고정된 SDK 소스/동작을 함께 검사했으며 최신 main 코드와 동일하다고 가정하지 않았다.
