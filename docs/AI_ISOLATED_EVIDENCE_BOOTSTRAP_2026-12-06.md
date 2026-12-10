# 격리 릴리스 로컬 Java bootstrap 스모크

새 `isolated_evidence_bootstrap.py`는 [fresh reader](AI_ISOLATED_EVIDENCE_REVIEW_2026-12-06.md)를 실행 전후 호출하고, 별도 JVM에서 봉인된 main/의존 클래스의 로딩 경계를 검사한다. 애플리케이션 실행이나 새 운영 authority가 아니다. 기존 계약·작성기·reader·계획·릴리스·기존 V8/V9 권위는 변경하지 않았다.

## 실행 범위

`smoke(manifest_sha256, expected_plan_sha256, expected_receipt_sha256, expected_probe_sha256, enabled=False)`는 정확한 True가 없으면 파일/프로세스 접근 전에 거부한다. CLI 인자로는 활성화할 수 없다. 세 릴리스 pin과 새 공개 Java 검사기 원본 SHA를 요구하며 임의 클래스·main·클래스패스·출력 경로를 받지 않는다. 이번 runner의 릴리스 pin은 앞 작업에서 보존한 release-pins를 그대로 사용한다. 새 검사기는 이번에 작성·선택 동기화한 소스의 SHA를 확인한다.

1. 기존 reader의 전체 검토를 통과해야 한다. reader는 소스/JAR/JDK/릴리스에 두 차례 fresh hash를 수행한다.
2. 고정 target 작업 아래 배타 UUID run을 만들고 검사기 원본·manifest의 정확한 클래스 이름/순서 있는 JAR 목록을 기록한다. 검사기만 `javac --release17 -encoding UTF-8 -proc:none`으로 컴파일한다. probe classpath에는 자신의 출력 directory만 넣으며 기존 앱/IDE 클래스를 포함하지 않는다.
3. 고정 JDK17의 별도 java.exe를 실행한다. 검사기 JVM은256MiB heap을 사용하며 attach/perfdata를 끄고 환경에서 JAVA_TOOL_OPTIONS/JDK_JAVA_OPTIONS/CLASSPATH/PATH를 전달하지 않는다. javac/java 각각30초 timeout, stdin/stdout/stderr DEVNULL이며 제한된 결과 JSON만 읽는다. 앱 설정·사용자 환경 토큰·비공개 대화는 입력이 아니다.
4. 자식이 성공한 경우 결과의 정확한 schema/타입/집계/비실행 선언, 검사기 class 집합/SHA·입력 목록·원본을 대조한다. compiler/Java 실패·timeout에도 실행 후 reader를 시도하며, 검토 실패 또는 입력 변화가 있으면 성공 결과를 발급하지 않는다. 선행 검토가 실패하면 자식은 실행하지 않는다. 실패 run은 자동 삭제/재시도하지 않는다.

reader의120초 제한은 전후 각각 적용되며 이전 authority의6초 제한을 변경하지 않는다. OS I/O를 선점하는 전체 hard deadline은 아니다. target에는 새 probe 출력만 만들며 공유 target/classes·target/test-classes 및 .ai-evidence 릴리스를 쓰지 않는다. 검사기 class 두 파일은 컴파일 직후·자식 실행 후 새 SHA로 대조한다.

## Java 검사기의 로딩 경계

`scripts/java/IsolatedBootstrap.java`의 전용 SecureClassLoader는 platform classloader만 부모로 둔다. 명시한 릴리스 classes와 순서 있는 JAR만 직접 읽고, JarFile의 Java17 multi-release 선택을 사용한다. URLClassLoader/ServiceLoader/프레임워크 bootstrap은 호출하지 않는다. 실제 JAR13개에 존재하는 JarIndex와 JAR manifest Class-Path를 따라 별도 JAR/URL을 열지 않는다. outer JVM의 ambient classpath도 앱 의존성 fallback으로 사용하지 않는다.

manifest의 모든 application class를 `Class.forName(name, false, loader)`로 로드하고 각 CodeSource가 릴리스 classes인지 검사한다. `RecommendApplication.main(String[])`는 public static void 서명만 확인한다. 메서드를 호출하거나 객체를 생성하거나 annotation 값을 평가하지 않는다.

확인된 고정 의존 anchor는 SpringApplication, SpringBootApplication, jakarta.persistence.Entity, OpenAIClient, Jwts 다섯 개다. 초기화 없이 로드하고 CodeSource가 명시한 JAR에 속하는지 확인한다. class당 최대4MiB, findClass 최대4096회, 앱2048개/JAR256개 상한을 둔다. 외부 서비스/DB/모델 클라이언트의 메서드를 호출하지 않는다.

`applicationInitializationRequested=false`는 검사기가 앱/의존 클래스 초기화를 요청하지 않았음을 뜻한다. JDK와 검사기 자체는 JVM에서 실행된다. 클래스 로딩은 일부 supertype 의존성만 해석하며 모든 method body/type/native/resource의 런타임 closure를 검증하지 않는다. package sealing/signature/표준 Spring classloader 동작·Spring 컨텍스트 기동·실제 앱 기능 성공을 인증하지 않는다.

## 검증과 권한

회귀는 기존61개에 새19개를 더한다. 새11개는 mock orchestration이며, 새8개는 실제 javac/JVM으로 공개 합성 fixture를 검사한다. 합성 클래스에는 초기화되면 AssertionError를 던지는 static initializer와 호출되면 실패하는 main이 있다. 스모크 성공과 별도 초기화 negative control 실패를 함께 확인한다. 누락 클래스·잘못된 main·선언 밖 ambient/manifest/INDEX JAR fallback·앱의 JAR anchor 사칭·경로 이탈도 거부한다.

별도 실제 실행은 보존한 working/Eclipse 릴리스에서 앱 클래스219개와 의존 anchor5개를 검사한다. 정확한 시간·결과는 AI_PROGRESS와 이번 target의 actual-bootstrap-result/python-result/final-verification에 기록한다. helper를 컴파일·실행한 것이며 RecommendApplication.main/서버/서비스DB/외부·유료 API는 실행하지 않는다.

결과의 probeCompilerExecuted/probeJvmExecuted는 true이지만 executionAuthority는 NONE이고 readAuthorized/paidExecutionApproved/liveReady는 false다. 이전 reader와 마찬가지로 서명·컴파일 출처 attestation·적대적 동일 사용자 ABA·마지막 검사 직후 변경·강제 종료/전원 장애 복구·호스트 무결성은 보장하지 않는다. 기존 운영 차단이나 과거 승인·청구 상태를 승계/완화하지 않는다.
