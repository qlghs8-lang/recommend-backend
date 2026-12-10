# V8 실제 사전 읽기 통과 / 유료 발송 전 중단

- **결과:** `READ_ONLY_READY_PAID_APPROVAL_REQUIRED` 뒤 새 registry-v6를 한 번 소비했으나 Java 유료 활성화 중 `STOPPED_NO_RESUME`. OpenAI 발송0·수신0·완료 턴0·후속 발송0·새 예약$0.00이다. 전체11턴·실제 응답·사용량 계약·원문 지지·대화 저장 성공은 검증하지 못했다.
- **범위:** 사용자의 “새 V8 범위의 사전 읽기와 조건부 유료 1회 승인”에 따라 고정 준비/부모/정책을 대조하고 사전 읽기1회 및 조건 충족 후 유료 진입1회만 수행했다. 실패한 V8를 재실행·삭제·재개하지 않았다. 다른 후계 실행도 만들지 않았다.
- **수정:** 새 결과 문서와 `AI_PROGRESS.md`만 저장소 문서를 변경한다. 봉인 소스·검사·Java bytecode·준비/index·계약·정책은 변경하지 않았다. 새 actual 승인/증거는 작업 checkout의 target에만 둔다.

## 실제 확인한 결과

사전 읽기는 TMDB GET4·공개 작품/매핑/스키마 SQL READ ONLY2배치를 완료했다. 전후 공개 사실이 동일했고 서비스 DB 쓰기0이다. 전용 계정16/17의 HTTP5회에서 로그인200/200, 인증된 없는 방404/404, 미인증401 및 JWT 서명 검증이 통과했다. 이메일·비밀번호·JWT·설정 값은 출력하거나 결과 문서에 저장하지 않았다.

읽기 증거 및 receipt SHA를 검증한 후 현재 [공식 요금](https://developers.openai.com/api/docs/pricing)과 [gpt-6-luna 모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna)를 열어 계약의 Standard 단가·웹 검색 비용·컨텍스트/Responses 웹 검색 지원과 대조했다. 계정의 모델 접근 가능성이나 청구 내역을 조회한 것은 아니다. `sourceReview.reviewReady=true`는 검토 절차 준비만 뜻하며 원문 주장을 이미 검증했다는 뜻이 아니다.

새 registry-v6의 승인 SHA·launchId·소유자·readiness/facts·양쪽 준비 결합을 확인했다. Java는 실제 `APPROVED_V1` ACK와 `driver-start.lock`을 남겼으나 고정 오류 `V8_ACTIVATION_STOPPED_DETAILS_WITHHELD`로 종료했다. 실제 journal3행은 `CLAIMED → BOUND_V8_PROTOCOL → DRIVER_STOPPED_REVIEW_REQUIRED`이며 체인이 유효하다. `PERMITTED`/`DISPATCHED`/`RECEIVED`/턴 시작·완료 이벤트는 없고 전 행 예약은0이다.

## 확인된 연결 결함과 관측 한계

`ExternalResearchUsageV8ConnectedCheck.Bridge`의 운영 분기가 `target/external-integration-paid-registry-v5/successor.lock`을 읽도록 남아 있다. V8 승인/실행기는 registry-v6를 사용하고 v5는 생성하지 않는 계약이다. 실제 v5 부재·v6 존재와 양쪽 봉인 Bridge bytecode의 같은 v5 경로를 확인했다. 이 분기는 `run()`/검사 앱 시작/방 생성보다 앞서 실행되므로 현재 입력에서는 검사 앱과 방·메시지 생성에 도달할 수 없다. 새 방/저장/완료 artifact도 없다. 추가 DB 조회로 재확인하지 않았다.

이는 확정된 구현 결함이다. 다만 Java가 내부 원인을 숨겨 **이번 실제 최초 예외가 이 파일 읽기였는지는 관측 불가**다. 그 앞의 gate/환경 단계가 먼저 실패했을 가능성까지 제거한 것은 아니다. 로그3행에는 모드 ACK·고정 활성화 실패 코드·main 프레임만 남았다. 원문 예외 메시지나 비밀을 수집하려고 다시 실행하지 않았다.

기존 Java 합성 검사는 기본 `offline=true` Bridge를 사용해 이 운영 binding 분기를 건너뛴다. 이전 Python185/Java14/명령4/변조25 PASS는 보존하지만 해당 분기를 검증하지 못한 점을 인정한다. 준비·합성 통과는 실제 전체 동작 성공 인증이 아니다. 이번 오프라인 감사는 결함을 확인한 것이며 수정 완료 검사가 아니다.

## 검증·증거·동기화

작업본 `target/external-research-usage-v8-live-review-20261205`의 `verify_terminal.py`를 `python -B`로 실행해 독립 오프라인26항목 PASS를 확인했다. socket/winreg/process audit 차단 상태에서 승인·receipt·readiness/facts·journal 체인·소유자·종료·실제0발송/예약·소스/bytecode의 registry 불일치를 검증했다. 추가 운영 진입/비밀 조회/서비스 호출0이다.

- `post-run-verification.json`: 이전 실제156파일 SHA 보존, 준비 graph3940파일 SHA 보존, baseline5347 중 진행 기록2개 외5345파일 보존.
- `actual-v8-files.json`: 새 실제30파일 SHA. 읽기22(읽기 폴더21+승인1), 유료8(실행 폴더6+registry lock1+승인1). 이전 실제와 합쳐186파일이다. operator의 사용자 승인/검토/결과 metadata는 이30개와 별도다.
- 양쪽 준비 SHA는 작업본 `c005b8b8b1ed359a4503487d9f6e28e0d7d44bc7f932ef7df1daaaa4f78b13d1`, Eclipse `062570bc77e4391c810c0c06ad6e77ce1936f24d5d489b8b7fb9960c43a6478b`로 유지된다.
- 새 결과 문서와 진행 기록만 Eclipse에 대상 지침/차이 확인·진행 원본 백업·선택 복사·SHA/문서 링크 검증한다. 상세 결과는 같은 live-review의 `post-run-sync-inspection.json`, `post-run-sync-receipt.json`, `post-run-final-verification.json`에 기록한다. 설정·실제 승인/증거는 복사하지 않는다.

소비된 경로 부재를 전제로 하는 봉인 회귀·전체 Maven·실제 계정/API를 다시 실행하지 않았다. 제품 코드/앱 변경이 없어 backend를 재시작하지 않았으며 Eclipse F5만 필요하다.

## 비용과 다음 단일 기능

과거 확인$0.95·미정산 예약$0.89·이번 새 예약$0.00·실제 청구`UNKNOWN`을 유지한다. `currentSpendVerified=false`, 추가 사용/전체 미정산 반영`UNVERIFIED`, `humanReview=PENDING`이다. 청구액/확인 시각/추가 사용을 재질문하거나 조회하지 않았다. 기존 V5 첫 거부/status 및 V6 원격 결과UNKNOWN도 해소되지 않았다.

다음 단일 기능은 **운영 registry 결합을 실제 서비스 없이 검사할 수 있는 별도 오프라인 경계와 회귀 검사**다. 소스와 준비 메타데이터의 registry 경로 일치, 정상/이전 registry·누락·binding 변조, Java 운영 분기의 claim/hello/소유자 검증을 합성 입력으로 검증해야 한다. 이번 소비 V8를 수정·재봉인·재개하거나 자동으로 새 유료 후계를 만들지 않는다. 현재 사용자가 제공할 키·계정·청구 정보나 실행 명령은 없다.
