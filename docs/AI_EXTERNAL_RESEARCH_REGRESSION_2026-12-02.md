# 수정 제품 고정 11턴 오프라인 통합 회귀

2026-12-02 KST. `EXTERNAL_RESEARCH_OFFLINE_REGRESSION_V2`. 유료 실행 기능 없는 별도 오프라인 연결이다. 기존 실행 승인·paid 잠금을 재사용하거나 새 유료 슬롯을 만들지 않는다.

## 현재 제품과 과거 자료의 연결

새 `external_research_regression.py`는 과거 manifest 5개와 연결된 상위 manifest 3개, 직전 분류 지침 수정 검증 결과를 해시로 고정한다. 이전 139소스 중 OpenAiClient만 직전 수정 검증에 기록된 해시로 대조하고 나머지 소스·133개 과거 증거는 그대로 검증한다. frozen driver의 자체 소스·진단 모듈은 수정하지 않는다. 기존226 bytecode에서 허용된 변경은 OpenAiClient 및 그 컴파일러 생성 $1 class뿐이다.

이 검사는 과거 준비를 통과시키는 우회가 아니다. 과거 driver/diagnostic driver의 기존 check는 계속 차단되며, 새 오프라인 준비가 현재 제품을 독립적으로 고정한다. 준비는 각 checkout의 `target/external-research-regression-preparation-20261202/prepared-v2.json`에 최초 한 번 기록하고 변경되면 재핀 없이 거부한다. 과거 증거는 원래 작업본의 canonical 경로만 읽는다.

초기 v1은 작업본에서 통과했으나 Eclipse의 작업 전부터 존재한 Java19개·로컬설정1개 차이 때문에 실행 전에 거부됐다. v1 준비는 수정/삭제하지 않고 별도 retirement 기록과 해시로 보관했다. v2는 작업 전 target-before 증거와 대조한 Eclipse 기존20입력 및 그 컴파일 산출물을 별도 고정한다. 채팅 제품 OpenAiClient는 이 예외로 덮어쓸 수 없다. 무관 소스나 설정을 복사하지 않으며 두 checkout 전체의 동일성을 주장하지 않는다. 작업본은 원래139소스 중 검토한1개 수정만 허용하고, Eclipse는 보존된 기존 상태 위에서 같은 채팅 수정과 통합 검사를 검증한다.

각 모의 실행은 새 `target/external-research-regression-offline-v1/<32자리 hex UUID>` 아래에만 쓸 수 있다. paid 경로·상위 경로·우회 경로는 허용하지 않는다. 실행마다 `offline-binding.json`에 현재 입력을 기록하고 Java handshake 직전에 재검사한다. 불변 prepared manifest가 이미 있으면 그것도 대조한다. 준비 전 개발 검사는 동일 입력 스냅샷으로 실행하고 검사 완료 후 준비를 고정한다.

## 검증 경계

새 Java `ExternalResearchRegressionTest`는 기존 `ExternalIntegrationV2DriverCheck.run`의 offline 모드만 호출한다. 실제 SDK/loopback HTTP/JWT/독립 H2·대화 저장/재조회·소유권·비소유자404/무인증401·카탈로그 공개식별 불변·4방22메시지를 검사한다. AI/TMDB/검색 결과는 고정 합성이며 원문 지지나 실제 모델 판단은 검증하지 않는다.

새 연결은 `DiagnosticSession`을 명시적으로 선택하고 exact SyntheticTransport만 받는다. 모든 분류 요청에서 수정된 OTT/관람평/흥행 목적별 안내와 외부 작품 지원 문구를 확인한다. 기존 고정11턴·분류11/웹5·출력800/턴20초·합성 예약최대$1.37·무재시도 가드를 유지한다. 모의 실행의 속도 제한 시계·독립 앱 설정은 기존 offline 검사 방식이며 실사용 한도 변경이 아니다.

합성 A3의 referenceTurn=2 거부 검사는 4요청의 알려진 사용량 → 안전 진단 REFERENCE_TURN → 중단, A3 저장/후속발송 없음·합성 예약$0.29 보존을 확인한다. 실제 과거 A3의 거부필드와 원인은 UNKNOWN이며 이 합성을 그 원인으로 해석하지 않는다. 정상 모의 실행의 자동 source review는 원문 검토나 사람 판정이 아니다.

## 실행

```powershell
.\mvnw.cmd -o -q '-Dtest=ExternalResearchRegressionTest,ResearchClassifierInstructionsTest' test
python -m unittest discover -s scripts -p test_external_research_regression.py -v
python scripts/external_research_regression.py --prepare
python scripts/external_research_regression.py --check
```

새 CLI 기본값은 DISABLED다. `--live`와 `--approved-entry`는 파일/키 조회나 원장 생성 전에 거부한다. 실제 제공자 transport·서비스 MySQL 연결·유료 실행 승인 검증 기능은 구현하지 않는다. 실행 과정과 양쪽 검사 결과·동기화는 최신 AI_PROGRESS 및 `target/external-research-regression-work-20261202/final-verification.json`에 기록한다.

과거 실제 paid13파일/잠금·미확정 예약$0.29·실청구UNKNOWN·전체 실제 통합 미완료 상태를 유지한다. 이 오프라인 준비에는 최신 출처/가격/예산·계정 상태의 실제 갱신이 포함되지 않는다. 추가 사용자 설정이나 백엔드 실행은 필요 없다. Eclipse에서는 동기화 후 F5만 하면 되고 운영 백엔드는 꺼도 된다.

다음 단일 작업은 별도 실제 재검증 계획을 구체화하는 것이다. 새 실행의 필요 최소 시나리오/진입점·기존 잠금 보존 방식·현재 청구와 예산·출처 갱신/원문 대조·승인 조건을 검토 가능한 문서로 정리한다. 새 유료 실행은 그 계획 검토·명시 승인 전 진행하지 않는다.
