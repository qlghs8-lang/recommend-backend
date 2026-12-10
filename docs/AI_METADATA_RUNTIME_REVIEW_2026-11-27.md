# 시간 후보 20개 검증과 NULL 보강 경로 검토

2026-11-27 KST. 고정 메타데이터 배치의 시간 후보 20개를 원문에서 다시 계산하고, 현재 서비스 MySQL의 유형·매핑·NULL 상태와 기존 시간 출처를 읽기 전용으로 확인했다. **이번 범위는 검증과 적용 경로 검토까지 완료했다. Content 반영은 하지 않았다.** 품질 고도화 3단계 전체는 진행 중이다.

## 결과와 근거

| 범위 | 확인 결과 |
|---|---|
| 영화 전체 시간 | 11개, 원문·검토값 일치, 현재 대상 필드 모두 NULL |
| TV 대표 회당 시간 | 9개, 단일 고유 분 값 확인, 현재 대상 필드 모두 NULL |
| 기존 값과 같은 영화 | 니모45=100 / 프리 솔로47=100 / 토이 스토리53=81분. 신규 후보 제외 |
| 빈 TV 시간 | 78/405/441/466/476. 빈 배열 5개는 UNKNOWN 유지 |
| 기존 카탈로그와 매핑 | 각 468개, 고정 공개 8개 열·시간 스키마·매핑 기준 일치 |
| 기존 시간·출처 | 21개. 현재 Content와 출처의 ID/필드/분 값 일치, 후보와 충돌 0 |
| 원문·검토·검색 이력 | 원문 1,048행 / 검토 1,537행 / 검색 enable 이력 1행, 기존 후보 active=0 |

새 `scripts/review_metadata_runtimes.py`는 기존 고정 계획을 검증하는 `metadata_search_activation.fixed_context()`를 사용한다. 원문 투영·판정·비활성 릴리스 해시를 다시 검증하고, 각 시간의 원본 detail 응답 ID·유형·단위·값과 검토 레코드를 연결한다. `runtime_detail_dry_run.decision()`으로 같은 시간 정책을 재사용한다. 영화 전체와 TV 대표 회당 값을 구분하며, 기존 3개·빈 TV 5개도 빠뜨리지 않고 계산한다.

`--live`는 현재 원문/검토/검색 상태와 공개 카탈로그·시간·기존 출처 전체를 반복해서 읽는다. NULL·매핑·스키마·기존 출처 수/분 값이 다르거나 읽기 사이 상태가 바뀌면 중단한다. 기존 출처의 전체 JSON/해시/시각은 읽은 상태에 보존한다. **과거 검색 세션의 `protected-after.json` 및 `live-after.json`과 별도 대조해 출처 21개의 전체 근거·적용시각과 원문/검토/검색/공개 8열 상태가 모두 동일함도 확인했다.** 이 역사 대조 결과는 `historical-preservation.json`에 있다. CLI 자체가 모든 과거 증거 파일을 읽어 대조하는 것은 아니다.

기술적인 출처·정책·현재 상태 일치 검증이다. 새 외부 사실 대조, 독립 사람 검토, 모든 회차의 길이 확인, 실제 추천 응답 품질 평가는 수행하지 않았다. CODEX 검토자 선언을 인증된 운영자나 사람 독립 검토로 바꾸지 않는다. TV 값으로 시리즈 전체 길이나 모든 회차의 정확한 길이를 보장할 수 없다.

- collection SHA: `9cb6bff327f7c73403bbbf66ac65c81fa6fea9dcc724d580e827e49e22818954`
- 비활성 release SHA: `fa075eb4a7d34cf575eb7013d46bce3ad32cfaed3fcc5f8c3cd0c3d37a648bfb`
- 이번 runtime packet SHA: `b32c4db575fbd1af66d64f2bfbe7503562ae9f7faefb4e0eff76b95b6d9597b9`
- 현재 상태 SHA: `93231a0a943378afd5efbddeaf645f4eee5481bbb2b235ecf2c692ee8845f905`

## 기존 적용 도구와의 경계

`apply_runtime_enrichment.py`는 11월 24일의 **별도 runtime 수집 형식**과 `proposal.json`, 원래 coverage baseline, proposal SHA를 요구한다. 이번 자료는 metadata 수집·원문·버전별 검토 릴리스 형식이므로 직접 넣을 수 없다. 신규 테스트에서도 이번 packet을 기존 `load_review()`가 거부함을 확인했다. 기존 수집본을 합성하거나 provider가 새로 반환한 것처럼 변환하지 않는다.

기존 도구의 NULL-only 업데이트, 출처 동시 저장, 잠금 후 시간/유형/매핑 재검사, 완전 일치 재실행과 부분 적용 거부 원칙은 재사용할 수 있다. 다만 기존 SQL은 이번 원문/검토/검색 이력과 공유 advisory lock을 연결하지 않으며, 최종 잠금 아래의 공개 제목/줄거리 등 전체 8개 열 비교도 이번 요구에 맞춰 보강해야 한다. 기존 출처 스키마 검사는 열·PK·FK 중심이므로 새 경로에서는 제약·트리거 등도 다시 검토해야 한다.

**다음 단일 기능은 이번 메타데이터 출처를 그대로 사용하는 NULL 시간 적용 도구의 dry-run 구현과 격리 검증이다.** 다음이 필요하다.

1. 대상 DB/서버·코드·입력·20개 범위·공개 정보·원문/검토/검색 이력·기존 출처 전체를 계획에 고정한다.
2. 쓰기 전 좁은 백업을 검증하고 기존 메타데이터와 같은 advisory lock을 유지한다. 행 잠금 아래 NULL·유형·매핑·전체 공개 정보와 이력을 재확인한다.
3. 20개 Content 채움과 새로운 출처 연결을 한 트랜잭션으로 처리한다. 기존 21개 출처와 시각, 원문 및 비활성 검토 후보는 보존한다. 새 출처 저장 구조는 아직 결정·생성하지 않았다.
4. 완전 일치 재실행만 0건으로 인정한다. 부분 적용·다른 출처·기존값 충돌은 자동 채택/수리하지 않는다. 커밋 응답 유실·사후검증 실패는 영수증과 명시적 재실행으로 처리한다.
5. 소유 임시 MySQL에서 롤백·동시 변경·해시 변조·기존 출처 보존·재실행을 검증한 뒤 실제 서비스 DB 실행을 별도 작업으로 진행한다.

이번 도구는 실행 SQL, legacy collection/proposal, DB 적용 명령을 생성하지 않는다. `VALIDATED_FOR_PATH_DESIGN`은 적용 승인이나 시간이 이미 등록됐다는 상태가 아니다. 기존 검색 자료에도 시간 후보를 넣지 않았다.

## 실행 및 검증

```powershell
python -X utf8 scripts/review_metadata_runtimes.py --output target/metadata-runtime-review-20261127/offline
python -X utf8 scripts/review_metadata_runtimes.py --live --output target/metadata-runtime-review-20261127/live

$env:METADATA_RUNTIME_READ_TEST='true'
$env:PYTHONPATH='scripts'
python -X utf8 -m unittest test_metadata_runtime_review test_runtime_apply test_runtime_detail_dry_run test_runtime_coverage -v
```

작업본/Eclipse **각 78개 PASS**: 신규 오프라인 12개 + 실제 MySQL 읽기 전용 1개 + 기존 시간 관련 65개. 소스에서는 신규 13개와 기존 65개를 나눠 실행했고 Eclipse에서는 합쳐 실행했다. 처음 신규 검사만 실행한 결과 12 PASS/1 opt-in SKIP은 후속 13개 실제 실행 결과와 중복 집계하지 않는다. 최초 샌드박스 로컬 MySQL 접근 실패 후 허용된 실행에서 검증했다.

- 원문·릴리스 변조, ID 불일치, 잘못된 분 값, TV 여러 시간, boolean 영화 시간, 빈 TV의 임의 승격을 차단했다.
- 현재 시간·같은 값의 무출처 채움·유형·매핑·스키마·삭제·부분 채움과 출처 누락/중복/충돌을 차단했다.
- 오프라인 DB 미생성, 기존 산출물 덮어쓰기 금지, 읽기 사이 변경 시 성공 산출물/자동 재시도 없음, 오류 상세 비노출을 확인했다.
- 실제 MySQL 통합 검사에서는 모든 SQL 문 시작을 SELECT/세션설정/읽기 전용 트랜잭션/ROLLBACK으로 제한했다. 서비스 DB DDL/DML 0, 새 TMDB/LLM 호출 0이다.
- 양쪽 `runtime-review.json`, `report.json`, `read-only-state.json`이 바이트 단위로 동일하다. 증거는 양쪽 `target/metadata-runtime-review-20261127/live`, 테스트 로그는 source의 `source-{tests,related-tests}.log`와 Eclipse의 `eclipse-tests.log`에 있다.

Java/React/프롬프트/기존 테스트·평가 정답은 변경하지 않아 Maven·프런트 빌드·브라우저·실제 모델 검사는 반복하지 않았다. 실제 쓰기 경로가 없어 롤백/쓰기 경쟁 조건 검사를 이번 결과로 주장하지 않는다.

## Eclipse 동기화

상위/대상/하위 지침과 차이를 먼저 확인했다. 새 Python 2개와 문서 4개, 총 6개만 선택 동기화하고 기존 문서 3개는 실행본 `target/metadata-runtime-review-sync-20261127/before`에 먼저 백업했다. 원본과 백업·최종 파일 해시, 기존 소스/테스트/문서 보존, 실제 양쪽 검토와 테스트 결과를 `verification.json` 및 `sync-{code,docs}.json`에 기록한다. 설정·비밀값·실행 설정은 복사하지 않았다.

이번 변경은 독립 실행 Python/문서이므로 **Eclipse F5만 필요하며 이번 변경 때문에 백엔드/IDE를 재시작할 필요는 없다.** 앱은 재시작하지 않았다. 이전 Java 검색 변경이 실행 중 프로세스에 로드됐는지는 이번 범위에서 확인하지 않았다.

작품 추가·시간 실제 반영·별도 평가 정답 수정·새 모델 평가·Phase7은 진행하지 않았다. 기존 품질 평가의 사람0/2·의미UNJUDGED·별도검증24턴 미실행·과거 오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN은 유지한다.
