# V9 readiness/facts 의미 검증과 합성 단일 소비

이번 기능은 기존 V9 계약·reader를 보존하면서 readiness/facts 의미 검사와 durable 단일 소비 경계를 **합성 폴더에서만** 결합한다. 실제 승인/사전 읽기/서비스/유료 단계가 아니다. 기본 CLI는 `V9_SEMANTIC_DISABLED`다. 운영 constructor·비밀 loader·transport·예약·launch API가 없다. 정상 Java 인계도 `V9_SEMANTIC_SYNTHETIC_REVIEW_ONLY`, `syntheticOnly=true`, `operationallyApproved=false`, `liveReady=false`다.

## 검사 권위와 고정 입력

- 기존 V9 승인/준비/claim/run/hello schema와 frozen exact type·유효기간·limits를 그대로 사용한다. 기존 파일·준비·bytecode·승인·소비 상태는 수정하지 않는다. V8 승인을 V9로 바꾸는 adapter는 없다.
- 기존 부모186·frozen 준비3940·이전 V9 index110을 보존한다. 새 index는 양쪽 새 Python/검사/이 문서/helpers/runner bytecode도 포함한다. Consumer는 새 소스 coverage를 요구하며 V9 EvidenceAuthority가 매번 실제 fresh proof와 artifact identity를 검사한다. 기존6초 checkpoint와 공유20초 정책을 바꾸지 않는다.
- fixture root는 기존 V9의 `target/external-research-usage-v9-contract-offline/<UUID32>` 직계 자식만 허용한다. 첫 파일은 고정 `semantic-fixture.json`이고 정확히 syntheticOnly=true/purpose=V9_SEMANTIC_CONSUMPTION_ONLY여야 한다. canonical 운영 root는 Consumer가 받지 않는다.
- 고정26개 공개 파일만 캡처한다. 기존 bounded reader의 JSON/파일 ID·mtime·SHA/재읽기를 유지하며, readiness 하위 파일 집합을 전후 대조한다. symlink/junction/reparse/특수 파일·깊이4/열거64 초과를 차단한다. 임의 파일이나 경로를 열지 않는다.

## readiness 의미

정확한 V9 scope/보고 schema와 source artifact, 승인 원본 bytes, 읽기 claim owner/시각/승인SHA, account-driver owner를 검사한다. 13개 영수증과 4개 evidence 파일의 집합/SHA를 대조한다. TMDB4/SQL2/account HTTP5·OpenAI0·DB쓰기0·paidExecutionApproved=false의 타입과 값이 모두 정확해야 한다.

공개 local snapshot의 catalog/mapping/columns/engines를 기존 frozen 순수 parser로 재검사한다. 고정 영화352/1154154·외부 TV 부재/동명 TV 부재, 스키마 준비 및 전후 facts 일치를 검사한다. 계정 비밀/DB 연결은 사용하지 않는다. TMDB는 고정 TV261145/영화1154154/TV236956의 media·ID·제목·날짜·공식 URL·시각을 검사한다. 요청 종류와 순서4개, DB 배치2개, claim→DB/TMDB→계정→readiness 시각 순서를 대조한다.

account 보고는 정확한 계정16/17·로그인200 두 번·인증된 없는 방404 두 번·미인증401·JWT 서명 확인 true·쓰기/API0을 요구한다. 보고를 검사하는 회귀이며 실제 인증을 재수행하지 않는다. 이 결과만으로 공개 작품이나 계정의 현재 실상태를 인증하지 않는다.

## facts 의미

scope가 없는 frozen `_Engine.validate_facts`를 원본 그대로 호출한다. adapter는 고정된 기존 공개 정책 파일 경로와 합성 시각만 제공하고, 정책 bytes SHA `10cd0305e713fbc7efdf193cef8fc8a91b0c02f972b4b1b8734d2c9949cc058e`를 먼저 확인한다. 원본 facts·승인·필드를 변환하지 않는다. frozen synthetic 분기의 정책 부분검사에 더해 전체 정책 bytes pin을 적용한다.

기존 고정 가격/model/tier/options와 최대30분 관측 시각, 허용 domain 집합·reviewReady=true/humanReview=PENDING을 검사한다. 이는 합성 facts의 계약 검사다. 최신 공식 요금을 새로 조회하거나 최신임을 주장하지 않는다. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED를 유지한다. 기존 확인 시각은 기존 정책과 대조만 하며 재질문/청구 조회0이다. 모델·턴800/분류544·예산·재시도0 정책을 변경하지 않는다.

## 단일 소비와 인계

consume 순서는 capture→승인→readiness→facts→V9 binding/전체 fresh proof→전체 재캡처/시각 재검사→exclusive mkdir→consumed.json exclusive write/flush/fsync다. 슬롯은 fixture 아래 `synthetic-semantic-consumption`이며 schemaVersion/state/syntheticOnly=true/owner/launch/승인SHA/전체 evidence digest만 쓴다. 실제 registry-v7이나 운영 claim이 아니다.

디렉터리 생성 뒤 쓰기/fsync가 실패해도 해당 슬롯을 복구하거나 삭제하지 않는다. 같은/새 Consumer 및 다른 프로세스는 이미 있는 빈 폴더까지 소비 상태로 간주한다. mkdir 원자성이 프로세스 간 승자를 한 명으로 제한한다. 파일 fsync는 수행하나 전원 손실 시 Windows directory metadata의 영속성까지 인증하지는 않는다.

handoff는 슬롯 identity/내용, 전체 의미·fresh proof·승인 시각·모든 원래 bytes를 다시 확인한다. 수정되거나 만료되면 슬롯을 유지한 채 차단한다. 인스턴스는 성공/실패 후 재사용할 수 없다. 성공은 기존 제한된 Java 결합 검사기에 보낼 review이며 서비스 시작 callback을 제공하지 않는다. 내부 가짜 claim/run/hello의 false/계정16·17은 검증용 입력 그대로 전달한다. 외곽은 synthetic true다.

회귀는 재해시한 의미 오류·첫 거부 순서·누락/null/타입·만료·변조·canary 비노출·파일 쓰기/fsync 실패·빈 소비 슬롯·thread 경쟁·4개 독립 process 경쟁을 포함한다. unit proof mock과 실제 fresh proof 통합 결과를 구분해 새 work의 결과 JSON/최종 검증과 AI_PROGRESS에 기록한다. 새 합성 fixture 청소는 테스트 격리이며 기존 실제 소비 상태에는 접근하지 않는다.

## 남은 단일 단계

다음은 이 의미 검증·단일 소비 경계를 전체 driver 시작/중단 lifecycle와 합성 제품 인수 경로에 연결하는 기본 비활성 통합이다. 실제 실행 승인/준비 봉인·서비스·원문·모델 응답·11턴/저장 성공·cold proof 성능 안정성은 이번 기능의 검증 범위가 아니다. 사용자 비밀·청구 정보·직접 실행은 필요 없다.
