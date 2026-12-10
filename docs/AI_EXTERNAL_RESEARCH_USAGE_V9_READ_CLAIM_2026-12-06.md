# V9 사전 읽기 단일 소비 claim 코드 — 기본 비활성

claim/review는 미래 canonical 운영 코드이며 이번에는 활성 호출하지 않는다. fixture API만
새 marked UUID에서 실행한다. CLI는 인자와 무관하게 비활성이다. collector/비밀 loader/
네트워크/paid claim/예약/launch 기능은 추가하지 않는다.

독립 준비/사전 읽기 승인 Handoff 두 개와 새 코드 양쪽 coverage를 요구한다. 고정 새 sidecar
directory를 atomic mkdir로 먼저 소비하고 attempt에 준비·준비receipt·승인·승인receipt SHA와
owner/mode를 묶는다. 원래 승인 review의 full-fresh 준비/실제186 부모/index·유효기간 검증을
그대로 호출한다. proof 후 입력/만료를 재확인한 다음 고정 C.FRESH를 배타 생성한다.

run.lock은 기존 정확한 scope/owner/syntheticOnly/approvalSha256/startedAt만 가진다. 기존
semantic readiness가 false를 요구하므로 가짜 run.lock도 처음부터 실제 형식의 false로 만든다.
fixture 여부는 경로·marker·새 audit/Handoff의 syntheticOnly=true로 구분한다. 기존 기록을
변환/보정하지 않는다. read-only-authorization.json은 승인 원본 bytes를 그대로 복사한다.
sidecar receipt는 두 상위 Handoff·claim/copy hash·owner/mode/index/attempt hash를 결합한다.

xb/flush/fsync·file identity·내용 재읽기, proof 전후 및 최종 재읽기 후 만료 검사를 적용한다.
동시 발급은 하나만 성공한다. 기존/부분/실패 시도는 삭제·덮어쓰기·복구·재개하지 않는다.
review는 읽기 전용이며 반복할 수 있지만 실행권한을 주지 않는다. stopped.json이 있으면
거부한다. claim의 고정 두 파일만 검증하며 collector의 다른 증거/최종 readiness inventory는
별도 권위의 책임이다. sidecar에는 정확한 두 파일만 허용한다. 이번 성공은 readiness가 아니다.

정상 결과 READ_CLAIM_REVIEW_ONLY/liveReady=false/operationallyApproved=false다. 임의 예외
메시지/키·값/원문은 기록하지 않고 고정 단계 코드만 노출한다. 운영 root/cwd는 기존 issuer의
canonical 정책을 상속하고 Eclipse 운영 발급/실제 시계 override를 거부한다.

단위 authority mock과 최소 OS 환경 child의 원래 full-fresh 검사를 구분한다. frozen/제품/
모델/출력/6초 proof·공유시간·예산/재시도 변경0. 실제 준비/승인/claim 발급·사전 읽기·외부
연결/유료 실행 및 API/TMDB/원문/서비스DB/계정/비밀/청구 조회0. 과거0.95/미정산0.89/
청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
운영 파일시스템·directory fsync/전원 장애/적대적 namespace·cold/부하와 전체 Maven/이번 Java는
미검증이다. 실행 명령·결과·미검증 사항은 최신 AI_PROGRESS와 별도 target metadata에 기록한다.
