# 입력량을 제한한 별도 메모리 SDK 어댑터

2026-11-29 KST. 품질 고도화4단계 안의 단일 작업이다. `OFFLINE_SEMANTIC_BOUNDARY_COMPACT_V1`을 별도로 추가해 지침·예시의 반복 메타데이터를 줄이고 실제 openai-java4.105.0의 직렬화·응답 처리를 **소유 메모리 HTTP transport**로 검증했다. 기존 전체예시 버전·계약·유료 정책·제품 경로는 보존했다.

## 입력량과 보존 범위

| 항목 | 이전 전체예시 버전 | 새 축약 버전 |
| --- | --- | --- |
| 공개 의미 요청 / 후보 | 17 / 61 | 17 / 61 |
| 가상 예시 / 경계군 | 16 / 7 | 16 / 7 |
| 누적 컨텍스트 UTF-16 길이 | 579,407 | **166,725** |
| 기존 SDK의 누적 상한 | 196,608 | **196,608 유지**, 여유29,883 |
| 17개 SDK wire의 총bytes | 이전 JSON측정1,489,632 | **491,207**, 실제 SDK 측정 |
| 단일 wire 최대bytes | 89,223 | **30,531** |

새 지침은6,006 UTF-16자다. 가상 예시마다 ID·경계군·질문·가시 줄거리·작성자 기대 판정·이유를 보존하고, 반복된 그룹/차원 양식·상태 필드와 장식용 가상 제목을 예시 입력에서 제외했다. 16예시의 질문·줄거리·판정·이유가 원본과 정확히 같은지 검사한다. 핵심 지침에는 동일 시공간 반증, 구체성, 상호성, 가족 맥락, 중심성, 모호함/근거 부족, 잔여 의미, NOT_APPLICABLE 우회 금지, 인용·비신뢰 입력·자기 선언 한계를 남겼다.

**공개 개발요청의 원 질문·조건·그룹·serverChecks·후보의 모든 공개 필드는 줄이지 않았다.** 모든 요청에 후보별 snapshotBindings를 추가하고 새 프로토콜/지침/스키마template/부모wire/스냅샷 연결로 fingerprint를 새로 계산한다. 이전 61쌍의 모델/Codex 판정을 지침 정답으로 넣지 않는다. 가상 예시16개의 라벨은 개발자가 작성한 합성 기대값이며 실제 카탈로그 정답이 아니다.

## SDK 단계와 의미 경계 단계의 구분

1. Python이 기존 공개입력·코드 SHA를 확인하고 새 compact 요청/스키마/합성응답/고정 memory-plan을 만든다. Java는 plan SHA `2f4a228ba0f80fd9257f53dbdcd650b95993386ec1bbc384918493c5b70d0e97`와 그 안의 모든 파일·기존 입력pin을 확인한다.
2. Java SDK가 실제 `ResponseCreateParams`를 직렬화한다. 준비된 JSON과 SDK JSON의 전체 구조·입력 문자열·스키마·flags가 같은지 검사한다. 메모리 HTTP가 SDK가 보낸 body의 SHA를 다시 확인한다.
3. 소유 메모리 응답을 실제 SDK가 디코딩한다. 모델/tier/status·메시지/거절·출력 크기·합성usage 관계와 protocol/domain/fingerprint/ID/snapshot 연결을 검사한다. 상태는 `MEMORY_SDK_DECODED_BOUND_NOT_ENTAILED`이다.
4. 실제 SDK가 반환한 텍스트를 Python에서 다시 읽어 새 차원 적용 여부, 그룹 전체·인용·모순의 범위·잔여 의미·전체 판정 일관성까지 검사한다. SDK 연결 검사만 통과하고 의미 차원이 잘못된 응답은 이 단계에서 거부한다.

Java 단계만으로 전체 의미 선언 검사를 마쳤다고 보고하지 않는다. Python 후검사도 자연어 함의나 모델의 적용 여부 자기 선언을 진실로 인증하지 않는다. REQUIRED/NOT_REQUIRED/UNCERTAIN은 모델의 해석이며 잘못된 지원·비적용 선언은 통과할 수 있다. 모든 단계에서 의미UNJUDGED·정확도null·제품허가/의미인증/전체요청검증false를 유지한다.

## 메모리 제한과 실패 처리

- SDK는 고정17요청만 받으며 같은 batch 재실행을 금지한다. 구조-only3step은 이번 어댑터의 대상이 아니며 새 우회 경로를 추가하지 않았다.
- 기존 누적196,608 UTF-16상한을 유지한다. 단일 wire262,144bytes·전체wire2,097,152bytes, 합성입력proxy+2×출력allowance의 기존2,000,000상한도 검사한다. 실제 재생의 proxy769,735와 output allowance69,632를 합산한 값은908,999로 상한 이내다.
- 실제 accounting은 attempts17/clients1/usageKnown17/unknown0/context166,725/wire491,207이다. usage는 합성 input1,700/cached340/output850/reasoning170이며 캐시/추론이 각각 입력/출력의 부분집합임을 검사한다. **이 수치는 제공자에서 측정한 토큰 사용량이나 비용이 아니다.**
- 요청당 최대20초, 전체 작업 동시1개, retries0이다. 429/500·불완전/거절·잘못된model·usage·fingerprint/ID/snapshot·과대/다중바이트본문을 거부한다. 오류 후 닫고 실패한 시도도 카운터에서 지우지 않는다. 시간초과·close 후 늦은 응답은 성공 상태로 반영하지 않는다.
- 네트워크 client/키조회/live factory가 없다. API키 필드는 명백한 합성 문자열이고 endpoint는 `.invalid`이며 HTTP 구현은 메모리 callback만 사용한다. 예외에는 provider 본문·원인·토큰을 전달하지 않는다. 실제 금전 예약·journal을 만들지 않는다.

## 실제 실행 결과와 남은 검증

17 SDK 메모리 교환/61합성UNKNOWN의 직렬화·디코드·후검사가 모두 통과했다. 새 Java15개와 기존 계약/SDK의 선택8개, 새 Python12개와 기존86개를 검사한다. 정확한 양쪽 실행 결과는 AI_PROGRESS와 이번 verification.json에 기록한다. 독립 Ajv6.12.6 검사도 새17schema/정상17통과·잘못된68거부를 확인했다. 기존 CJS 검증기와 프런트 설치를 사용했으며 패키지를 설치하거나 프런트 파일을 수정하지 않았다.

실제 SDK codec 호환성은 확인했지만 **provider의 Structured Outputs 부분집합 수용, 출력상한4096의 충분성, 실제 지연·토큰·비용·모델 판정 품질은 검증하지 않았다.** 합성응답UNKNOWN61은 새 모델 판정이 아니다. 원래 품질 고도화4단계와 실환경 종합 수용은 계속 미완료다. 기존B2 원본 위반·61쌍 세부 미해결·독립사람0/2도 유지한다.

## 파일과 실행

- Python 준비/후검사: `scripts/semantic_boundary_compact.py`, 검사 `scripts/test_semantic_boundary_compact.py`
- 실제 SDK 메모리 어댑터/검사: `src/test/java/com/example/recommend/chat/config/SemanticBoundaryMemorySdk.java`, `SemanticBoundaryMemorySdkTest.java`
- 산출물: `target/semantic-boundary-memory-sdk-20261129/prepared-v1`의6파일, `sdk-replay.json`, `sdk-accounting.json`, `post-sdk-check.json`, `schema-check.json`, `verification.json`.

```powershell
# 기본은 입력/SDK 결과를 읽지 않는 readiness다.
python -B scripts/semantic_boundary_compact.py
python -B scripts/semantic_boundary_compact.py --build
python -B -m unittest discover -s scripts -p test_semantic_boundary_compact.py -v
.\mvnw.cmd -o -q '-Dtest=SemanticBoundaryMemorySdkTest' test
python -B scripts/semantic_boundary_compact.py --verify-sdk
node scripts/check_semantic_adapter_schema.cjs 'C:/Users/jaehyeon/recommend-front/node_modules/ajv' target/semantic-boundary-memory-sdk-20261129/prepared-v1/schema-cases.json
```

준비/SDK/후검사 산출물은 기존 내용이 다르면 덮어쓰지 않는다. 계획·자료를 수정하려면 별도 버전과 새검토가 필요하다. 기존 유료/validation24/과거 주석은 hash만 확인하며 파싱·실행·정답사용하지 않았다. 추가provider/서비스DB쓰기/비용예약0, 기존누적예약$1.994072100/실청구UNKNOWN 유지다. 제품/Spring/React/브라우저/전체 회귀는 이번에 실행하지 않았다.

다음 단일 작업 후보는 **새 compact 프로토콜의 기본 비활성 실제 개발평가 실행기 준비**다. provider 스키마/출력 상한과 신선한 가격·누적예산·고정 입력·원장/오류/시간 한도를 확인하는 경로가 필요하다. 준비만으로 실제 호출하지 않으며 새 요청 전 시작하지 않는다.

이번 변경은 test-only Java/Python·문서로 한정했다. Eclipse F5만 필요하며 앱/백엔드/IDE를 재시작하지 않았다. 이전 제품 Java 변경의 실행 앱 로드 여부는 이번에 확인하지 않았다.
