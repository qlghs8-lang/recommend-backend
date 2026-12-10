# V9 SDK → Java 제품 합성 연결

이번 기능은 exact V9 SyntheticSession의 매 SDK fresh gate를 실제 제품 코드의 loopback HTTP·로그인/JWT·소유권·격리 H2 저장 경로에 연결한다. 운영 Grant/Session/승인/실제 실행 기능은 추가하지 않는다. Python/Java 기본 진입점은 V9_PRODUCT_DISABLED다.

## 연결

새 Python broker는 공개 합성 fixture root·준비 SHA·hello·고정 case만 stdio로 받는다. 기존 EvidenceAuthority/FixtureReader/Consumer/Driver의 begin→START→RUN을 실행한 후 exact V9 SyntheticSession과 원래 memory transport/Lease를 만든다. 기존 server는 127.0.0.1 임의 포트만 열고 임시 합성 capability를 소유 Java 프로세스에 파이프로 전달한다. capability는 파일/로그에 저장하지 않는다. broker audit는 외부 socket/DNS·registry·자식 실행을 거부한다.

기존 frozen Java V8ConnectedCheck.run을 항상 OFFLINE/실제 private loader 비호출 경로로 사용한다. 이 helper가 요구하는 /hello의 scope만 V8 테스트 규약으로 투영하고 syntheticOnly=true를 명시한다. 투영 전에 원래 V5 scope/OFFLINE/계정1·2를 정확히 대조한다. Session.mode와 제공자 요청/응답 bytes, frozen 판정은 바꾸지 않는다. /v9-binding은 원래 RUN permit을 별도로 전달하며 Java는 기존 V9Binding verifier와 fixture owner/evidence/preparation 형식을 검사하고 bootstrap과 대조한다. 공개 binding fixture의16·17과 제품 H2의1·2는 서로 다른 합성 계층이다.

모든 /v1/responses는 exact V9 sdk를 호출한다. wire/kind/date→V9 전체 재검증→reserve→dispatch/receive의 기존 순서, 공유20초와 WEB5초 reserve를 유지한다. 매번 새 파일 검증이며 캐시/검증 생략/기한 재배정은 없다. 모델 gpt-6-luna Standard/store=false, 턴800·분류544·분류11+웹5·SDK6/60초·전체900초·재시도0·합성 최대1.37을 유지한다. 기존 합성 helper의 rate clock11초 전진과 제품 테스트용 rate 설정은 그대로 재사용하며 운영 rate/실제 지연을 인증하지 않는다.

## 인수와 종료

- NORMAL: 실제 제품 HTTP/JWT/H2로 방4·메시지22(A10/B8/C2/D2), 이력 재조회/참조·소유권 검사, 타인 GET/POST404 및 무인증401 후 SDK count 불변, V9 gate16·발송16·수신16·완료11, FINISH 재검증 및 COMPLETE_SYNTHETIC.
- INCOMPLETE: 원래 usage 거부, 발송1·수신0·완료0·gate1·메시지0, 원래 진단 순서와 후속 제어 차단, FINISH 및 STOPPED_SYNTHETIC.
- TAMPER_RECEIPT: RUN 후 새 합성 account-report를 변조하여 첫 SDK gate가 거부, 발송/예약/수신/완료/메시지0. frozen 실제/과거 증거는 변조하지 않는다.

새 Java 결과의 고정 schema·정확 타입과 원래 journal/storage/gate 수를 Python이 대조한다. 성공을 확인한 뒤에도 원래 FINISH가 실패하면 완료로 보고하지 않는다. 중단/부분 파일은 보존하고 삭제·재개·재시도하지 않는다. 프로세스 소실/stdio EOF/시간 초과는 결과 불명으로 남길 수 있으며 정상 저장0으로 추정하지 않는다. 원문 요청/응답/예외 메시지를 기록하지 않고 고정 상태/수/제한된 기존 gate 표본/증거 SHA만 남긴다.

새 offline-index는 직전 무결성 index에 이번 소스/helper와 양쪽 새 Java bytecode를 추가한 합성 검사용 후보이며 운영 준비/승인이 아니다. 기존 frozen3940·SDK190·actual186·과거 index/봉인/소비 registry는 변경하지 않는다. 인수는 양쪽 checkout을 순차 실행하며 새 UUID·배타적 결과를 보존한다. 결과는 AI_PROGRESS 및 새 target work의 final-verification에 기록한다.

실제 OpenAI/TMDB/서비스DB/사용자 설정·비밀/계정·청구 조회/claim/예약은0이다. 과거0.95·미정산0.89·청구UNKNOWN·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING을 유지한다. 실제 provider·운영 연결/독립 준비/검토/승인·cold/부하별20초 안정성 및 전체 Maven은 미검증이다.
