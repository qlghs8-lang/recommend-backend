# 격리 javac 빌드·seal 작성기

`scripts/isolated_evidence_build.py`는 [독립 계약 V1](AI_ISOLATED_EVIDENCE_CONTRACT_2026-12-06.md)에 맞는 로컬 컴파일 증거를 만든다. 실행 권한은 항상 NONE이며 과거 V8/V9 준비·승인·청구 증거와 연결하지 않는다. CLI는 인자와 무관하게 비활성이고, Python API도 `enabled is True`와 caller가 고정한 입력 계획 원본 SHA가 필요하다. 이번 실제 검증은 target 아래 `run_actual.py`가 명시적으로 이 API를 호출했다.

seal은 검증한 입력/출력과 manifest를 내용 주소 아래 배타 게시한다는 뜻이다. 서명, OS 쓰기 금지, 운영 실행 승인 또는 제삼자가 신뢰할 수 있는 compiler attestation을 뜻하지 않는다.

## 고정한 공개 입력

- `src/main/java`의 전체 파일 집합을 조사하며 Java 외 파일·재분석 지점·경로 별칭을 거부한다. 모든 main Java, pom.xml, 계약/작성기 Python 소스를 복사하고 해시한다. test Java 전체나 환경 설정은 이 프로필에 포함하지 않는다.
- `scripts/isolated_evidence_build_plan.json`은 기존 캐시 classpath의 **JAR만** 순서를 보존하여 상대 Maven 경로·SHA로 고정한다. 기존 classes directory를 사용하지 않으며 Maven/Gradle 해결·다운로드·플러그인을 실행하지 않는다. 165개에는 테스트/런타임 JAR도 들어 있으므로 최소 compile classpath나 Maven 전이 의존성 해결 결과라고 주장하지 않는다.
- 고정 JDK17.0.17.10의 전체 파일 492개를 집합/SHA로 고정한다. compiler/runtime fingerprint는 동일한 전체 JDK 파일 map의 canonical JSON SHA다. java.exe/javac.exe 두 파일만의 해시가 아니다. JDK 자체는 복사하지 않고 컴파일 전후 원래 위치에서 재검사한다. 호스트 Python/Git/Windows는 신뢰 기반이며 봉인한 도구 closure에 포함하지 않는다.
- 공개 합성 리소스는 `src/test/resources/chat/title-boundary-v1.json` 한 개다. application.properties, .env, 자격 증명, 사용자 대화, 서비스 DB를 읽거나 복사하지 않는다.

입력 계획은 변경 사항을 자동 수용하지 않는다. JAR/JDK 업데이트가 있으면 기본 거부하며 새 계획을 별도로 검토해야 한다. Java 소스의 현재 전체 집합은 빌드마다 새로 결합하므로 소스 변경은 새 릴리스 ID를 만든다. working/Eclipse의 checkout 이름과 서로 다른 로컬 소스도 별도 ID에 반영한다.

## 컴파일과 저장

`.ai-evidence/`는 양쪽 프로젝트의 기존 `.gitignore`에 항목만 덧붙여 제외했다. 작성기는 추적된 파일이 없는지와 실제 staging/release 파일 경로가 Git에서 제외되는지 검사한다. owner marker, 배타 writer.lock, UUID staging directory를 사용한다. 이미 있는 릴리스는 덮어쓰지 않는다. 실패 시 staging을 남기며 lock만 자신의 토큰과 일치할 때 제거한다. 강제 종료 후 남은 lock은 자동 삭제하지 않는다.

복사한 입력만으로 javac를 호출한다. 계약의 공통 flags `--release 17 -encoding UTF-8 -parameters`에 고정 `-implicit:none`과 명시한 Lombok 처리기를 더한다. processor path에는 고정한 Lombok 1.18.42 JAR만 넣는다. 전체 명령은 seal 내부 `javac.args`와 receipt에 결합하며 shell을 사용하지 않는다. 원래 소스/IDE 출력으로의 암묵적 fallback은 없다. JAVA_TOOL_OPTIONS/JDK_JAVA_OPTIONS/CLASSPATH 등은 전달하지 않고 compiler timeout은 120초다. compiler 출력은 대화/로그로 반사하지 않는다.

원본 소스·리소스·JAR·JDK를 복사 전, compiler 직전/직후, seal 직전에 재검사한다. 컴파일된 Java17 class의 집합·SHA·magic/major와 실제 main class 존재를 확인한다. manifest는 기존 독립 계약의 엄격한 parser로 검사한다. 릴리스 사본 전체를 seal 전후 새 해시로 대조하고 추가 파일·불필요한 빈 directory도 거부한다. 성공한 staging은 같은 저장소의 `releases/<manifest bytes SHA>`로 rename한다. Windows의 기존 목적지 거부를 사용하며 부분 실패나 동시 작성 시 다른 내용을 덮어쓰거나 재귀 삭제하지 않는다.

저장 내용은 `inputs/`, `classes/`, `resources/`, `dependencies/`, `manifest.json`, `build-plan.json`, `receipt.json`, `javac.args`다. receipt는 컴파일 종료0·실효 옵션·전후 입력·작성기/계획 SHA를 기록한다. manifest ID는 receipt의 서명이 아니며 나중에 receipt만 믿어 실제 컴파일 출처를 승격하면 안 된다. 별도의 영구 릴리스 fresh reader는 다음 기능이다.

실제 openai-java-core-4.105.0.jar는 76,320,245 bytes여서 계약의 JAR별 상한을 32MiB에서 **96MiB**로 조정했다. 총 사본 상한은 512MiB다. JDK의 외부 fingerprint 조사는 별도 1GiB 총량/파일별256MiB/2048개 계획 상한을 둔다. main Java 1000개, 계약 classes 2048개, descriptor 1MiB, tree 6000노드/깊이32 등 제한은 유지한다. 이 전체 빌드는 이전 fixture reader의 6초 검증과 다른 작업이며 원래 authority의 제한을 변경하지 않는다.

## 검증 범위와 한계

양쪽 실제 javac 성공과 unit 회귀의 결과·시간·릴리스 ID는 `docs/AI_PROGRESS.md`와 이번 target의 JSON에 기록한다. unit 회귀는 가짜 compiler/공개 fixture이고 실제 javac 검증은 별도 실행이다. source profile의 전체 main Java 집합과 compile 성공을 관측했으나 Maven 전체 테스트, test Java 컴파일/실행, Spring 기동, Java/H2 런타임, 전체 애플리케이션 의존성/리소스 closure는 검증하지 않았다. `dependencyResolutionVerified=false`, `applicationStarted=false`, `liveReady=false`다.

이 저장소는 IDE/Maven clean 수명과 분리되지만 악의적인 동일 사용자 프로세스의 잠깐 변조 후 복구(ABA), 강제 종료/전원 장애 내구성, OS 격리 또는 출력 재현성은 보장하지 않는다. 입력/사본은 검사 시점 사이에도 변경될 수 있으므로 이 receipt를 실행 권위로 쓸 수 없다. stale lock이나 실패 staging은 검토 없이 자동 정리하지 않는다. 실제 운영 권위·새 승인/claim/예산·외부/유료 실행은 계속 별도 미구현 범위다.
