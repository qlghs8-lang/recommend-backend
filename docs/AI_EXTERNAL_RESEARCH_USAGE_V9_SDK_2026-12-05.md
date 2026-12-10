# V9 SDK별 합성 권한 검증과 공유 20초 경계

기본 CLI는 V9_SDK_DISABLED다. 명시적으로 생성한 exact V9 fixture Driver의 RUN_PERMITTED 상태에만 별도 SyntheticSession을 연결한다. 운영 Grant/Session/모드/새 실제 승인·준비 봉인·claim·예약·외부 호출은 없다. 모델·출력·예산·재시도·frozen 파일은 바꾸지 않는다.

기존 memory-only external_usage_offline_session.Session을 상속하고 exact frozen Lease/SyntheticTransport만 직접 생성한다. 기존 sdk의 dispatch_hook에서 V9 원래 의미·승인·facts·전체 fresh artifact proof와 원본 bytes, lifecycle 시작/소비·terminal 부재, 새 합성 owner binding을 다시 확인한다. 매 호출의 기존 wire/kind/date 검증 뒤·reserve 앞에 배치한다. frozen SDK/Lease/receive/usage 본문은 복제하거나 보정하지 않는다. 따라서 malformed wire는 원래 검사에서 먼저 거부되며, V9 gate가 이를 수용시키는 경로는 없다.

새 binding은 V9 UUID fixture 아래 synthetic-v9-sdk/binding.json, 새 frozen memory journal은 기존 offline 전용 UUID 아래에만 생성한다. mkdir/xb/fsync를 사용하고 부분 생성/실패/중복은 소비 상태로 보존한다. 생성 이후 증거·binding·owner 변경이나 만료는 발송 전에 차단한다. Python private 속성은 hostile interpreter에 대한 보안 격리가 아니며 외부 입력으로 callback/transport를 선택하는 운영 진입점은 없다.

gate는 턴 시작 뒤 실행되므로 proof·디스크 시간이 공유 20초에 포함된다. 검증 후 allowance를 다시 확인하고, inherited sdk는 reserve와 DISPATCHED fsync 뒤에도 같은 turn_started 기준 남은 시간을 계산한다. WEB의 기존 5초 답변 여유, 전체 900초·SDK6회/60초·출력800/분류544·재시도0·내부 합성 예약 상한1.37은 그대로다. 시작/종료 proof는 턴 시간과 별개이며, 체크 직후 외부 파일 변경 가능성이나 실제 네트워크 응답 시간을 보장하지 않는다.

관측은 gateMs/remainingMs의 제한 숫자만 메모리에서 투영한다. 질문·응답·URL·임의 키/값·원시 예외·비밀은 진단에 기록하지 않는다. 합성 journal은 frozen의 기존 공개 fixture 증거이며 실제 대화가 아니다. gate 실패는 고정 V9_SDK_AUTHORIZATION_REJECTED_NO_RESUME, frozen 이후 실패는 원래 예외·사용량 첫 거부 순서를 유지한다. 실패 후 재개/응답 보정은 없다.

회귀는 매 SDK fresh 검증/순서·누락/null/falsy/truthy·canary 비노출·증거/owner/binding/시각 변조·중복·병렬/재진입·한도/usage와 gate 및 fsync의 공유 기한 소진을 확인한다. 별도 integration은 mock 없는 fresh proof와 같은 frozen SDK/receive를 통해 공개 합성 11턴/16 SDK를 실행해 시간을 측정한다. Java 제품 HTTP/JWT/H2 broker에 V9 SDK gate를 연결한 검사는 아니며 실제 공급자/서비스DB·cold 성능은 미검증이다. 이전 preflight는 고정 namespace pin 계약이라 새 SDK 소스를 미검토로 차단하며 이번에 재봉인/수정하지 않는다.

과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING은 유지한다. 실제 검증 결과·선택 동기화·다음 단일 기능은 AI_PROGRESS와 새 target work의 final-verification에 기록한다.
