# 관측형 재평가 경로 준비 — 2026-11-30 KST

기본 비활성 별도 `SEMANTIC_BOUNDARY_OBSERVED_V1`을 준비했다. 이번에는 실제 provider 호출·런타임 키 조회·새 실제 예약·DB 쓰기를 하지 않았다. 기존 중단 평가를 이어 실행하지 않았으며 원래 runner/launcher/정책/고정plan/유료19파일을 보존한다. 실제 과거 timeout 원인을 소급해서 알아낸 작업은 아니다.

## 대상과 예산

이미 선언 검사가 완료된 D03 5요청/19후보는 제외한다. 결과 불명 D06-B01 4후보와 미시도11요청/38후보를 **새 계획 12요청/42후보**로 묶었다. 원래 compact wire/protocol/질문/후보/스키마/fingerprint를 그대로 사용한다. 실행 관측 프로토콜과 원장 경로만 분리한다.

| 항목 | 값 |
|---|---:|
| timeout 예약을 포함한 기존 누적 예약 | $2.165221650 |
| 새 계획 계산상 최대 추가 예약 | $0.338833550 |
| 실행한다면 계산상 누적 최대 예약 | $2.504055200 |
| 세션 상한 / 기존 누적 승인 한도 | $0.50 / $3 |
| 이번 실제 추가 예약 / 실제 호출 | $0 / 0 |

요청20초·전체420초·출력4,096토큰·자동재시도0을 유지한다. 단순 상한 증가를 하지 않는다. 새 계획도 한 번 시작하면 자동 재개하지 않는 별도 canonical `target/semantic-boundary-observed-20261130/paid` 경로만 사용한다. Eclipse에서 실행해도 실제 원장은 작업본 한 곳이다. 예약을 강제 기록한 뒤 전송하고 timeout/오류에서 환급하지 않는다. CHAT_EVAL_MAX_USD는 $0.50 이하로 낮출 수 있으며 전체 계획보다 작으면 실행 전에 거부한다. 변경된 ceiling과 기존 불변 plan이 다르면 덮어쓰지 않고 차단한다.

공식 [가격 표](https://developers.openai.com/api/docs/pricing.md)와 [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)를 확인해 보수 예약단가 input $0.55/output $0.825 per1M을 유지한다. 긴 context의 최대 cache-write/출력과 지역10%를 포함한 기존 예약 방식이며 정확한 토큰 측정/실청구 보장은 아니다. 새 가격 확인은 **2026-11-30 00:36:50 KST**, 만료는 **2026-12-01 00:36:50 KST**(UTC11/29 15:36:50→11/30 15:36:50)다. 실제 준비/매 호출 전후에 UTC 현재 시각으로 미래/만료/24시간 초과를 검사한다. 실제 청구는 계속 UNKNOWN이다.

## 관측 범위와 보존 규칙

공식 [Responses 응답 메타데이터](https://developers.openai.com/api/reference/resources/responses/methods/create)와 [요청 ID](https://developers.openai.com/api/reference/python)를 확인했다. 오류의 자유문 메시지·거절 본문·지침·인증 헤더·쿠키를 로그로 옮기지 않는다.

다음9구간의 ENTER/EXIT/FAILED와 monotonic 경과ms를 OBSERVATION으로 flush+fsync한다. 차단될 수 있는 구간은 ENTER 기록 후 시작한다.

| 구간 | 구분 가능한 범위 |
|---|---|
| BIND_WIRE | 고정 wire 직렬화/hash 연결 |
| CONNECT_DNS_TCP_TLS | DNS·TCP·TLS 연결 전체; 세 내부 구간을 개별 분리하지 않음 |
| SEND_REQUEST | 헤더/본문 전송 |
| WAIT_HEADERS | 응답 헤더 도착 대기; 서버 큐·모델 생성·네트워크의 내부 원인은 분리하지 않음 |
| READ_BODY | 응답 본문 수신 |
| PROJECT_METADATA | 제한된 JSON 메타데이터 추출 |
| DECODE | 상태/model/tier/usage/출력 decode |
| CHECK_DECLARATIONS | fingerprint/ID/snapshot/차원·그룹·인용·전체 잔여의미 선언 검사 |
| REFRESH_AFTER | 응답 후 가격/고정입력/계획 재확인 |

각 요청 최대48event, 기존 원장 최대524,288bytes/HTTP본문262,144bytes/공개 출력65,536bytes를 유지한다. 헤더 수신 직후 HTTP status와 허용 형식의 x-request-id를 먼저 기록하므로 이후 본문 수신 timeout에도 추적 가능하다. 본문 수신 후에는 응답ID/상태, 허용된 incomplete reason/error code, refusal 존재 여부, model/tier 일치 boolean, 크기와 범위가 확인된 usage만 기록한다. 알려지지 않은 값은 OTHER/UNKNOWN/null로 줄인다. 키 값/길이/hash, 오류 message, refusal text, instructions, 임의 헤더/추가 필드는 기록하지 않는다. 유효한 usage가 이미 관측됐다면 이후 decode/후검사 timeout에서도 known으로 보존하지만 청구 확정으로 해석하지 않는다.

Timeout에서는 trace를 동결하고 마지막 활성 구간과 메타데이터를 STOP/최종보고서에 남긴다. 동결 후 늦은 worker의 관측·다음 단계 실행을 막고 이후 요청을 시작하지 않는다. 로컬 socket 취소만 수행하며 **원격 취소 완료=false**를 유지한다. 커널/동기 파일I/O가 지연될 수 있고 서버 처리 종료를 증명하지 않는다. 본문의 의미를 검증했다고 주장하지 않으며 metadata도 외부 명령으로 사용하지 않는다.

새 정책은 기존 입력·분석코드/영수증 등85파일과 기존 유료19파일을 pin한다. 이 집합에 없는 다른 root-level 유료 실행 폴더(비어 있어도 포함)나 추가 원장 파일이 발견되면 누적예산이 검토되지 않은 것으로 차단한다. 현재 경로 자신의 변화하는 원장은 별도 배타적 디렉터리 claim/강제기록으로 관리한다. 이전 평가의 상세 원문은 이번에 재파싱하지 않고 hash만 확인하며, 고정 분석 영수증의 timeout/usage불명1/누적예약을 연결한다. heldout24/과거 주석도 hash만 확인하고 실행/정답으로 사용하지 않는다. 원래 compact 입력과 원장·제품 코드를 덮어쓰지 않는다.

## 실행과 검증

`python -B scripts/semantic_boundary_observed.py`는 무파싱/무키조회/무통신 상태만 출력한다. `python -B scripts/semantic_boundary_observed.py --prepare` 및 기본 `scripts/run_semantic_boundary_observed.ps1`은 양쪽checkout의 입력/가격/누적예산을 확인하고 불변 prepared-v1/plan.json만 만든다. 실제 실행은 **별도 marker와 launcher -Run**을 모두 요구하며 이번에는 실행하지 않았다. 새 사용자의 명시적 요청 전 실제 재평가를 시작하지 않는다.

새 오프라인21검사는 소유 fake HTTP/소유 임시 원장으로12요청/42합성UNKNOWN 선언 재생, 연결/전송/헤더/본문/decode/선언검사 timeout, freeze/늦은 부작용 차단, incomplete/refusal/429/500/redirect, 메타데이터 민감 자유문 제거, bool/usage/JSON 오류, wire변조, fsync실패, 원장 재진입·전체deadline을 검사한다. synthetic-key만 사용하며 실제 키/네트워크를 읽지 않는다. 작업본/Eclipse 각각 **Python134 PASS**(새21+이전113), 실패/오류/skip0이다. 새관측 모듈과 이전분석/compact/adapter/경계/AI비교/사람비교/패킷7모듈을 묶어 실행했다. 기존 pre-run-only live20모듈은 이전 실제 원장 생성 후 전체회귀 대상에서 제외한 상태를 유지한다. 기본CLI·양쪽prepare·기본launcher 모두 keyRead=false/providerCalls=0으로 통과했고 PowerShell AST/공백 검사도 통과했다.

양쪽 불변 계획은 **7,380bytes/SHA223ddc3fc84616bd4dae7dd48e0115bbb62b9c2c909dbeba464ab271d21ecb18**로 일치한다. 선택7파일을 동기화했고 기존문서2개를 Eclipse `target/semantic-boundary-observed-sync-20261130/before`에 백업했다. 사전기록영역의 무관 작업본360/Eclipse357파일·기존 유료19파일·이전 메모리SDK산출물10개씩을 보존 확인했다. 새 실제 paid 디렉터리는 양쪽 모두 생성하지 않았다. 최종 영수증은 `target/semantic-boundary-observed-20261130/verification.json`이다.

과거5요청/19후보만 실제 선언 검사 통과·6번째timeout·미검증42후보 상태는 그대로다. 의미UNJUDGED/accuracy=null/사람0/2·wholeRequestVerified/applicationEligible/meaningCertified=false를 유지한다. 실제 observed 구간/latency/요청ID/incomplete/refusal/usage 수집은 아직 관측하지 않았다. 제품/Spring/React/브라우저/서비스DB/실제provider 검사는 이번 범위 밖이다. Java변경이 없어 Maven은 재실행하지 않는다.

다음 단일 작업은 새 관측형 계획의 가격/누적예약/고정 입력을 재확인한 뒤 명시적으로 요청된 **관측형 공개 재평가 1회 실행·중단 구간/응답/usage 분석**이다. 오류 시 자동 이어 실행/한도 증가/추가 유료 실행을 하지 않는다. 이번 test-only Python/정책·문서 변경은 Eclipse F5만 필요하며 앱/백엔드/IDE는 재시작하지 않았다.
