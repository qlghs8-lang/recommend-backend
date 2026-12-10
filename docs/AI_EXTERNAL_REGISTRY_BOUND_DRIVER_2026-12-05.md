# Registry 경계를 사용하는 후계 연결층의 오프라인 통합

- 상태: `OFFLINE_CONNECTED_CANDIDATE_VERIFIED`. 별도 Python 명령 생성기와 Java 실행층을 연결했다. 실제 승인·registry·설정 reader나 서비스 adapter는 제공하지 않는다. 소비된 V8와 기존 봉인 소스/bytecode/준비는 그대로다.
- 이번 기능은 [순수 결합 경계](AI_EXTERNAL_REGISTRY_BINDING_OFFLINE_2026-12-05.md)를 호출하는 연결 순서와 실패 전파를 검사한다. 새 실제 후계 승인/준비/실행을 만든 것은 아니다.

## 연결된 동작

`external_registry_bound_driver.command()`는 전달받은 후보 Java/Python 소스 계약을 대조하고, 고정된 `external.registry.bound.run=BINDING_SYNTHETIC_V1` / `ExternalRegistryBoundDriver` 쌍의 명령만 만든다. 기존 공통 명령 모듈의 classpath 검증을 재사용한다. 후보 소스를 실행하거나 컴파일하지 않으며 실제 프로세스는 테스트만 실행한다. 기본 CLI와 운영 모드/이전 property는 비활성이다.

후보 계약은 현재 V8/v6의 **메모리상 호환성 검사**에 한정한다. 실제 봉인 V8 소스를 그대로 전달하면 v5/v6 불일치로 명령 생성 전에 차단한다. 테스트에서만 메모리 문자열의 경로를 바꿔 대조한다. 그 문자열은 Java 운영 main으로 실행하지 않는다. 실제 Java 진입 대상은 메모리 port만 만드는 새 합성 실행층이다. v5/v6 실제 파일을 읽거나 소비된 승인을 재사용하지 않는다.

새 Java `execute()`는 선택 경로 확인 → gate → claim/run snapshot → gate → hello snapshot → 기존 순수 verify → gate → claim/run 재조회·verify·동일성 확인 → gate → 후속 시작 순서다. 임의 값을 예외에 포함하지 않고 고정 거부 코드만 반환한다. mutable map/list는 snapshot으로 분리한다. 성공·실패 후 재진입과 동시 중복 진입은 인스턴스당 한 번만 허용한다. 이 메모리 상태는 실제 durable claim을 대신하지 않는다.

`Ports.gate()`는 이후 기존 전체 승인/부모/준비/기간/예산 검증을 연결할 자리다. 이번 gate는 합성 callback이며 운영 gate를 실행/대체하지 않는다. projection 일치만으로 원본 진위·승인·실행 권한이 인증되는 것은 아니다. 실제 연결 시 전체 gate와 원본 해시 검증이 계속 필요하다.

## 실행한 회귀

작업본/Eclipse 각각 Python28(새13+기존15), Java34(경계16+새 실행층15+제품 연결3) PASS·실패/오류/skip/abort0이다.

- Python→실제 JVM probe20개: 합성 fault16종, 기본/이전 property/운영 mode 차단3종, 임의 fault 비노출1종. 정상 경로는 gate4·claim/run 재조회 각각2·hello1·시작1을 확인했다. 이전 registry/run, gate 실패, 누락/형태/scope/launch/승인/소유자 변조, 실행 중 결합 변경은 시작 전에 거부했다.
- Java 단위 회귀: 정확한 호출 순서, 시작 전 gate 만료, reader/hello 예외 비노출, 변경 가능한 alias snapshot, 성공/실패 후 재진입 금지와 동시2진입의1승자를 검사했다.
- 제품 연결 회귀: 새 실행층의 후속 시작에서 **봉인된 기존 합성 인수 helper를 test adapter로 호출**했다. 기존 소스/bytecode를 수정하지 않기 위해 reflection으로 private test helper를 재사용했다. 정상 합성 SDK/HTTP/JWT/H2는 발송16/수신16/완료11턴/새 합성 방4/메시지22(A10/B8/C2/D2)를 확인했다. A1 incomplete는 합성 발송1/수신0/완료0/메시지0·진단1·재시도 없음이다. gate 실패는 제품 adapter 자체를 호출하지 않았다.

제품 연결은 임시 H2 계정과 loopback 앱/합성 broker를 사용한다. 메모리 binding의 전용 계정16/17 형태와 제품 H2의 합성 계정1/2는 서로 다른 검사 층이다. 이 검사를 실제 계정·MySQL·원격 응답의 통과로 해석하지 않는다. 실제 최초 V8 Java 예외도 여전히 관측 불가다.

초기 Python probe는 Windows가 audit에 argv 목록 대신 직렬화된 명령줄을 전달해 검사 guard가 실행 전 차단했다. 정확히 등록된 argv/직렬화값·cwd·최소 OS 환경만 허용하도록 수정한 뒤 probe20개가 통과했다. 기본 sandbox의 Java HttpClient 초기화는 IO 오류로 실패했고, loopback용 승격 실행에서 제품 검사3개가 통과했다. 이는 실제 유료 실행의 재시도가 아니다.

명령은 새 work의 `run_java.py`, `run_python.py`, `run_product.py`를 각각 `python -B`로 실행한다. 제품 검사는 loopback 실행 권한이 필요하다. 두 Java 출력 디렉터리를 새 target에 분리하고 기존 앱/SDK/검사 bytecode는 classpath에서 읽기만 한다. 자식 환경은 OS 필수값만 전달하며 새 클래스와 JUnit만 쓰는 순수 검사는 SDK/앱을 로드하지 않는다.

## 보존·동기화·다음 작업

작업본 `target/external-registry-bound-driver-20261205`의 python-new/boundary-result, java/product-result, product-runs와 final-verification에 결과를 기록한다. 이전 baseline5622파일 중 진행2개 외5620, 실제186파일, 준비 graph3940파일의 SHA를 보존한다. 새 제품 실행의 합성 artifact와 실제 증거는 구분한다.

새 Python2·Java3·문서1·진행 기록1 총7개와 새 target 검사 helper5개를 Eclipse에 대상 지침/차이 확인·진행 원본 백업·선택 동기화·해시 대조하고 동일 검사를 실행한다. 설정·비밀·실제 승인/증거 복사0, backend 재시작0이다. Eclipse F5만 필요하다.

실제 OpenAI/TMDB/서비스DB/전용 계정/비밀 loader·새 실제 claim/예약·청구 조회는0이다. 과거 확인$0.95·미정산$0.89·이번 새 실제 예약$0.00·청구UNKNOWN을 유지한다. 합성 journal의 예약 숫자는 실제 비용이 아니다. 모델/출력/20초/재시도 정책을 바꾸지 않았다. 전체 Maven과 소비 전 경로 부재를 전제로 하는 기존 운영 준비 검사는 다시 실행하지 않았다.

다음 단일 기능은 **별도 후계의 전체 승인·부모186·준비 gate를 이 연결층에 결합하는 오프라인 검증**이다. 아직 운영 adapter/새 준비 봉인/실제 모델 응답·11턴·원문·저장은 미검증이며 이번 범위를 새 실제 승인으로 전용하지 않는다. 사용자가 제공할 키·계정·청구 정보나 직접 실행할 명령은 없다.
