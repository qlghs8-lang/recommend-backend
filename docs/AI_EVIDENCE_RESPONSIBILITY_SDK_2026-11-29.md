# 분리 계약의 SDK 메모리 교환과 구조 전용 우회

2026-11-29 KST. `EVIDENCE_RESPONSIBILITY_SDK_OFFLINE_V1`은 `src/test`의 별도 어댑터다. 고정된 `openai-java 4.105.0`이 새 분리 계약의 요청을 직렬화하고 합성 응답을 역직렬화한 뒤 로컬 계약 검사를 수행한다. 실제 모델 호출·제품 연결은 없다. 이전 `EvidenceSdkAdapter`와 당시 모의 USD 장부, 단일근거 유료 실행기, `EvidenceResponsibilityContract`는 수정하지 않았다.

## 동작과 경계

- 구조 전용 요청은 원문/조건 binding 및 현재 공개 snapshot을 확인한 후 `SERVER_ONLY_NO_SDK`로 반환한다. SDK client 생성, SDK wire 직렬화, 모의 토큰 예약, 메모리 교환, 사용량 관측을 모두 우회한다. 결과는 `NOT_REQUESTED`, usage는 null이다. SDK parameters/wire를 직접 만들려고 해도 이 모드는 거절한다.
- 의미 요청은 같은 원문·책임 표·서버 검사 영수증·후보 snapshot·fingerprint와 새 schema를 전송한다. `semanticDecision`을 사용하고 모델이 구조 판정 필드를 쓰는 것을 거절한다. schema는 evidence 배열마다 최대 1개를 유지한다.
- model은 저장소에 고정된 `gpt-6-luna`, tier는 default, store/background/stream은 false다. tools/previous_response_id는 설정하지 않는다. SDK 재시도는 0이다. 429/5xx의 재시도 요청 헤더가 있어도 두 번째 교환을 하지 않는다.
- 생성자는 synthetic key와 `.invalid` 주소만 사용한다. 환경/파일의 실제 키를 조회하거나 임의 HTTP client/live URL을 받는 factory가 없다. 어댑터가 소유한 `MemoryHttp`는 SDK wire를 `Responder` 함수에 넘기고 바이트 배열 응답을 돌려준다. 네트워크 socket을 열지 않는다. 테스트 Responder는 공개·합성 데이터만 처리한다.

SDK 역직렬화 성공만으로 응답을 수용하지 않는다. 모델/tier·사용량·응답 상태·메시지 형식/거절을 확인한 뒤, 현재 snapshot을 재확인하고 기존 분리 계약의 정확 인용·fingerprint·전 후보/그룹 범위 검사를 수행한다. Structured Outputs의 형식 제약과 애플리케이션 규칙 검사는 별개이며 거절·미완료·API 오류도 별도로 다뤄야 한다. [공식 Structured Outputs 문서](https://developers.openai.com/api/docs/guides/structured-outputs).

## 상한과 실패 처리

한 어댑터에서 최대 20배치, 배치당 후보 1..4, 출력 허용량 16..4096토큰, 요청별 최대 20초, 의미 요청 합계 196,608 UTF-16이다. 분리 계약 자체의 질문/조건/후보/인용/응답 상한도 유지한다. raw HTTP 응답은 UTF-8 262,144바이트, 추출 텍스트는 65,536 UTF-16 이내다. UTF-16 길이가 작아도 UTF-8 바이트 상한을 넘는 응답을 거절한다. 전체 실행을 위한 별도 loop deadline/영속 원장/live 가격 gate는 아직 없다.

의미 요청의 직렬화 뒤, dispatch 전에 입력 proxy=`wireBytes+16384`와 출력 허용 토큰을 메모리에서 예약한다. 입력 proxy 상한은 요청별 272,000, 합계 `inputProxy + 2*outputAllowance` 상한은 2,000,000 모의 단위다. **USD 예약·실제 토큰 수·가격·청구 상한이 아니다.** 이전 SDK의 오래된 비용 기준을 새 누적 예약으로 복사하지 않는다. 구조 전용 배치도 처리 배치 상한에는 포함하지만 토큰 예약에는 포함하지 않는다.

응답이 없거나 사용량이 잘못되면 usageUnknown으로 남기고 예약을 유지한다. 사용량이 유효한 응답을 받았지만 미완료/거절/로컬 계약 위반이면 알려진 사용량을 보존하면서 결과를 거절한다. cached input은 input의 부분집합, reasoning은 output의 부분집합으로 별도 관측하되 다시 더하지 않는다. 모델/tier가 다르면 사용량을 관측하지 않는다.

실패하면 어댑터를 닫힌 상태로 전환해 다음 호출을 막고, 대기 중 future를 취소한다. 타임아웃 뒤 응답하는 작업자는 사용량이나 결과를 갱신할 수 없다. 동시 진입은 BUSY로 거절한다. 예외에는 안전한 코드만 남기며 raw provider 오류·본문·원래 cause를 노출하지 않는다. 실패 응답을 자동 수정·삭제·병합하거나 재시도하지 않는다.

## 오프라인 검증

새 테스트는 실제 SDK codec으로 다음을 확인한다: 구조 전용 무SDK·무예약, strict schema/wire, 의미 선언의 비인증, 입력/binding/전후 snapshot, 정확 인용/전 후보·그룹 범위, HTTP 오류/재시도 0, JSON/UTF-8/추출 텍스트 상한, 사용량 오류와 부분집합, 미완료/거절/잘못된 출력/다른 model·tier, 무시된 취소/늦은 응답, interruption/close/BUSY, 배치·전체 입력량 상한.

고정 공개 계획 재생은 8사례/20배치/73후보(빈 D01 유지)다. 구조-only 3배치/12후보는 `NOT_REQUESTED`, 나머지 17배치/61후보는 메모리 SDK 응답의 합성 `UNKNOWN`이다. SDK client는 의미 배치에서 1개만 생성한다. 이 결과는 실제 모델의 판단·성능 개선·새 독립 정답이 아니다.

사용량은 모의 input 1,700/cached 340/output 850/reasoning 170이며 17건 모두 known이다. 의미 request 합계는 62,199 UTF-16, 모의 input proxy 427,890/output allowance 69,632다. 이는 실제 API 비용·예약·토큰 사용량에 합산하지 않는다. 외부 provider 호출/새 유료 예약/서비스 DB 쓰기는 0이다. 실제 누적 예약 $1.701286200/실청구 UNKNOWN은 기존 기록을 보존한다.

양쪽 `target/evidence-responsibility-sdk-20261129/{wire-requests,compatibility}.json`은 독립 생성한다. 계약/SDK/테스트 hash와 batch 결과를 기록하며, 사용한 validation24 파일은 hash만 확인한다. 질문 파싱/실행과 Codex 사후 주석의 정답 사용은 없다. 의미품질 UNJUDGED/독립 사람 0/2, wholeRequestVerified/applicationEligible/meaningCertified=false를 유지한다. 이전 paid의 8지지/61부족/4모순도 대체하지 않는다.

명령과 최종 양쪽 테스트 결과·선택 동기화/백업·기존 자료 보존 영수증은 `AI_PROGRESS.md` 및 같은 target의 `verification.json`을 확인한다. 실제 provider의 새 schema 수용/계정 접근/HTTP 취소/의미 행동은 미검증이다.

## 다음 단일 기능

새 분리 계약 전용의 기본 비활성 실제 개발평가 경로를 준비한다. 고정 17의미배치와 3구조 우회, 최신 가격/누적 예약·기존 승인 한도, 별도 영속 원장과 새 계획 binding·재실행 차단을 무과금으로 검증한다. 기존 유료 실행기·원장은 보존한다. 실제 유료 호출과 제품 연결은 자동 후속 작업으로 시작하지 않는다.
