# V9 독립 계약·public reader — 기본 비활성

이 문서는 코드 작성 계약이다. 실제 실행 승인, 승인 요청서, 실행 가능한 준비 봉인이 아니다. CLI는 `V9_PREPARATION_DISABLED`이며 Java CLI도 기본 비활성이다. 성공 반환은 `V9_BINDING_REVIEW_ONLY`/`operationallyApproved=false`/`liveReady=false`로 고정한다. Grant·Session·claim 생성·예약·서비스 시작 callback은 제공하지 않는다.

## 독립 식별자와 부모

- scope `EXTERNAL_RESEARCH_USAGE_V9`, 읽기 scope `EXTERNAL_RESEARCH_USAGE_V9_READONLY_V1`.
- registry `target/external-integration-paid-registry-v7/successor.lock`.
- run `target/external-research-usage-v9-approved-v1/run.lock`.
- 읽기 증거 `target/external-research-usage-v9-readonly-v1`.
- 준비 `target/external-research-usage-v9-preparation/prepared-v1.json`.
- 새 읽기/유료 승인 파일 이름은 각각 `target/external-research-usage-v9-readonly-approval-v1.json`, `target/external-research-usage-v9-paid-approval-v1.json`.

위 실제 경로는 이번 작업에서 생성하거나 읽지 않는다. 회귀는 별도 `target/external-research-usage-v9-contract-offline/<UUID32>` 아래의 공개 가짜 파일만 사용한다. fixture root와 `syntheticOnly=true` 결과가 이를 표시하며, 내부 가짜 기록은 실제 형태의 false/16·17을 직접 전달해 검증한다. 기존 기록을 변환·보정하지 않는다.

부모는 소비 registry v1/v2/v3/v4/v6와 실패 V7 읽기·소비 V8 읽기를 포함한 기존 실제186개다. v5 부재를 유지한다. canonical 부모 map SHA는 `46469968aeb8ba97817d7602facb936560881f5412f540723b6139d1d3280398`이다. 기존156 검증과 V8 실제30 SHA/종료 journal 체인을 매번 다시 검사한다. v6 parent registry는 기존과 같은 launchId/approvalSha256/파일SHA 형태, terminal은 DRIVER_STOPPED_REVIEW_REQUIRED/scenario=null/reservedUsd="0"/journal 파일SHA를 사용한다. 기존 승인 재사용·재개·재봉인 기능은 없다.

## 승인·준비 schema

구현의 READ_KEYS/PAID_KEYS/PREPARED_KEYS/CLAIM_KEYS가 정확한 허용 필드 집합이다. 기존 승인과 호환되지 않는 독립 scope와 successor 필드 `explicitSuccessorOfConsumedV1V2V3V4V6AndV7V8ReadOnly`를 요구한다. 기존 V8 승인의 scope/flag를 바꾸어 통과시키는 adapter는 없다. V8 frozen exact-type/validity/limits 권위를 그대로 호출하며 기존 파일은 수정하지 않는다.

양쪽 실행물 SHA, 계약SHA, 부모SHA, 정책SHA, 읽기/유료 명시적 true, timezone 있는 최대30분 승인, 부모5개 집합, 읽기4/2/5, 계정16/17, 기존 checks와 limits, readiness/facts 파일SHA를 대조한다. prepared는 PREPARED_NOT_APPROVED/liveReady=false/paidExecutionApproved=false만 허용한다. 준비 파일 바이트SHA는 호출자가 별도 신뢰 경로로 제공해야 하며, reader가 준비물을 생성하거나 스스로 재봉인하지 않는다.

새 index는 양쪽 V9 소스·검사·이 문서·새 bytecode 그룹을 포함한다. 매번 fresh file/group proof를 실행한다. executionArtifacts의 각 SHA는 해당 checkout의 index files와 groups 및 공통 .m2 jar pins를 canonical JSON digest한 값이다. sourceManifestSha256은 working SHA와 같아야 한다. 계약SHA는 index에 묶인 양쪽 이 문서 SHA와 같아야 한다. 기존 O8.context의 frozen 준비 검증과 새 후보 증명은 별개이며 기존 준비물을 갱신하지 않는다. 이전 checkpoint6초·공유20초 정책을 바꾸지 않는다.

정책SHA `10cd0305e713fbc7efdf193cef8fc8a91b0c02f972b4b1b8734d2c9949cc058e`를 유지한다. 과거 확인$0.95/미정산$0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING이다. 새 cap1.50/전체5.00, gpt-6-luna Standard/store=false, 분류11+웹5/SDK6·60초/재시도0/턴800·분류544/공유20초/전체900초를 변경하지 않는다. 이번 실제 예약0이다.

## reader와 경계

PublicReader는 7개의 고정 공개 artifact 경로만 읽는다. canonical 운영 조회 코드는 작성되어 있으나 CLI 진입은 없고 이번에는 호출하지 않는다. Eclipse 운영 조회를 거부한다. fixture는 정확한 전용 UUID root만 허용한다. 실제 모드는 호출자 시각 override를 거부한다.

경로 canonical성, 모든 component의 symlink/junction/reparse, 일반 파일/150000바이트 상한, open 전후 file ID·mode·size·mtime을 검사한다. Windows path-stat/handle-fstat ctime 차이는 식별에 사용하지 않는다. 바이트SHA와 전체 재읽기를 추가한다. JSON은 UTF-8·중복키/NaN 거부·4096노드/16깊이·키128/문자열4096을 제한한다. readiness/facts는 이 단계에서 SHA만 검사한다.

승인→claim/run/hello 원래 값→fresh 기존 준비/부모/새 후보 증명→전체 재읽기→승인 만료 재검사의 순서다. 한 reader 인스턴스는 성공/실패 후 재사용할 수 없고 동시 진입도 한 번만 허용한다. 이는 관찰 인스턴스의 메모리 잠금이며 durable 실행 claim이 아니다. 수정 후 새 inspector를 만드는 행위도 실행 권한을 만들지 않는다.

Java의 독립 V9 verifier는 기존 경계와 같은 첫 거부 순서를 유지한다. Python이 검증한 고정 공개 필드만 bounded ASCII stdio로 보낸다. boolean/계정/ID/경로/scope를 포함한 원래 필드를 그대로 대조하며 임의 원문·키·값·예외 메시지를 출력하지 않는다. `PUBLIC_FIXTURE_V1` 모드조차 검사 결과만 출력하고 서비스는 시작하지 않는다.

## 검증과 남은 범위

양쪽 checkout의 실행한 검사와 해시 보존 결과는 `target/external-research-usage-v9-contract-20261205/*-result.json`, `final-verification.json` 및 AI_PROGRESS에 기록한다. 합성 회귀의 prepared/approval/claim은 UUID fixture에만 쓰며 실제 증거와 구분한다. 후보 index는 오프라인 검사 metadata이고 승인/운영 준비 봉인이 아니다.

이번 기능은 독립 계약·reader·Java 경계 결합이다. readiness receipt/계정/공개 작품 사실의 전체 의미 검증, facts의 최신성/출처 검토, 독립 durable claim·전체 driver 연결은 아직 없다. 따라서 이 reader의 MATCH를 실제 실행 gate로 사용할 수 없다. cold frozen 준비 proof 성능 안정성도 보장하지 않는다. 다음 단일 기능은 V9의 전체 readiness/facts 의미 검증과 단일 소비 경계를 합성 환경에서 결합하는 것이다. 실제 읽기/유료 실행은 포함하지 않는다.
