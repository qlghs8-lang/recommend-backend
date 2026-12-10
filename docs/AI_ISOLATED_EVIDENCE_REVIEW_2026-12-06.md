# 영구 격리 릴리스 fresh reader

`scripts/isolated_evidence_review.py`는 기존 [격리 빌드 작성기](AI_ISOLATED_EVIDENCE_BUILD_2026-12-06.md)의 영구 릴리스 하나를 읽기 전용으로 재검증한다. 기존 계약/작성기/입력 계획/봉인 파일은 변경하지 않았다. 기존 V8/V9 authority·준비·승인도 import하거나 연결하지 않는다.

## API와 신뢰 경계

`review(manifest_sha256, expected_plan_sha256, expected_receipt_sha256, enabled=False)`는 정확한 bool True가 없으면 파일 접근 전에 거부한다. CLI는 인자로 활성화할 수 없다. 경로는 실행 모듈이 있는 승인 checkout의 `.ai-evidence/releases/<manifest SHA>`로 고정되며 임의 디렉터리는 받지 않는다.

세 SHA는 caller가 별도로 검토·고정해야 한다. 선택한 릴리스에서 읽은 SHA를 그대로 기대값으로 넣으면 독립적인 pin이 아니다. 이번 실제 검증은 이전 작업의 보존된 `final-verification.json`에 있는 working/Eclipse별 manifest·receipt SHA와 실제 빌드 결과의 계획 SHA를 고정했다. receipt는 manifest ID 안에 포함되지 않으므로 별도 pin이 필요하다.

파일 SHA와 receipt 일치는 컴파일 실행을 다시 관측하거나 서명/출처를 증명하지 않는다. reader는 `compilerReceiptMatches=true`, `compiledFromSourcesVerified=false`, `executionAuthority=NONE`, readAuthorized/paidExecutionApproved/liveReady=false를 반환한다. 클래스가 실제 소스에서 생성됐다는 제삼자 검증·출력 재현성·실행 권위로 이 결과를 승격하면 안 된다.

## 매 호출의 검사

메타데이터와 현재 입력/사본을 **두 차례 새로 읽고** 집합·SHA를 비교한다. 호출 간 해시 cache는 없다.

- store owner의 checkout/scope/목적/권한을 엄격히 검사하고, writer.lock이나 알 수 없는 store 최상위 항목이 있으면 거부한다. staging/release directory의 재분석 지점도 거부한다. 기존 실패 staging 내부나 다른 릴리스를 읽거나 정리하지 않는다.
- manifest 원본 SHA·canonical JSON·기존 독립 schema·현재 계약 코드 SHA를 검사한다. 계획도 pin/canonical schema와 현재 checkout의 계획 bytes에 일치해야 한다. 중복 필드/float/타입 혼동/알 수 없는 필드·scope/권한 승계를 거부한다.
- 순서 있는 JAR 목록은 manifest와 계획 사이에 같아야 한다. `javac.args`는 현재 작성기의 고정 옵션·Lombok 처리기·processor path·복사본 source path·전체 classpath·정렬된 main 입력으로 재구성하여 대조한다.
- 현재 main Java의 전체 파일 집합, pom.xml, 계약/작성기 소스, 명시한 공개 합성 JSON, 캐시 JAR bytes와 전체 JDK 파일 집합을 매번 해시한다. 소스 추가·삭제·변경, 현재 계획/JAR/JDK/리소스 drift를 거부한다. reader 자체는 기존 빌드 입력을 바꾸지 않도록 manifest에 추가하지 않고 검토 결과에 별도 readerSha256을 기록한다.
- receipt의 전후 입력·작성기/계획/manifest/argfile SHA·실효 옵션·종료0 선언·권한 NONE을 현재 입력으로 재구성하여 정확한 타입과 canonical bytes까지 대조한다. receipt를 다시 pin하더라도 이 의미 검사를 우회할 수 없다.
- 릴리스 inputs/classes/resources/dependencies 및 네 메타 파일의 정확한 집합·SHA, 파일별/총량 제한과 Java17 class header/major를 검사한다. 누락/추가 파일과 불필요한 빈 directory는 거부한다. 실제 릴리스 파일 경로의 Git 제외와 추적된 `.ai-evidence` 파일 부재도 확인한다.

기존 main 소스·작성기·계약의 범위와 달리 새 reader의 변경은 기존 릴리스 ID를 바꾸지 않는다. 새 reader와 테스트의 동기화 SHA는 이번 기록에서 별도로 관리한다. 파일명이 올바르고 Java17 header가 있다는 사실은 완전한 bytecode 의미 검증이나 클래스 실행 성공을 뜻하지 않는다.

## 제한과 검증

읽기 전용 코드에는 compiler/launcher/작성/잠금 생성/자동 복구 호출이 없다. Git 명령은 기존 작성기의 읽기 전용 제외 검사만 사용한다. 기본 샌드박스에서는 Eclipse Git 메타데이터 접근이 제한되므로 해당 실제 검증은 상시 승인된 실행 복사본 검증 권한으로 수행한다.

검토 전체 deadline은120초이며 directory 순회·파일 chunk·Git 전후에 확인한다. Git subprocess는 기존10초 timeout을 유지한다. OS의 단일 파일 I/O나 시스템 호출을 강제 선점하는 hard deadline은 아니다. 파일·노드·깊이·metadata 상한과 JAR96MiB/사본 총512MiB, JDK 파일256MiB/총1GiB 등 제한을 적용한다. 이전 authority/fixture의6초 제한은 변경하지 않는다.

회귀는 공개 합성 fixture의 변조/현재 입력 drift/반복 hash/경로·재분석/시간·크기/권한/비실행·canary 비노출을 검증한다. 실제 기존 working/Eclipse release는 수정 없이 API로 검토한다. 이번에는 javac를 다시 실행하거나 Spring/DB/외부 API를 기동하지 않는다. 정확한 결과는 `docs/AI_PROGRESS.md`와 `target/isolated-evidence-review-20261206`의 JSON에 기록한다.

이 reader는 검사 시점의 bytes 일치를 보고한다. 적대적인 동일 사용자 프로세스의 ABA, 마지막 검사 직후 변경, 전원 장애 내구성, 호스트 Python/Git/OS의 무결성은 보장하지 않는다. 현재 소스/도구가 변경되면 예전 릴리스의 기록을 수정하거나 자동 repin하지 않고 거부한다. 기존 운영 차단·미확인 청구·별도 승인 경계는 유지한다.
