# 응답 증거·판정 입력 계약 — 2026-12-11

기존 [준비 패킷](AI_CHAT_QUALITY_REVIEW_2026-12-11.md)을 수정하지 않고, 공개 합성 16사례/21턴의 **모의 응답과 검토 입력을 연결하는 오프라인 검증기**를 추가했다. INPUT_CONTRACT_VALID_ONLY는 형식/연결 검증 결과다. 실제 모델 평가 NOT_RUN·의미 품질 UNJUDGED·사람 검토 PENDING을 유지한다.

## 검증하는 연결

| 대상 | 요구하는 계약 |
|---|---|
| 준비 패킷 | 외부에서 전달한 manifest SHA와 기존 prepare 도구의 현재 소스/빈 양식 검증을 모두 통과 |
| 응답 묶음 | 준비 manifest/fixture/입력 소스 핀의 SHA 연결, origin=MOCK·실제 호출0·DB 접근false |
| 모든 턴 | fixture의 사례/턴/순서를 정확히 포함. 질문·문맥·가시 catalog/합성 연구 자료와 입력 SHA 일치 |
| 여러 턴 | 같은 사례의 이전 턴 전체 레코드 SHA를 연결. 첫 턴만 null |
| 정상 기록 | 응답 텍스트/선정 ID/응답 SHA, ID는 해당 가시 catalog에만 존재하고 중복 없음 |
| 오류/미실행 | FAILED/NOT_RUN을 명시하고 응답/응답 SHA는 null. 실패는 고정 SIMULATED_FAILURE 코드만 사용 |
| 검토 입력 | A/B 각각16사례 전체·슬롯/가명·역할 선언, 전체 응답 묶음과 사례의 모든 턴 해시 연결 |
| 예정 검사 | 해당 사례의 기준만 정확히 포함. PASS/FAIL/UNKNOWN/NOT_RUN과 설명을 기록 |
| 인용 | RECORDED 턴의 가시 title/overview 또는 SYNTHETIC_RESEARCH에 있는 정확한 부분 문자열·연결 설명 |
| 의미 판정 | SUPPORTED는 catalog 인용과 모든 선정 ID의 인용이 필요. CONTRADICTED도 근거 필요. 미실행 턴이 있으면 확정 의미 합격/전체 PASS/범위 보존true를 허용하지 않음 |

검토 행은 requestedScopePreserved/spoilerConcern에 bool 또는 null을 사용한다. 모르는 값은 null로 보존한다. 인용의 위치/존재 검증이 의미적 함의의 검증은 아니다. 거짓이거나 관련 없는 인용을 정확히 복사해도 의미 판정은 틀릴 수 있으므로 별도의 검토가 필요하다. 판정 입력의 PASS 역시 검증기가 실행한 제품 사실 검사가 아니라 입력자가 보고한 값이다.

실패/미실행/UNKNOWN/근거 부족을 분모에서 빼지 않는다. valid한 부정 판정도 계약상 정상 입력으로 보존한다. A/B의 의미/검사 상태/범위/스포일러 판정이 다르면 사례를 이견 목록에 유지하고 자동 다수결이나 정답 선택을 하지 않는다. 설명 문구가 다르다는 이유만으로 판정 이견으로 세지 않는다. 이견·미실행·미확인 항목은 미해결 목록에 남긴다.

reviewerKind=HUMAN과 독립성/노출 선언의 형식도 받을 수 있으나, 이는 자기 선언일 뿐이다. 결과는 항상 independentHumansVerified=false·humanReview=PENDING이다. 가명 두 개가 실제 서로 다른 사람이라는 사실이나 독립성을 이 도구로 인증할 수 없다. Codex가 생성하는 시연은 두 입력 모두 reviewerKind=MOCK이며 실제 사람 양식을 대신 작성하지 않는다.

## 실행과 재검토

기본은 비활성이며 Python 표준 라이브러리만 사용한다.

```powershell
python -B scripts/chat_quality_evidence_contract.py
python -B -m unittest discover -s scripts -p test_chat_quality_evidence_contract.py
python -B scripts/chat_quality_evidence_contract.py --mock-demo <기존-packet-상대경로> <고정-manifest-SHA256>
```

패킷 경로/핀은 이전 `target/chat-quality-review-20261211/final-verification.json`의 해당 복사본 packets 항목에서 가져온다. 새 `target/chat-quality-contract-20261211/preparation-pins.json`도 그 값을 그대로 보관한다. 임의로 새 해시로 바꿔 기존 결과를 통과시키지 않는다. 현재 입력이 달라졌다면 기존 패킷을 보존하고 새 버전/범위를 검토한다.

시연은 새로운 `target/chat-quality-contract-20261211/run-<UUID>`에 mock-evidence.json, mock-review-A.json, mock-review-B.json, result.json을 배타 생성한다. 같은 입력에서 내용은 결정적이며 디렉터리만 달라진다. 기존 준비 패킷/사람 양식·과거 결과를 덮어쓰지 않는다.

명시적 API `check_files(root, packet, manifest_sha256, output)`로 고정 세 입력을 다시 검토할 수 있다. root는 해당 프로젝트 절대 경로, output은 위 run 상대 경로다. 현재 준비 패킷을 검증하고 입력 파일 전후 해시가 같은지 확인한다. 파일 내용은 검사 전에 고정하며 result의 inputArtifactSha256과 receipt의 inputSha256으로 연결한다. 결과 파일 자체의 존재를 신뢰하지 말고 입력을 다시 검증한다. 정해진 세 파일 외의 파일은 입력으로 읽지 않는다.

파일당2MiB, 응답4000자, 선정 최대5개, 인용 최대12개 및 인용/설명 길이를 제한한다. 경로 탈출·심볼릭 링크/정션·중복 JSON 키·비유한 수·알 수 없는 필드·숫자 대신 bool·누락/중복/순서 변경·잘못된 ID/인용/응답 해시/준비 핀을 거부한다. CLI 실패는 고정 코드만 출력하며 입력 원문/자격 증명/예외 메시지를 출력하지 않는다. 키/환경 설정·서비스 DB·네트워크·서브프로세스·유료 실행기를 사용하지 않는다. OS/호스트 무결성이나 적대적 ABA까지 보장하는 attestation은 아니다.

## 시연의 기대 관측과 검증 한계

공개 모의 응답은 `공개 모의 계약 응답 Qxx/턴`이라는 표식이다. 추천 품질을 재현한 답변이 아니다. Q01은 ID/인용 형식의 양성 대조, Q12는 FAILED, Q16은 NOT_RUN, Q15는 두 MOCK 입력의 UNKNOWN/INSUFFICIENT_EVIDENCE 이견 대조다. 따라서 정상 계약 결과는 16사례/21턴 중 RECORDED19·FAILED1·NOT_RUN1과 Q15 이견이다. 이 숫자는 실제 모델 요청/실패율/정확도나 사람 간 일치율이 아니다.

신규 검사22개는 모의 연결 성공뿐 아니라 준비/소스 핀·가시 자료/응답 재해시·턴 체인·슬롯/사례/기준 누락·잘못된 ID/인용·미실행 은폐·인간 선언의 비인증·부정 판정/이견 보존·파일 재검토/크기 경계를 확인한다. 기존 준비 검사13개도 관련 회귀로 함께 실행한다. 실제 실행 결과·소요 시간·동기화는 AI_PROGRESS와 해당 target 결과를 따른다.

실제 PROVIDER origin은 현재 계약에서 거부한다. 실제 호출을 위한 검증된 증거 수집 어댑터/요청 단계별 횟수·토큰/시간·도구 한도·모델/가격/비용 상한·중단/기록 정책·명시적 승인은 별도 실행 계획에서 확정해야 한다. 이번 계약의 호출0이나 이전 승인/예약은 실제 실행 권한이 아니다. 이전 TV 보류·기존 사람61쌍·현재 청구 미확인은 유지한다.

다음 단일 기능은 **현재 소스 기준 소규모 실제 모델 평가 실행계획 수립**이다. 계획을 먼저 구체화하며 실제 호출은 승인 전 수행하지 않는다. 이번에는 그 작업을 시작하지 않는다. Eclipse는 F5 갱신만 필요하며 앱/IDE 재시작은 필요 없다.
