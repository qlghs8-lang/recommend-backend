# V4 제한 진단 연결·단일 후계 실행기

2026-12-02 KST. `EXTERNAL_RESEARCH_DIAGNOSTIC_V4` / PREPARED_NOT_APPROVED.
paidExecutionApproved=false / liveReady=false. [검토 계획](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_PLAN_2026-12-02.md)의 기본 비활성 구현과 모의 검사다. 실제 OpenAI/TMDB/서비스DB·사용자비밀 조회·읽기 갱신·유료 claim·신규 승인 생성은 이번 작업에서 수행하지 않는다. 실제 연결 성공/모델 권한/원문 지지 인증도 아니다.

## 연결과 불변 경계

새 `external_research_diagnostic_v4.py`는 OFFLINE/APPROVED에 **같은 Session.sdk·HttpTransport.request_observed**를 사용한다. 모의 HTTP 연결도 SDK가 직렬화한 원래 요청/응답 바이트를 그대로 통과하며 실제 경로는 고정 HTTPSConnection factory와 claim 후 메모리에 읽은 인증 헤더만 다르다. 기존 OFFLINE 전용 진단·V3/활성화 코드의 scope/전역/준비/paid 원장은 변경하지 않는다. 제품/프런트/설정 변경도 없다.

TLS는 api.openai.com:443·POST /v1/responses에 고정하고 표준 인증서/호스트 검증을 사용한다. 사용자 endpoint/proxy/CA/redirect/retry 선택은 없다. Authorization은 SDK 목적지에만 전달하며 TMDB/공식 제목 전송은 별도 기존 public transport로 위임한다. Session의 기존 공개 경로/ID/카운터 검증은 유지한다. provider키는 Java 자식 환경/argv/로그에 전달하지 않는다.

턴 시작+20초/WEB 여유5초는 source/승인 재검사·예약/dispatch fsync·worker 대기·연결/요청/헤더/본문이 공유한다. fsync 뒤 남은 시간을 다시 계산하며 단계별로 socket timeout을 남은 시간으로 줄인다. Probe 시작부터 같은 절대 마감을 사용해 스레드가 늦게 시작해도 새 시간을 받지 않는다. 비정상/역행 시계·소진 예산은 발송을 막는다. 200/JSON·SDK4MiB·원래 wire/분류/사용량/검색과금/출력 계약을 유지한다.

SAFE_RESPONSE_DIAGNOSTIC→SAFE_TRANSPORT_DIAGNOSTIC→RECEIVED 순서, 실패 진단→REMOTE_OUTCOME_UNKNOWN·예약 유지·후속 차단을 검사한다. 진단은 기존 고정enum·숫자/null만 caller에서 봉인/기록한다. 예외문구/URL/헤더/본문/개인 대화/입력 해시·길이는 보관하지 않는다. fsync가 실패하면 추가 UNKNOWN 이벤트도 남지 않을 수 있으므로 중단/예약 상태를 유지하고 원격 결과를 추정하지 않는다. 늦은 worker는 원장을 쓰지 못한다.

새 Java Check는 고정11턴 질문·서버 단일 참조·새방/저장/재조회·소유권 검사를 유지한다. 마지막 비소유자/무인증 요청 앞뒤의 SDK 카운터도 비교한다. 실패 시에도 이미 생성한 신규방만 JDBC로 조회한 java-observed-storage.json을 남겨, 성공 저장 파일이 없다는 사실과 실제 DB 저장 여부를 구분한다. 이는 원래 V3 중단의 저장 여부를 소급 확인하는 것이 아니다. 신규방 밖 대화는 조회하지 않는다.

## 준비와 후계 가드

작업본/Eclipse 각각의 이전 진단 준비 SHA를 코드에서 고정하고 부모 소스/bytecode/역사 준비를 새 manifest에 평탄화했다. 준비 시 기존 검증 전체를 수행하고 런타임에는 같은 파일들의 SHA를 중복 없이 대조한다. 준비 검사를 턴 시간에서 제외하거나 파일 시간/크기만 신뢰하지 않는다. 새 승인에는 양쪽 새 준비 SHA가 모두 들어가며 발송 전 현재 파일·부모·승인/freshness를 다시 확인한다.

최종 준비 개정은 `prepared-v2.json`이다. 최초 미승인 V4 준비 v1의 Eclipse 검사에서 작업본 전용 역사 manifest를 Eclipse 안에서 찾는 오류가 발견됐다. 기존 가드의 구분대로 역사11개는 canonical 작업본, 이후 준비4개는 각 checkout으로 명시 라우팅하고 이 구분도 manifest에 고정했다. 위치를 임의 검색하거나 맞는 hash를 찾는 fallback은 없다. source/bytecode의 실제 조회 위치는 바꾸지 않는다. canonical 역사 파일이 바뀌면 Eclipse에 같은 이름 파일이 있어도 거부하는 모의 검사를 추가했다.

V4 v1 준비2개는 덮어쓰지 않고 그 hash를 새 개정의 미승인 이력으로 고정한다. 최초 새 입력7개도 Eclipse target의 별도 백업으로 보존한다. 새 승인/런처/읽기 결합은 v2만 사용하며 미승인 v1은 실행 준비로 재사용하지 않는다. 계획의 준비 파일명 예시만 개정2로 바뀌었으며 scope·모델·질문·호출/비용/출처 한도는 그대로다. 이 수정은 실제 실패 원인을 재해석하거나 유료 슬롯을 새로 소비하는 작업이 아니다.

부모 actual 파일 집합은 과거 paid13/V3 stopped9/registry-v1 1/readonly20, 총43이다. 두 부모 준비 앵커·v1 consumed 상태·launchId/소유자/승인 SHA와 V3 journal chain/마지막 A3 UNKNOWN·미정산$0.56을 대조한다. 기존 registry-v1에는 파일을 추가하지 않는다.

실제 후계 경로는 canonical 작업본의 registry-v2/successor.lock와 diagnostic-v4-approved-v1로 고정한다. `explicitSuccessorOfConsumedV1=true`와 새 V4 범위·부모·계획/준비·fresh 읽기/운영자 사실·승인 해시가 일치해야만 claim할 수 있다. 테스트는 격리 target 임시 경로에서 `_claim` primitive만 사용한다. 실제 canonical 후계/paid/readonly 경로는 준비/모의 검사에서 생성하지 않는다.

exclusive directory create+잠금 fsync 후 새 run.lock/activation-binding에 launchId/소유자를 결합한다. 잠금 파일을 아직 못 쓴 빈 디렉터리도 다시 사용할 수 없다. 부분 쓰기/fsync 실패·키 누락·첫 전송 전 실패도 소비 상태를 유지하며 승인 재사용/실패 재개/잠금 삭제를 하지 않는다. readonly 디렉터리도 같은 배타 생성/재사용 금지를 적용한다. Eclipse나 다른 경로·scope·부모는 실제 실행할 수 없다. 단일 후계 뒤 자동 다음 슬롯 기능은 없다.

## 읽기·승인·실행 절차

기본 실행과 `--live`는 실제 호출을 하지 않는다. PowerShell 런처는 명시 승인 경로가 있을 때만 검증 후 해당 단일 경로를 호출한다. 과거 승인은 scope/부모/준비 결합에서 거부된다. 아래 명령 중 실제 읽기/유료 진입은 **새 명시 승인 후에만** 사용한다.

1. 양쪽 준비/모의 검사를 검토하고 현재 청구/시각·추가 사용/처리중 요청을 확인한다. 읽기 승인은 READONLY_V1의 소스·양쪽 준비·계획·부모 hash·30분 만료와 TMDB4/SQL2/계정HTTP5를 포함한다.
2. `--collect-readonly`는 승인 검사→배타 readonly run.lock/fsync→TMDB/계정용 비밀 메모리 조회 순서다. 기존 고정 공개 SQL 초기/최종2배치·TMDB4·별도 JVM 계정HTTP5를1회 수행하고 보고서4/receipt13/ready를 결합한다. Java 계정 검사도 부모/승인/준비를 재검사한다. 실패·만료/재실행은 자동 갱신하지 않는다. OpenAI 키는 읽지 않는다.
3. 공개 operator-facts에 현재 공식 요금/청구/출처 검토 준비 사실을 넣고 새 paid 승인을 준비한다. 현재 구현은 B≥$0.95, 미정산 U≥$0.56을 보수적으로 유지한다. **예약 감액/자동 정산은 지원하지 않으며** 감액하려면 별도 정산 근거 검토가 필요하다. B+U+$1.50≤$5, 새할당$1.50/최대예약$1.37은 기존 계획과 같다. 예약/proxy는 강제 청구 상한이 아니다.
4. `--approved-entry`는 새 paid 승인·fresh 읽기/운영자 사실·양쪽 준비·부모 대조→registry-v2 claim→새 run.lock→OpenAI키 조회→같은 Session/HTTP 본체·고정 별도 Java/MySQL 드라이버 순서다. 사용자 Eclipse8080 서버는 사용하지 않는다. hello/각 SDK dispatch에 검사를 반복한다. 출처 검토는 기존5사례·원문15URL/공식4GET·표본/기간·SUPPORTED/SAFE_ABSTENTION/UNVERIFIABLE 계약을 유지한다.

최초 발송 전30분의 freshness 및 전체900초·6SDK/60초·턴20초/WEB여유5초·출력800·분류11/웹5/SDK16을 유지한다. 실패/불명확한 웹 usage·과금 검색은 예약을 유지하고 종료한다. 마지막 기록 B=$0.95/U=$0.56·새할당 제안$1.50=$3.01은 역사적 검토 예시이며 현재 잔액/청구 증명이 아니다. 실제 A3 원인/웹사용량/현재청구는 UNKNOWN이다.

## 모의 검사와 증거

```powershell
python -B -m unittest discover -s scripts -p test_external_research_diagnostic_v4.py -v
.\mvnw.cmd '-Dtest=ExternalResearchDiagnosticV4Test,ResearchClassifierInstructionsTest' test
python -B scripts/external_research_diagnostic_v4.py --prepare
python -B scripts/external_research_diagnostic_v4.py --check
```

새 Python 검사는 fresh 읽기/계정 모의 receipt·부모/준비/승인/예산·기본 비활성/과거승인 거부·부분claim/비밀조회실패·스레드8/프로세스4 경쟁·고정TLS factory/인증 목적지·HTTP 각 단계 timeout/429/5xx/redirect·본문/시간/시계·동일 Session 본체를 검사한다. 기존 진단/가드 검사도 함께 실행한다. Java는 실제 제품/SDK/loopback HTTP/JWT/H2에서 정상11턴/16합성 SDK/22메시지와 A3 BODY timeout/HTTP200·3발송/2수신/1완료/$0.27 예약, 뒤9턴 미실행과 실패턴 신규방의 실제 저장 관측을 검사한다. 작업본 초기 합성 관측은 실패 실행의 방A 메시지4(A1/A3 각2), 방B/C/D0이었다. 이 관측을 과거 실제 V3의 DB 상태에 적용하지 않는다. 계정 helper는 합성 계정/JWT만으로 HTTP5·대화쓰기0을 별도 검사한다.

최종 결과·양쪽 준비/합성 binding·선택 동기화/백업·무관 Java/로컬설정·기존 증거/준비 보존 검사는 `target/external-research-diagnostic-v4-work-20261202/final-verification.json`에 기록한다. 실제 외부 공급자/서비스DB/사용자비밀/유료claim은0이다. 현재 모델 API 계약은 [공식 Responses 문서](https://developers.openai.com/api/reference/resources/responses/methods/create)에서 확인했으며 모델/SDK/schema를 바꾸지 않았다.

다음 단일 작업은 구현/모의 검사 결과와 고정11턴/SDK16/$1.50·갱신 TMDB4/SQL2/계정HTTP5·신규방4/메시지22·원문 한도·v2 후계 범위를 사용자에게 제시하고 새 명시 승인/현재 청구를 확인하는 것이다. 승인 없이는 실제 갱신/유료 실행하지 않는다. 지금 계정/키 재설정·서버 실행은 필요 없으며 Eclipse F5만 하면 된다.
