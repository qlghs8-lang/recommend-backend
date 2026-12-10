# V9 읽기 전용 시간 진단 검증·병목 요약

기본 CLI/--live는 V9_TIMING_ANALYSIS_DISABLED이며 IO/실행 승인을 하지 않는다. 별도 순수 analyze(bytes)/compare(list[bytes])와 명시적 collect(고정 checkout)만 제공한다. 기존 SDK/timing/authority/frozen·준비/승인/실제 증거·한도/모델/재시도는 수정하지 않는다. 이 기능은 저장된 진단의 형식·무결성·관측 값을 해석하며 기존 수용/거부 판정을 대신하지 않는다.

진단은 UTF-8 JSON 최대8192바이트·깊이16·정확한 키 집합·schema/scope/false 권한·합성 플래그를 검사한다. 중복키/NaN/Infinity·잘린 JSON·누락/null/falsy/truthy 타입 오류를 거부한다. ordinal1~16, RETURNED/RAISED, 고정 관측 상태와 11개 단계의 정확한 순서/유일성을 확인한다. OBSERVED는 정수0~900000ms·self≤inclusive≤total·퇴장 수/관측 이벤트 상한·고정 중첩 관계를 검사한다. 관측 불가는 모든 숫자가 null이어야 하며 정상/0ms 관측과 구분한다. 퇴장 수는 예외 unwind를 포함하므로 성공 검사 수가 아니다.

병목 순위는 selfMs만 사용한다. 같은 값은 고정 단계 순서로 정렬하고 공동 최대를 모두 표시한다. self는 선택된 자식 단계만 제외한 벽시계이며 CPU 시간이 아니다. inclusive는 겹치므로 더하지 않는다. 각 값의 밀리초 올림 오차를 고려해 self 합계는 total보다 최대10ms 큰 경우를 허용한다. 선택되지 않은 영역은 범위로만 제시하며 비율/정확한 잔여/20초 여유는 계산하지 않는다. 호출 시작 전의 턴 시간과 답변 reserve·실제 provider latency를 이 자료만으로 알 수 없기 때문이다.

비교는 최대16개 기록을 전부 검증한 뒤 관측 가능한 RETURNED/RAISED 그룹별 total 범위와 단계 self 최소/최대를 보여준다. 서로 다른 예외 원인·합성 시계 여부·독립 표본·cold 안정성·성능 개선을 인증하지 않는다. 관측 불가 기록은 숫자 비교에서 제외하고 개수를 표시한다. 잘못된 기록이 하나라도 있으면 부분 비교를 정상 결과로 내보내지 않는다.

collector는 working/Eclipse 두 checkout과 **기존 6개 UUID/01.json**에만 접근한다. 이전 synthetic-evidence-hashes.json(192파일)의 bytes SHA22546aa088adf093b9c24e0a18d1f9660b206584fa0e85c45573cb87c33105fd와 별도 고정 6개 경로/SHA를 모두 대조한다. checkout당3개만 읽고 UUID 폴더의 정확한 파일 집합도 확인한다. 새 SDK 실행/새 진단 수집은 없다. 경로/canonical 구성요소·symlink/junction/reparse·regular file/크기·open handle ID/mode/size/mtime·읽기 전후 상태와 SHA를 대조하고 manifest를 다시 읽는다. helper에도 무조건적인 공개 경로 allowlist/상한이 있어 caller가 설정 경로를 allowed 인수에 넣어도 열 수 없다. 설정·승인·registry·Session journal·키/계정/DB/네트워크는 읽지 않는다. 전체 저장소나 모든 과거 증거에 대한 원자적 snapshot 인증도 아니다.

출력은 고정 상태/거부 코드·단계명·제한된 숫자뿐이다. 입력 키·값/경로/질문/URL/원문/예외 메시지/비밀을 반사하지 않으며 예기치 않은 예외도 고정 코드로 처리한다. 파일 부재/읽기 불가/변조/관측 불가를 구분한다. module은 파일을 쓰지 않고 호출자가 반환된 보고서를 별도 새 work에 저장한다. VALID_OBSERVED/READ_ONLY_SHA_VERIFIED는 운영 승인·기존 실패 원인 확정·실제 응답 품질/20초 성능 보장이 아니다.

검사는 schema/타입/상한/순서·중첩/반올림/공동 최대·관측 불가·비교 그룹·변조/파일 ID/순회 한도·canary 비노출·설정 읽기 차단·기본 비활성을 포함한다. 실제 과거 6개 기록을 양쪽에서 읽어 동일한 요약을 얻는지 확인하며 SDK/실제 서비스/Java 제품은 실행하지 않는다. 결과·선택 동기화·백업·보존 검증과 다음 단일 기능은 AI_PROGRESS 및 새 target work에 기록한다. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING은 유지한다.
