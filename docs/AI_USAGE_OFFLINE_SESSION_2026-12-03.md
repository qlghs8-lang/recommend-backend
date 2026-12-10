# 사용량 진단 오프라인 형제 Session·합성 원장 통합

2026-12-03 KST. `OFFLINE_SESSION_VERIFIED_NOT_LIVE_READY`.
[메모리 전송 경계](AI_USAGE_OFFLINE_BOUNDARY_2026-12-03.md)의 다음 단일 기능이다. 기본 비활성의 별도 Session과 전용 합성 원장에서 실제 app/SDK/JWT/loopback/H2의 11턴을 검사한다. 제품·frozen V5·기존 진단기/경계·준비·실제 paid/읽기/consumed registry-v1/v2/v3를 수정하거나 재봉인하지 않는다.

## 연결 방식과 안전 범위

`external_usage_offline_session.py`는 정확한 새 Lease/SyntheticTransport만 허용한다. 기본 생성·CLI는 비활성이며 `--live`/APPROVED/외부 factory/사용자 credential 입력 경로가 없다. 명시적 `--offline-bridge`는 `target/external-usage-session-offline-v1/<새32hex>` 전용 경로만 허용한다. 기존 폴더는 소비된 합성 실행으로 보존하며 재진입하지 않는다. 모든 원장 행과 run.lock은 별도 scope `EXTERNAL_USAGE_SESSION_OFFLINE_V1` 및 syntheticOnly=true다. `CLAIMED`/예약 숫자는 합성 프로토콜 표식이며 실제 유료/읽기 claim/예산 원장에 합산하지 않는다.

기존 V5 wire protocol/Java driver를 OFFLINE 모드로만 재사용한다. 형제 `sdk`는 frozen의 요청 wire/저장=false/모델/종류·출력 한도/공유20초/WEB여유5초/900초·6회60초·16 SDK·11 CLASSIFY/5 WEB·분류/참조/저장 가드를 유지한다. AST 검사는 APPROVED 모드 분기 제거와 receive 접합부 외 변경을 차단한다. 기존 `wire_request`를 예약 전에 호출하며 모델/출력/예산/재시도 정책을 바꾸지 않는다.

별도 `_WireTransport`가 **이번 합성 요청 bytes**를 메모리 HTTP worker에 전달한다. 앞선 메모리 경계의 `_receive`와 순수 진단기를 재사용한다. source/connection은 고정 합성 구현이고, Python broker는 loopback 밖 socket/DNS·winreg·자식 프로세스 접근을 audit로 거부한다. loopback capability는 소유 Java 테스트의 handshake에만 전달하며 원장에 저장하지 않는다. 실제 OpenAI/TMDB/원문/서비스DB·사용자 비밀을 조회하지 않는다.

`_JournalCall`은 caller thread에서만 기존 진단을 전달한다. 사용량 거부의 기존 전송 행 기록이 확인된 뒤 호출 token을 봉인하고 새 진단을 최대1행 기록한다. 그 뒤 frozen Lease.dispatch가 기존 REMOTE_OUTCOME_UNKNOWN을 기록한다. 새 진단 실패는 쓰기 전/후 모두 lease를 닫고 추가 행·발송을 막는다. 기존 전송 행의 확인 실패·동시 stop·늦은 worker·관측 실패는 이전 경계와 같은 의미를 유지한다. 합계 불일치는 뒤 Lease의 STOPPED_REVIEW_REQUIRED이며 새 usage 진단0이다. `usage=null`은 앞선 안전 투영 실패이므로 새 진단0이다. A4 분류 거부는 RECEIVED 뒤 기존 분류 진단/STOP으로 유지한다.

새 진단에는 상태/형태·bounded 토큰/요청 최대·고정 첫 실패 enum만 있다. 원문 응답·질문·검색어·URL·임의 키/값·예외 메시지/args·비밀은 기록하지 않는다. 기존 합성 driver가 저장하는 공개 fixture transcript/서버 저장 증거는 syntheticOnly이며 실제 개인 대화가 아니다. 디스크 writer/fsync와 쓰기 전후 확인 실패를 합성 원장으로 검사하지만, 전원 장애/임의 부분 쓰기·운영 원장의 원자성을 인증하지 않는다.

## 검증 결과

Python 신규23개(형제 Session에서 기존 실패수명11개 재사용 포함)+기존90개=**113개**. socket/winreg/subprocess/os.system 차단하에 11턴/원장 SHA 체인·순서·안전 진단·예약 보존·기록 전후 실패·timeout/늦은 worker·stop·예외/권한·기본 비활성을 검사한다.

Java `ExternalUsageOfflineSessionTest` **5개**는 새 클래스만 별도 work/classes 폴더에 컴파일하고 JUnit launcher로 실행한다. 기존 target/classes·target/test-classes·준비 bytecode는 수정하지 않는다. 실제 제품 app/SDK/JWT/HTTP를 사용하되 datasource는 새 H2이고 provider/TMDB는 합성 broker로 대체한다. 정상 driver가 다른 소유자의 GET/POST404·무인증POST401 및 SDK 증가0, history/Content352 불변을 확인한다.

| 합성 경로 | 발송/RECEIVED/완료 턴 | 저장 메시지 | 새 사용량 진단 | terminal |
| --- | --- | ---: | ---: | --- |
| 정상 전체 | 16/16/11 | 22(A10/B8/C2/D2) | 0 | TURN_FINISHED |
| A1 incomplete fixture | 1/0/0 | 0 | 1 | REMOTE_OUTCOME_UNKNOWN |
| A4 incomplete fixture | 4/3/2 | 4(A4/B0/C0/D0) | 1 | REMOTE_OUTCOME_UNKNOWN |
| A4 UNSUPPORTED 분류 | 4/4/2 | 4 | 0(기존 분류 진단1) | STOPPED_REVIEW_REQUIRED |
| A1 null usage | 1/0/0 | 0 | 0 | REMOTE_OUTCOME_UNKNOWN |

incomplete fixture는 요청 최대만큼의 합성 출력 사용량을 만들며 현재 Java 요청 최대544/관계AT·STATUS 첫 거부를 확인한다. 이는 **이번 합성 SDK wire의 관측**이며 과거 실제 A1의 원인/status를 복원한 증거가 아니다. 합성 예약은 정상1.37/A1실패0.02/A4실패0.29로 기존 한도와 동일하고 실제 지출이 아니다.

초기 Python 검사에서는 시계가 전송 래퍼 내부 HTTP에 전달되지 않아 지연 worker 경로가 연결 전에 종료됐다. clock 전달을 수정하고 전체113개로 재검증했다. 최초 Java5개는 sandbox의 JVM loopback 연결 거부로 앱 진입 전 실패했다. 동일 코드의 localhost/H2 검사 실행 권한으로 재검증했다. 초기 실패와 최종 결과를 새 work 폴더에 구분하며 테스트 PASS를 실제 제공자 성공으로 바꾸지 않는다.

## 실행·보존·인계

```text
python -B -m unittest discover -s scripts -p test_external_usage_offline_session.py -v
python -B target/external-usage-session-work-20261203/run_offline.py
python -B target/external-usage-session-work-20261203/run_java.py
```

Java helper는 로컬의 기존 dependency classpath와 launcher jar만 사용해 새 test/launcher를 격리 컴파일한다. Maven 전체 빌드나 dependency download는 하지 않는다. work 폴더의 baseline/regression/java-result/sync-receipt/final-verification이 source/Eclipse 결과·선택 동기화5파일·원본 백업·기존 소스/bytecode/실제107파일 exact 보존을 기록한다. 개별 합성 실행의 offline-acceptance/java-observed-storage와 원장은 새 OFFLINE 폴더에만 저장한다. 최신 결과는 [AI_PROGRESS](AI_PROGRESS.md)를 따른다.

실제 A1 첫 원인/status·전체 실제11턴·원문 지지는 UNKNOWN/미검증이다. 실제 Session/유료 원장 연결·새 실행 계획/승인·실제 claim/예약·청구 재질문/조회0. 과거 확인$0.95·미정산$0.87·실제 청구UNKNOWN/humanReview=PENDING을 유지한다. Eclipse 실행 JVM과 사용자 backend는 변경/재시작하지 않으며 동기화 후 F5만 필요하다.
