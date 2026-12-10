# 전송 진단 오프라인 보강 — 2026-12-02 KST

범위는 `EXTERNAL_TRANSPORT_DIAGNOSTICS_OFFLINE_V1`이다. 실제 실행이 중단된 A3의 원인은 여전히 UNKNOWN이다. 기존 응답·오류·상태가 없어 소급 복원할 수 없다. 새 모듈은 기존 활성화/유료 실행기를 수정하지 않은 별도 오프라인 검증이며, 실제 transport에 연결되었다거나 유료 재실행이 승인되었다는 의미가 아니다.

## 기록 계약

`SAFE_TRANSPORT_DIAGNOSTIC`은 diagnosticVersion, outcome, error, phase, httpStatus, elapsedMs, remainingMs, budgetMs, clockStatus만 전송 진단으로 추가한다. 공통 원장 metadata는 기존 Lease가 붙인다. outcome RETURNED는 응답/사용량 처리 반환이지 모델 품질·분류·출처 검증 성공이 아니다. HTTP 상태는 관측된 정수 100~599 또는 null이다.

- error: NONE, TIMEOUT, TLS, OS_IO, HTTP_PROTOCOL, HTTP_STATUS, CONTENT_TYPE, BODY_LIMIT, DEADLINE, JSON_INVALID, USAGE_CONTRACT, OTHER.
- phase: UNOBSERVED, CONNECT, REQUEST, HEADERS, BODY, BODY_COMPLETE, JSON, USAGE. CONNECT는 DNS/TCP/TLS 세부 성공을 개별 인증하지 않는다. TIMEOUT은 발생 당시 단계만 나타내며 원격 취소/청구 여부를 인증하지 않는다.
- 시간: 호출에 배정된 예산은 최대 20,000ms, 경과는 20,000ms에서 포화, 남은 시간은 그 배정 예산에서 차감한 값이다. WEB의 5초 보존 이후 allowance를 그대로 쓴다. 분/전체 실행의 남은 시간을 나타내지 않는다. 비정상·역행 시계는 clockStatus INVALID, 경과/남음 null이다.
- 예외 메시지·args·traceback·URL·헤더·키·본문·사용자 입력과 그 해시/길이를 투영하지 않는다. 불투명한 합성 transport는 HTTP 단계를 추측하지 않아 UNOBSERVED/null을 유지한다. JSON/USAGE는 호출자에서 관측한다.

호출마다 독립 Probe를 생성하고 호출자 스레드가 봉인·원장 기록을 수행한다. daemon 전송 스레드는 원장을 쓰지 않는다. outer 대기 실패 후 늦은 관측은 봉인된 결과를 바꾸지 못하며 동시 중단 뒤 새 진단/사용량도 쓰지 않는다.

실패 진단은 기존 dispatch 안에서 REMOTE_OUTCOME_UNKNOWN 직전에 기록된다. 예약은 유지하며 후속 발송/재시도는 차단한다. 진단 원장 fsync 실패 역시 원격 결과 UNKNOWN으로 중단한다. 기존 분류/출처·요청·사용량 계약, 고정11턴/SDK16/분류11/웹5/출력800, 분당6/전체900초/턴20초·WEB5초 보존을 유지한다.

## 구현 경계

`scripts/external_transport_diagnostics.py`의 OfflineHttpTransport는 명시 주입한 연결 factory로 HTTP 단계와 고정 SDK host/path, 응답4MiB/전체시간/JSON content type/200 only를 모의 검사한다. 자격증명·Authorization 입력이나 기본 실제 TLS factory가 없다. 리다이렉트·재시도도 없다. 실제 유료 transport와 동일하다는 인증이 아니며, 향후 실제 연결은 인증 헤더·표준 TLS·공유 마감·fresh 증거·소비된 승계 슬롯을 포함한 별도 계획/검토가 필요하다.

오프라인 Session은 V3의 OFFLINE 전용 초기화와 Lease를 상속하고 SDK 진단 경계만 별도로 구현한다. 기존 요청/날짜/종류/사용량/분류 검증을 유지한다. CLI는 기본 비활성이며 `--live`/`--approved-entry`는 파일/키/claim 전에 거부한다. `--offline-bridge`만 exact SyntheticTransport를 만들고 실제 Java 제품/SDK·loopback HTTP·JWT·H2에 연결한다. 정상11턴/합성16SDK와 A3 WEB 합성 실패를 확인한다. 실패 사례의 합성 예약$0.27은 실제 신규 비용이 아니다.

## 검증 및 증거

작업/실행본 명령:

```powershell
python -B -m unittest discover -s scripts -p test_external_transport_diagnostics.py -v
.\mvnw.cmd '-Dtest=ExternalTransportDiagnosticsTest,ResearchClassifierInstructionsTest' test
python -B scripts/external_transport_diagnostics.py --prepare
python -B scripts/external_transport_diagnostics.py --check
```

HTTP 단계별 timeout/TLS/I/O/protocol/429/5xx/redirect·본문 한도/시간/JSON 중복/불완전 사용량·검색과금 미확인/출력 한도·민감 canary·늦은 worker/동시 중단·fsync/중복발송·비활성 진입을 모의 검사한다. 정상 제품 통합에서는 4방/22메시지 저장·재조회·소유권/비소유자404·무인증401·Content352 불변까지 기존 Java 실행기로 검증한다. A3 WEB 실패는 분류2 완료/발송3/진단3/완료턴1·예약$0.27 유지·나머지 실행/저장 없음으로 검사한다.

실행 결과와 선택 동기화/해시 검증은 `target/external-transport-diagnostics-work-20261202/final-verification.json`에 기록한다. 새 불변 준비는 source/test bytecode/부모 활성화 manifest 및 과거 paid13·신규 stopped9·registry·읽기 증거를 결합한다. 읽기 증거는 역사적 보존용이며 freshness를 갱신하지 않는다. 기존 준비 manifest/코드·paid 원장·잠금·실패 보고서는 변경하지 않는다.

현재 실제 누적 확인$0.95/이전미정산$0.29+새미정산$0.27=$0.56, 보수합$1.51, 실제 현재 청구 UNKNOWN을 유지한다. 이번 외부 OpenAI/TMDB/서비스DB/키 조회·새유료 승인/claim·읽기갱신은 0이다.

다음 단일 기능은 실제 호출 없이 이 진단 후보를 향후 승인 실행에 연결할 계약과 새 전역 승계 정책을 계획·검토하는 것이다. 소비된 슬롯 재사용/원장 삭제/폴더 우회는 허용하지 않는다. 추가 계정/키 설정이나 백엔드 실행은 불필요하며 Eclipse F5만 필요하다.
