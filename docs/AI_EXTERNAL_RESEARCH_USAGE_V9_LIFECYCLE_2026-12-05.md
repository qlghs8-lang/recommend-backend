# V9 합성 driver lifecycle·제품 인수 연결

기존 V9 계약/reader/의미 검증·단일 소비 파일을 보존한 별도 연결층이다. Python과 Java 기본 CLI는 `V9_LIFECYCLE_DISABLED`다. 실제 API/DB/계정/원문/비밀/claim/예약/유료 실행 기능을 제공하지 않는다. 원래 실제 registry v1~v4/v6·v5 부재·부모186·frozen 준비3940 및 이전 index110/132를 변경하거나 재봉인하지 않는다.

## 시작·재검증·종료

Python Driver는 정확한 합성 Consumer/fixture root와 새 소스·Java bytecode 그룹 coverage만 허용한다. consume/handoff의 원래 전체 검증을 실행한 뒤 fixture 안 `synthetic-driver-lifecycle`을 exclusive mkdir하고 `start.json`을 exclusive write/flush/fsync한다. 기록은 synthetic=true, V9 scope, 고정 상태와 owner/bindingOwner/launch/승인SHA/evidence digest/preparation digest뿐이다. 원문·임의 키/값·예외 메시지·비밀은 기록하지 않는다.

Java는 START/RUN/FINISH 순서의 고정 stdio gate를 요청한다. Python은 각 단계에서 원래 의미/준비/부모/후보 fresh proof와 모든 원래 bytes, 승인 시각, 소비/시작 identity를 재검사한다. 호출 간 해시 캐시·검사 생략·한도 변경은 없다. Python은 원래 V9 공개 binding 필드와 합성 lifecycle identity만 전송하고 Java는 기존 V9 verifier로 대조한다. 세 단계의 결합 정보가 모두 같아야 한다. 줄3072/ASCII/정확한 schema·순서를 제한한다.

RUN permit을 대조한 뒤에만 합성 제품 callback을 한 번 시작한다. FINISH gate 뒤 고정 Java outcome/exit0와 최종 bytes/시각을 확인하고 `terminal.json`을 exclusive write/flush/fsync한다. 정상은 COMPLETE_SYNTHETIC/NORMAL, incomplete는 STOPPED_SYNTHETIC/INCOMPLETE다. gate 오류/관측 불가·프로토콜 오류는 고정 STOPPED_SYNTHETIC 이유만 남긴다. 제품이 시작됐을 가능성이 있는 프로세스 손실은 PROCESS_LOST이며 결과 불명으로 취급한다. 정상 완료나 저장0을 추정하지 않는다.

소비·시작·종료의 빈/부분 파일과 실패를 복구·삭제·재개하지 않는다. 인스턴스/다른 인스턴스의 중복 시작을 거부한다. 종료 기록 쓰기가 실패해도 소비/시작 슬롯을 남기고 재진입을 막는다. terminal은 이미 끝난 실행을 다시 시작할 권한이 아니다. 파일 fsync 외 Windows 전원 손실 시 directory 영속성은 미인증이다.

## 합성 제품과 범위

새 Java main의 유일한 활성 모드는 `external.usage.v9.lifecycle=SYNTHETIC_LIFECYCLE_V1`, 허용된 NORMAL/INCOMPLETE 두 인수뿐이다. Python command 함수는 고정 property/class/mode tuple만 만들며 프로세스를 시작하지 않는다. 실제 유료 모드는 없다.

제품 callback은 변경하지 않은 frozen `ExternalResearchUsageV8ConnectedTest.run("APPROVED", fault, "A1")` private acceptance helper를 reflection으로 재사용한다. V9 운영 main이나 소비 V8 실제 승인/registry를 호출하지 않는다. 해당 helper는 fake SDK/broker + 실제 제품 코드/loopback HTTP/JWT + 격리 H2만 사용한다. classpath는 기존 isolated-app/isolated-tests 및 pinned jar를 사용하고 application.properties/사용자 환경·비밀을 주입하지 않는다.

정상 기대값은 fake SDK 발송/수신16·완료11턴·방4/메시지22(A10/B8/C2/D2)다. A1 incomplete는 발송1·수신0·완료0·저장0·usage 진단1 및 후속 발송 차단이다. 이 기대값은 합성 인수이며 실제 모델/원문/서비스DB 성공 증거가 아니다. 메모리 binding의16/17과 frozen 제품 H2의1/2는 각각 별도 계층의 합성 계정이며 변환된 실제 계정이 아니다.

종료 gate가 제품 검사 후 거부되면 이미 생성된 합성 저장/증거가 있을 수 있다. 이를 되돌리거나 저장0으로 보고하지 않는다. 프로세스 손실 회귀는 Java가 RUN gate에서 입력을 기다리는 동안 강제 종료해 broker 고아 프로세스 없이 no-resume 상태를 검사한다. JVM/OS 임의 지점 중단과 in-flight 원격 결과는 미검증이다.

## 검사와 보존

회귀는 새 Python lifecycle·기존 V9 검증, Java 순서/동일성/한도/동시 진입/첫 실패/실패 후 재진입·canary 비노출, 전체 fresh proof→합성 제품의 정상/incomplete·RUN 만료·시작 전 증거 변조·프로세스 손실·제품 후 FINISH 만료를 포함한다. helper는 최소 OS 환경, 고정 명령/모드, 제한된 출력과 timeout을 사용한다. loopback/H2 제품 인수는 sandbox 승격으로 실행하되 실제 외부 서비스나 설정은 사용하지 않는다.

unit proof mock과 실제 fresh proof 통합을 구분하고 새 work의 `*-result.json`, product 증거 SHA, final-verification 및 AI_PROGRESS에 결과를 기록한다. 기존 실제186/frozen3940/이전 후보76·110·132/이전 합성 제품·race 증거 SHA를 보존하며 Eclipse에는 새 코드·검사·문서/helpers·공개 SHA metadata만 선택 동기화한다. 설정·실제 승인·증거 내용은 복사하지 않는다.

과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 모델/가격 계약·출력800/분류544·공유20초/전체900초·SDK6/60초·재시도0·예산은 변경하지 않는다. 실제 호출/claim/새 예약0이며 기존 승인 전용0이다. 전체 합성 검사 시간은 실제20초 내 응답 여유나 cold proof 안정성 인증이 아니다.

다음 단일 기능은 별도 후계 운영 연결의 준비 누락/경로·모드·검사 순서와 시간 비용을 검사하는 기본 비활성 운영 사전점검이다. 이번에는 실제 승인/준비 봉인·사전 읽기·유료 실행을 시작하지 않는다. 직접 제공할 키/계정/청구 정보는 없다.
