# V9 합성 SDK 고정 단계 시간 진단

기본 CLI/--live는 V9_TIMING_DISABLED다. 정확한 기존 SyntheticSession에 명시적으로 enabled=True인 Observer를 붙여야 관측한다. 운영 승인·연결·claim·유료 예약/실행은 없다. 기존 SDK·semantic·authority·frozen 파일과 모든 판정/모델/한도/재시도는 수정하지 않는다.

이 환경의 Python3.14 sys.monitoring으로 고정 code object identity만 관측한다. GATE/BINDING/LIFECYCLE/SEMANTIC/AUTHORITY/PREPARATION/PARENT/ARTIFACT_PROOF/ALLOWANCE/RESERVE/DISPATCH 11종류의 진입/퇴장 숫자와 monotonic nanoseconds 차이만 수집한다. PY_START/PY_RETURN은 해당 함수에만 local event를 건다. PY_UNWIND는 Python이 local event를 허용하지 않아 global event를 쓰되 code identity/호출 스레드를 즉시 대조해 나머지는 무시한다. callback 인수로 전달되는 반환값/예외는 읽지 않으며 frame 자체를 수집하지 않는다. 경로/함수명 문자열·원문/locals/globals도 읽지 않는다. sys.setprofile/settrace나 권위 함수 monkeypatch는 쓰지 않는다. 기존 profiler/tracer/monitoring tool이 있거나 sys.monitoring이 없으면 건드리지 않고 PROFILE_UNAVAILABLE로 투영한다. 종료 시 관측을 먼저 비활성화하고 local/global event와 등록을 해제한다. clear_tool_id만으로 local event가 지워지지 않는 점을 회귀로 확인하고 명시적 해제를 넣었다.

inclusiveMs는 선택 단계의 누적 포함 시간이며 서로 겹친다. selfMs는 **선택된 자식 단계만 뺀** 누적 시간이다. 함수의 모든 하위 작업을 제외한 CPU 시간이나 각 해시/파일/요청의 지연이 아니다. exits는 예외 unwind를 포함한 관측 퇴장 수이며 검사 성공 수가 아니다. totalMs는 Observer가 감싼 SDK의 전체 벽시계 시간이다. 턴 시작·이전 SDK/답변 여유를 포함하지 않으므로 20초에서 totalMs를 빼 남은 시간을 인증하지 않는다. 계측 overhead도 시간에 포함되고 실제 deadline/승인을 연장하지 않는다. 원래 예외는 같은 객체로 다시 전파하며 예외 원인 코드는 추측하지 않는다(exceptionOrigin=UNOBSERVED). 병렬/재진입으로 Observer가 사용 중이거나 기록16개를 채우면 추가 관측 없이 원래 SDK로 위임한다. coverage=OBSERVED_CALLS_ONLY이며 기록 수를 전체 발송 수로 해석하지 않는다.

최대16 SDK 기록·128 matched events/16단계 깊이/900초 관측 한도다. 시계 bool/null/비정수·음수/역행/초과·스택/프로파일 관측 불가·한도 초과는 고정 코드와 null 숫자로 구분한다. 부분 숫자를 정상 자료로 내보내지 않는다. 원문/질문/URL/임의 키·값/사용자 비밀·예외 메시지는 기록하지 않는다.

새 target/external-research-usage-v9-timing-offline/UUID에만 01~16.json을 xb/flush/fsync로 쓴다. canonical 구성요소와 symlink/junction/reparse·크기를 제한한다. SDK가 예외로 종료되어도 finally에서 별도 진단을 저장하고 원래 예외를 유지한다. 진단 생성/저장 실패는 반환값/예외를 바꾸지 않으며 FAILED로 관측하고 부분 파일을 남긴 뒤 저장을 재시도하지 않는다. 기존 Session journal/소비 상태/실제 증거에는 기록하지 않는다. 기록은 SDK 뒤에 발생하며 다음 같은 턴의 시간에는 이 IO 비용도 포함된다. 프로세스 강제 종료/전원 손실/OS 거부 상황의 마지막 기록 영속성은 보장하지 않는다. 이전 실패 실행의 잃어버린 시간을 복구하는 기능도 아니다.

검사는 기존 결과/예외 identity·usage 첫 거부 순서·기한 소진 전송 차단, 시계/범위/중첩/순회 한도, profiler/tool 충돌과 local event 해제, 저장 실패·부분 파일 보존·재시도 없음, 기본 비활성과 canary 비노출을 확인한다. 최초 전체 함수 profiler 시도는 준비 검증 도중 RAISED로 끝났으나 시간 진단 자체는 남겼다. ARTIFACT_PROOF 약7846ms를 비롯한 원본 코드/로그/기록은 attempt-profiler와 원래 새 합성 폴더에 보존한다. 이는 과거 작업본 실패 시간을 복구한 증거가 아니며 이 시도는 정상 SDK 성공도 아니다. 수정 후 별도 새 합성 fresh proof 실행에서 제한된 호출의 단계별 시간을 측정한다. 기존 SDK index190을 읽기 전용으로 재사용하며 오래된 실제 승인/준비/registry를 재개하거나 재봉인하지 않는다. 합성 기록과 무결성 증거는 운영 권한이 아니다.

과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 실제 Java 제품/모델/TMDB/서비스DB/비밀/청구 조회는 하지 않는다. 양쪽 결과·동기화·다음 단일 기능은 AI_PROGRESS와 이번 target work에 기록한다.
