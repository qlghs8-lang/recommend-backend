# 독립 격리 증거 계약 V1 — 설계와 오프라인 검증

이번 범위는 `isolated_evidence_contract.py`의 새 descriptor와 합성 fixture 검증이다. 원래 V8/V9 검증기·준비·승인·유료 증거는 변경하지 않는다. 실제 영구 저장소 설치, 복사/컴파일/seal 작성기, 새로운 실행 권위, 운영 준비·승인/claim/예약/유료 발송을 구현하거나 실행하지 않는다. 설정·비밀·서비스DB·외부 조회도 없다.

## 별도 저장 구조

향후 저장 위치는 각 checkout의 `.ai-evidence/releases/<manifest 원본 bytes SHA-256>`다. 내용 주소는 descriptor 내용이 바뀌면 다른 ID가 되게 한다. `target` 밖이므로 IDE 빌드 출력 및 일반 Maven clean과 수명을 분리할 수 있다. 이번에는 순수 `planned_location()` 문자열만 계산하며 실제 directory나 `.gitignore`를 변경하지 않는다. 작성기를 구현할 때 이 저장소의 Git 제외와 소유권·배타 생성·부분 실패/동시 작성/변조 검사를 먼저 적용해야 한다.

descriptor는 절대 경로/사용자 선택 출력 경로를 받지 않는다. 릴리스 내부 논리 경로만 허용한다. 검사에 공유 `target/classes`/`target/test-classes`를 넣지 않고, 소스/빌드 입력과 결과를 별도 저장한다. 작업본과 Eclipse는 checkout 이름을 포함한 별도 descriptor/ID를 사용한다. 양쪽의 서로 다른 로컬 소스를 정규화하거나 동일한 것으로 가정하지 않는다.

| 항목 | 결합 내용 |
| --- | --- |
| sources | 명시한 Java/Python 소스와 pom.xml의 경로·SHA; 릴리스 입력 사본과 현재 소스를 모두 재검사 |
| classes | 릴리스 전용 classes directory의 정확한 파일 집합·SHA |
| resources | 명시한 공개 합성 chat JSON; 환경/application.properties 등은 제외 |
| dependencies | 순서 있는 논리 JAR 이름·SHA; 릴리스 내부 의존성 bytes와 대조 |
| build | JDK17, compiler/runtime fingerprint 선언, 고정 UTF-8/--release17/-parameters, 검증된 실제 main 이름, 전후 입력 digest |
| validatorSha256 | 현재 새 검증 모듈의 SHA |
| historicalLineage | 원래3940 index/기존 부모·정책/이전 namespace 결과 SHA의 역사적 참조 |
| authorization | executionAuthority=NONE; inheritedAuthorization/readAuthorized/paidExecutionApproved=false |

Java17/main 이름은 실제 pom.xml/RecommendApplication.java에서 확인했다. build 입력 digest는 소스·순서 있는 의존성·compiler/runtime 선언·고정 flags를 포함한다. 클래스패스 순서가 바뀌면 입력 digest와 릴리스 ID도 바뀌어야 한다. 도구 fingerprints가 descriptor에 있다는 사실은 실제 도구로 컴파일했다는 증명이 아니다.

## 독립성 및 승인 경계

새 scope는 `ISOLATED_EVIDENCE_CONTRACT_V1`이다. 기존 `EXTERNAL_RESEARCH_USAGE_V9` scope나 준비/승인 schema와 호환시키지 않는다. 새 검증 모듈은 legacy authority를 import하거나 호출하지 않는다. 원래 index의 mutable 경로 거부를 성공으로 바꾸거나 snapshot 경로를 원래 권위에 주입하지 않는다. 과거 증거는 계보이며 과거 승인/예산/claim을 승계하지 않는다. 역사적 SHA 참조 자체도 과거 권위 전체 재검증을 의미하지 않는다.

기존 동결 index는 보존되며 원래 경로의 추가82개 때문에 계속 `PROOF_EXACT_SET`으로 거부되는 상태다. 새 descriptor 검토는 이 거부를 해제하지 않는다. 실제 운영 연결에는 새로 검증된 전체 빌드 입력/도구/출력, 현재 소스·설정 경계, 현재 사실·예산·유효기간과 별도 명시적 권한을 결합하는 독립 authority가 필요하다. 이번에는 그 authority/승인 발급기가 없다.

## 현재 검증 범위

공개 API는 기본 비활성 `review_fixture()`뿐이며, 고정 작업 directory 아래 소유 UUID·정확한 fixture marker가 필요하다. 실제 저장소/워크스페이스를 받을 수 없다. CLI 인자는 활성화 기능이 없다.

원본 descriptor SHA를 먼저 검사하고 중복 JSON 필드/정확한 타입/경로 이탈/Windows 대소문자 별칭/재분석 지점을 거부한다. 릴리스의 추가·누락 파일과 불필요한 빈 directory도 거부한다. 매번 두 차례 새 해시로 선언 파일과 현재 소스 사본을 검사한다. 1MiB descriptor, 노드/깊이/파일 수·파일별 크기·총512MiB·6초 검사 제한을 둔다. 실제 최대 크기의 전체 프로젝트 성능은 아직 측정하지 않았다. 영구 동시 잠금/전원 장애 원자성도 증명하지 않는다.

반환값은 **ISOLATED_EVIDENCE_OFFLINE_REVIEW_ONLY**이며 syntheticOnly=true, readAuthorized/paidExecutionApproved/liveReady=false다. 선언 bytes의 무결성만 검사하므로 다음 항목도 false다.

- sourceSetCompleteVerified: 실제 transitive source closure가 모두 포함됐는지 미검증
- compiledFromSourcesVerified: 실제 compiler 실행·소스/bytecode 재현성 미검증
- dependencyClosureVerified: 필요한 모든 JAR/도구 런타임이 포함됐는지 미검증

이 세 항목은 추후 격리 빌드 작성기/증거 검증의 책임이다. caller가 꾸민 동일한 해시 목록을 실행 권한으로 신뢰하면 안 된다. 현재 fixture의 class/JAR/toolchain 값은 합성 bytes/선언이며 Java/JAR 유효성이나 실행 성공을 측정하지 않는다. 텍스트 안의 지시문도 실행하거나 결과로 반환하지 않는다.

## 검증과 다음 작업

양쪽 회귀에서 공유 IDE 출력 변화의 무관성, 현재 소스/사본/클래스/리소스/의존성 변조 거부, 클래스패스 순서·빌드 전후 digest, 기존 scope/승인 승계 거부, 기존 V9 parser의 새 계약 거부, 경로/JSON/크기/시간·반복 hash·비밀 canary 비노출을 확인한다. 정확한 명령·결과·기존 파일 보존은 AI_PROGRESS에 기록한다.

다음 단일 기능은 새 계약에 맞는 기본 비활성 **격리 빌드·seal 작성기와 로컬 실제 javac 검증**이다. 명시한 소스/의존성/도구의 완전성·출처와 컴파일 전후 상태를 확인하고, 별도 저장소를 배타 생성해야 한다. 기존 권위 연결/과거 승인 승계/실제 서비스·비밀·외부·유료 실행은 제외한다. 이번에는 시작하지 않는다.
