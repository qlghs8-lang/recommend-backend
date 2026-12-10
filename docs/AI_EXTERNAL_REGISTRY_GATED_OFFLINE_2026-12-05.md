# 전체 frozen gate·부모186·후보 준비의 오프라인 결합

- 상태: `FULL_GATE_OFFLINE_COMPATIBILITY_VERIFIED`. [이전 연결층](AI_EXTERNAL_REGISTRY_BOUND_DRIVER_2026-12-05.md)의 합성 gate callback을 기존 frozen 검증기와 실제 증거/준비의 읽기 전용 무결성 검사에 연결했다. 새 실제 후계 실행물/승인/준비 봉인은 만들지 않았다.
- 새 Python adapter는 정확한 frozen `Grant` 타입·`synthetic=True`·고정 합성 root만 허용한다. 실제/위조 Grant는 파일 읽기 전에 거부한다. Java는 stdio 영수증만 받고 실제 승인·설정·registry reader를 갖지 않는다. 기본 진입과 운영 mode는 비활성이다.

## 무엇을 연결했는가

`OfflineGate.check()`는 기존 `Grant.validate()`를 그대로 호출한다. 내부의 전체 승인 schema/명시성/기간/예산·readiness/receipt·facts/정책·claim/소유자/driver-start·종료 검사는 frozen 코드가 판정한다. 검사 전후 두 번 호출하며 원래 판정이나 예외 내부의 첫 거부 순서를 수정하지 않는다. 외부에는 APPROVAL/PREPARATION/PARENT/CANDIDATE/PROTOCOL이라는 고정 단계만 반환한다. 실패 후 복구·재진입은 거부한다.

그 사이에 다음을 확인한다.

1. 합성 manifest와 claim이 동일한 부모 증거 및 후보 준비 digest에 결합됐는지 검사한다.
2. 기존 `O8.context()`로 양쪽 봉인 준비 graph3940의 fresh SHA·정확한 집합·경로·검사 결과/준비 결합을 검증한다. 기존6초 checkpoint를 유지한다. `prepare()`/`build_index()`를 호출하거나 소비 V8를 재봉인하지 않는다.
3. 고정 SHA의 부모 map186과 각 실제 파일의 SHA를 검증한다. 기존156의 frozen 부모 검증을 재사용하고, V8 실제30파일·registry-v6 소비/승인 결합·종료3행 체인/소유자·예약0/STOPPED_NO_RESUME을 추가 확인한다.
4. 새 후보 map76파일/4그룹의 코드·helper·양쪽 새/기존 연결층 bytecode를 매번 새로 검증한다. 후보 목록은 합성 승인 manifest에 결합되며 실행 중 변경은 거부한다.

부모186 map SHA는 `46469968aeb8ba97817d7602facb936560881f5412f540723b6139d1d3280398`, 후보 semantic digest는 `961bb0a5a1851f36bc5b5913ae40bbcf20188ea49a2d256eabf0298a02e880cd`다. 두 목록은 경로/해시 metadata이며 실제 증거 내용이나 비밀은 Eclipse에 복사하지 않는다.

Python→Java stdio에는 순서번호·승인 SHA·launchId·소유자·부모/후보 digest만 전달한다. Java가 gate를 요청할 때마다 Python이 위 검증을 새로 실행해야 ALLOW를 보낸다. Java는 ASCII/512자 한도·정확한 필드/hex 형태·순서·응답 불변성을 검사하고 기존 결합 경계와 재조회 검사를 호출한다. DENY/EOF/변경/오류는 후속 시작 전에 고정 코드로 닫힌다. 원문 예외·응답/질문·비밀을 protocol에 넣지 않는다.

## 합성 호환성 검사의 한계

원래 V8 승인 schema와 합성 root의 검증기를 그대로 쓰는 호환성 검사다. 원래 v1~v4/V7 읽기 결합에 더해 외부 부모 proof로 V8 실제30을 검증한다. 새 실제 후계용 scope/registry·독립 승인 schema를 발급한 것은 아니다. 합성 가격/facts와 고정 합성 clock은 실제 최신 요금 확인/사전 읽기가 아니다.

합성 Grant의 `syntheticOnly=true`/`SYNTHETIC_PAID`/합성 계정과 Java 순수 경계의 운영 형태(false/고정 경로/16·17)는 test adapter에서 명시적으로 구분해 투영한다. 실제 원본을 고치거나 실제 승인을 보정하지 않는다. Java의 최외곽 결과는 항상 `syntheticOnly=true`, `operationallyApproved=false`다. stdio ALLOW와 이 투영은 운영 승인이나 durable 실제 claim이 아니다.

과거 파일을 읽은 것은 역사적 부모/준비 무결성 검증이다. 실제 비밀 loader·전용 계정/TMDB/서비스DB/OpenAI 조회, 새 실제 승인 수집/생성·claim/예약·기존 소비 상태 재개는0이다. 기존 두 설정 파일은 기존 proof의 opaque SHA 입력으로만 읽으며 설정 값은 파싱하지 않는다.

## 실행한 검증

작업본/Eclipse 각각 Python17·Java39·전체 stdio 통합6사례 PASS, 실패/오류/skip/abort0이다.

- Python17: frozen 전체 검증을 직접 호출해 승인 바이트/기간/미래 시각·readiness receipt·budget/scope/부모/계정·facts·manifest·owner/launch/종료 변조, proof 단계/첫 실패 전파, sequence/동시 진입/실패 후 재진입, 위조/실제 mode·canary 차단을 검사했다. facts hash를 합성 승인에 다시 맞춰도 frozen facts validator가 만료를 거부함을 확인했다. socket/winreg/process audit와 private loader trap을 사용했다.
- Java39: 기존 순수 경계16+연결층15와 새 stdio protocol8 검사다. DENY/잘못된 sequence/변경/긴 줄/제어문자/EOF 및 시작 실패 소비를 확인했다. 기존 bytecode는 읽기만 하고 새 클래스만 별도 target에 컴파일했다.
- 통합6: 정상·incomplete·2번째 gate의 승인 만료·후보 bytes 불일치·부모 관측 변조·기존 준비 관측 변조다. 마지막 두 변조는 메모리 관측만 바꾸며 실제 증거/코드를 수정하지 않았다. 기대한 고정 단계에서 시작0으로 거부했다.
- 정상은 전체 gate4회를 거친 뒤 봉인된 기존 합성 SDK/HTTP/JWT/H2 test helper를 호출해 발송16/수신16/완료11턴/방4/메시지22를 확인했다. incomplete는 합성 발송1/수신0/완료0/메시지0·진단1이다. 실제 모델/서비스DB 결과가 아니다.

명령은 새 work의 `run_python.py`, `run_java.py`, `run_integration.py`를 각각 `python -B`로 실행한다. 통합 검사는 별도 loopback·임시 H2를 위해 승격 실행했다. 자식 환경은 OS 필수값만 전달한다. 기존 모델/출력/공유20초/900초/재시도 정책을 수정하지 않았다. 이번 검사는 실제 운영 시간 여유를 인증하지 않는다.

초기 NORMAL probe는 준비 단계에서 약6.14초 후 거부됐다. 내부 원인 코드는 이 adapter의 단계 한정 진단에 남지 않아 정확한 최초 내부 조건은 확정하지 않는다. 전체 fresh SHA 사전검사 후 같은 원본 검사를 유지한 정상 경로가 통과했고, 이후 최종6사례 묶음도 통과했다. 해시/판정의 호출 간 캐시나 한도 완화는 없었다. 초기 지연 거부와 환경에 따른 cold 성능 변동은 실운영 준비 시 다시 검증해야 한다.

## 보존·동기화·다음 단일 기능

작업본 `target/external-registry-gated-offline-20261205`의 python/java/integration-result 및 integration-사례별 결과에 gate 단계/시간·합성 제품 결과를 기록한다. `final-verification.json`에서 baseline5715 중 진행2개 외5713, 기존 실제186·봉인 graph3940·새 후보76 입력과 양쪽 검사 결과를 검증한다. 기존 실제 결과/승인/준비/report는 다시 쓰지 않는다.

새 Python2·Java2·결과 문서1·진행 기록1 총6개, 새 target helper6개·해시 metadata2개를 Eclipse에 대상 지침/차이 확인·선택 동기화·SHA 대조하고 같은 검사를 실행했다. 덮어쓴 진행 원본은 실행본 target에 백업한다. 로컬 설정·실제 승인/증거 내용 복사0, backend 재시작0이다. Eclipse F5만 필요하다.

과거 확인$0.95·미정산$0.89·이번 새 실제 예약$0.00·청구UNKNOWN, currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 청구액/확인 시각/추가 사용을 재질문하거나 조회하지 않았다. 전체 Maven과 소비 전 조건을 요구하는 기존 실제 진입 검사는 실행하지 않았다.

다음 단일 기능은 **새 후계의 독립 scope/registry·승인/준비 계약과 reader를 검증된 경계에 연결하는 기본 비활성 운영 준비**다. 이 합성 호환성 승인을 실제 후계에 전용하지 않는다. 실제 읽기/유료 실행은 포함하지 않으며, 실제 모델 응답·전체 대화 저장·원문 지지와 V8 실제 최초 예외는 여전히 미검증/UNKNOWN이다. 사용자 키·계정·청구 정보나 직접 실행 명령은 필요 없다.
