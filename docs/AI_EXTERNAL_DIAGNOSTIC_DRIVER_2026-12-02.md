# 진단 Session의 별도 실행 연결 버전

2026-12-02 KST. **준비/모의 통합 전용 작업이며 신규 유료 실행·승인·예약은 없다.** 기존 실패 실행은 중단 상태로 보존한다. 과거 A3의 실제 분류 필드는 여전히 확인되지 않는다.

## 연결한 경로

`scripts/external_integration_v2_diagnostic_driver.py`의 `create_session`이 오프라인 브리지와 유료 launcher 양쪽에서 `DiagnosticSession`을 명시적으로 생성한다. frozen bridge/driver/Java 실제 검증기와 질문11개·분류11/웹5·SDK16·최대예약$1.37/할당$1.50·공유출력800/턴20초·분당6회/실행15분·출처검토 대기·재시도0을 그대로 재사용한다. 진단 Session의 거부 판정은 frozen classifier를 따른다.

새 `ExternalDiagnosticDriverTest`는 기존 Java SDK/실제 loopback HTTP·JWT·H2·제품 저장/재조회 코드를 새 Python 브리지에 연결한다. 성공 시11턴/16요청·22메시지·소유권 검사와 합성예약$1.37, 실패 시 합성 A3 referenceTurn=2에서4요청·$0.29 뒤 REFERENCE_TURN 진단/중단을 검사한다. 이 합성 실패는 과거 실제 A3의 원인 필드가 아니다. 실제 MySQL/제공자 키/서비스계정·외부 HTTP를 사용하지 않는다.

## 핀과 승인·기존 실행 보존

- 새 scope는 `EXTERNAL_DIAGNOSTIC_DRIVER_V1`, 준비 파일은 `target/external-v2-diagnostic-driver-preparation-20261202/prepared-v1.json`이다. 최초 고정 후 드리프트를 감지하면 재핀 없이 차단한다. 새 driver/검사·진단모듈/검사·Java검사·이 문서 6소스와 새 Java 테스트 class를 고정한다.
- 기존 driver8소스/226class·기존 adapter 핀은 그대로 검사한다. 12-02 실제 실행 연결의 정확한 manifest 해시와 그 4소스를 확인한 뒤에만 과거 읽기전용 증거 검증 코드를 가져온다. 과거 승인 파일을 유료 승인으로 사용하지 않는다. 원문/계정·실제 실행 증거는 이 준비에서 새로 수집하지 않는다.
- 새 승인에는 기존 엄격한 공통 필드와 `diagnosticDriverManifestSha256`이 필요하다. 원본 scope가 새 버전과 같아야 하며 과거 scope를 거부한다. 검증 재사용을 위한 scope 정규화는 메모리 복사에만 적용하고 원래 승인/보고서를 수정하지 않는다. 기존 시간/예산/해시/계정/5개 실행 조건 검사를 완화하지 않는다.
- 이번 준비는 이전 미확정 예약$0.29의 청구 정산을 새로 확인하지 않았다. 현재 기준 누적$0.94와 미확정$0.29를 포함해 승인상 확인지출+미확정 합계가 최소$1.23이어야 한다. 실제 청구가 정산됐다는 새 검토 없이 미확정 예약을0으로 버릴 수 없다. 이 보수 기준은 실제 청구액 인증이 아니다.
- 실제 유료 슬롯은 계속 `target/external-integration-authorized-v1` 하나다. 새 유료 진입은 이 경로가 존재하면 **승인 파일/키 조회 전에 거부**한다. 이미 사용한 1회 승인을 다시 쓰거나 새 유료 디렉터리로 우회하지 않는다. 현재 슬롯은 존재하므로 **실제 후속 유료 실행은 차단 상태**다. 이 버전의 준비 완료가 두 번째 실행 허용을 뜻하지 않는다.
- 준비 manifest에도 이전 중단13파일의 해시를 기록한다. 신규 승인이 있더라도 기존 전역잠금 정책을 재검토하지 않은 채 실행할 수 없다. 이번에 잠금 삭제·예외·대체 슬롯·재개 기능을 추가하지 않았다.

유료 launcher의 구조적 연결은 합성 설정/모의 subprocess로 검사한다. provider 키는 Python broker에만 두고 Java 자식에서 제거한다. Maven 재컴파일 뒤 hello에서 새/과거 핀·승인·증거 신선도를 다시 확인한다. 실제 유료 launcher를 실행해 이 동작을 검사하지 않는다.

## 안전한 실행·검사 범위

인자 없는 실행은 DISABLED, `--live`는 항상 거부한다. `--prepare`/`--check`는 소스·bytecode/과거증거 해시만 다루며 비공개 설정·제공자·서비스DB에 접근하지 않는다. `--approved-entry`는 현재의 전역 슬롯 존재로 차단된다. 기존 실제 승인 파일을 전달하는 부정 검사도 승인 내용을 읽지 않고 차단해야 한다.

`--offline-bridge`의 출력은 정확히 `target/external-diagnostic-offline-v1/<별도 폴더>` 아래에만 기록할 수 있다. 전역 paid 슬롯과 다른 target 경로를 사용할 수 없다. `--synthetic-a3-rejection`은 오프라인 브리지에서만 사용하며 유료 경로에 섞이면 키 조회 전에 차단한다. Java 테스트가 임시 브리지 인증값을 직접 소비하고 Maven 로그에 출력하지 않는다.

작업본/Eclipse에서 새 Python 검사와 기존 진단·브리지·원장 검사, 새 Java 모의2개와 기존 driver검사2개를 실행한다. 실제 결과는 AI_PROGRESS와 `target/external-v2-diagnostic-driver-work-20261202/final-verification.json`에 기록한다. H2 모의 11턴 성공을 실제 원문 품질·MySQL 권한 격리·제공자 성공으로 인증하지 않는다.

제품 main/프런트/설정과 과거 실행/핀은 변경하지 않는다. 새 source/test/문서만 Eclipse에 선택 동기화하고 기존 파일을 target에 백업한다. 운영 준비·승인/과거 paid 증거는 실행본에 복사하지 않는다. 백엔드 서버를 켤 필요는 없다.
