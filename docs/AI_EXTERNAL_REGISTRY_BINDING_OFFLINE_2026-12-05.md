# 운영 registry 결합의 순수 오프라인 경계

- 상태: `OFFLINE_BOUNDARY_VERIFIED_NOT_CONNECTED`. Python 계약 대조기와 Java 순수 결합 경계를 별도 추가했다. 기본 진입은 비활성이다. 소비된 V8·봉인 준비/코드/bytecode·실제 증거를 수정하거나 재개하지 않았다.
- 배경: [V8 실제 결과](AI_EXTERNAL_RESEARCH_USAGE_V8_RUN_2026-12-05.md)의 Python registry-v6 계약과 Java registry-v5 잔존 참조를 발송 전 오프라인에서 탐지해야 한다. 기존 Java 합성 Bridge는 `offline=true`라 운영 결합 분기를 건너뛰었다. 실제 최초 내부 예외는 여전히 관측 불가다.

## 구현과 수용 기준

`scripts/external_registry_binding_offline.py`는 호출자가 제공한 소스 문자열만 받는다. Python gate의 SCOPE/REGISTRY/PAID를 AST로 읽고, Java의 직접적인 `CANONICAL.resolve("고정 경로")` 표현에서 registry/run lock을 인식한다. 소스를 실행하거나 운영 모듈을 import하지 않는다. 입력 크기·AST/토큰 수를 제한하고, 누락/중복/상수 재할당/계산식·지원하지 않는 형태를 거부한다. 주석·문자열에 들어 있는 가짜 경로는 인정하지 않는다.

실제 봉인 V8 소스의 판정은 `REGISTRY_PATH_MISMATCH`다. v5 경로를 **메모리에서만** v6로 바꾼 대조 입력은 `MATCH_CONTRACT_ONLY`이며, 파일은 바꾸지 않는다. 이 인식기는 전체 Java/Python 의미 분석기나 컴파일러가 아니며 MATCH도 운영 승인/준비 성공을 뜻하지 않는다. 동적 경로 표현은 별도 지원 없이 거부한다.

`ExternalRegistryBindingOffline`은 파일·네트워크·프로세스·환경 변수·Spring/SDK 의존성 없는 test 소스다. 선택한 registry/run 경로 및 claim/run/hello의 제한된 projection만 받는다. V8의 고정 v6 경로, 정확한 필드 집합·타입, 소비/시작 상태, APPROVED 모드, boolean false, 계정 Long16/17의 순서, scope, launchId, 승인 SHA, 소유자 결합을 검사한다. 잘못된 경로는 다른 입력을 검사하기 전에 거부한다. 예외 메시지는 고정 enum 코드만 포함한다.

입력 projection은 원본 문서 전체의 승인·해시·유효기간·부모·예산·준비 무결성 검증을 대신하지 않는다. 동일하게 위조된 claim/hello의 진위를 이 순수 경계만으로 인증할 수 없다. 이후 연결 시 기존 전체 gate를 유지하고, 검증된 원본에서 projection을 구성해야 한다. 이번에는 운영 파일 reader나 연결 호출부를 추가하지 않았다.

새 Java 검사는 `verify()`에 합성 운영 형태를 직접 전달한다. 정상 결합, 이전/없는/절대/역슬래시/순회 경로, 문서·필드 누락/추가, state/mode/synthetic/account 타입, 잘못된 식별자·scope·launch/승인/소유자 변조, 첫 거부 순서, 입력 불변성과 canary 비노출을 검사한다. 실제 `offline=false` Bridge나 기존 활성화 gate를 호출하지 않는다.

## 실행한 검증과 동기화

- 작업본/Eclipse 각각 Python15·Java16 PASS, 실패/오류/skip/abort0. Python 검사는 socket/winreg/process audit를 차단했다. Java는 JUnit 관련 jar와 새 클래스만으로 별도 target 디렉터리에서 컴파일·실행하며 기존 앱/SDK 클래스와 bytecode를 사용·재컴파일하지 않는다. 자식 환경에는 OS 실행에 필요한 항목만 전달한다.
- Python 명령: `python -B -m unittest discover -s scripts -p test_external_registry_binding_offline.py -v`. Java 명령: `python -B target/external-registry-binding-offline-20261205/run_java.py`. 실행 결과는 양쪽의 `python-result.json`, `java-result.json`에 둔다.
- 새 소스/검사4개·이 문서·진행 기록 총6개를 Eclipse에 선택 동기화한다. 대상 지침/차이를 먼저 확인하고 덮어쓴 진행 원본을 실행본 target에 백업하며 SHA를 대조한다. 검사 helper2개는 새 target 디렉터리에만 복사한다. 로컬 설정·비밀·실제 승인/증거는 복사하지 않는다.
- 작업본 `target/external-registry-binding-offline-20261205`의 baseline/sync-inspection/sync-receipt/final-verification에 기존5582파일 중 진행2개 외5580파일, 이전 실제186파일, 준비 graph3940파일 보존과 양쪽 검사/동기화 결과를 기록한다. 과거 baseline·승인·봉인 report를 재작성하지 않는다.

전체 Maven·실제 계정/DB/TMDB/OpenAI 조회·키 loader·claim·예약·새 후계 준비/실행은 수행하지 않았다. 과거 확인$0.95·미정산$0.89·새 예약$0.00·청구UNKNOWN 및 기존 모델/출력/20초/재시도0 정책은 그대로다. 이번 합성 검사는 실제 응답/11턴/저장/원문 검증이나 소비 V8의 수정 완료를 뜻하지 않는다.

다음 단일 기능은 이 경계를 사용하는 **별도 후계 실행기의 오프라인 연결과 통합 회귀**다. 소비 V8 수정·재봉인·재개와 실제 읽기/유료 실행은 포함하지 않는다. 사용자 키·계정·청구 정보 제공이나 직접 실행은 필요 없다. Eclipse F5만 필요하고 backend 재시작은 필요 없다.
