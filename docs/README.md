# Recommend 문서 안내

## 프로젝트 살펴보기

- [백엔드 README](../README.md)에서 서비스 소개, 실행 방법과 API를 확인합니다.
- [AI 채팅 구성도와 설계 설명](portfolio/recommend-ai.md)에서 질문 처리 흐름을 확인합니다.

## 실행과 운영

- [AI 설정](AI_SETUP.md)
- [데모 배포 안내](AI_DEMO_DEPLOY_2026-12-11.md)
- [카탈로그 관리](catalog-pool.md)
- [추천 통계 계약](recommendation-tracking.md)

## 설계와 평가

- [AI 아키텍처](AI_ARCHITECTURE.md)
- [최종 로드맵과 평가 기준](AI_FINAL_ROADMAP.md)
- [QA 요약](AI_FINAL_QA.md)

`evaluation/`, `reviews/`, `sql/`에는 평가 자료와 데이터 변경에 사용하는 파일이 있습니다.

과거 AI 실험 문서는 공개 파일에서 제외했습니다. 일부 과거 실험 스크립트는 해당 문서를 입력으로 사용합니다. 전체 Git 기록이 있는 체크아웃에서 아래 명령으로 문서를 로컬에 복원할 수 있습니다. 같은 경로에 수정한 파일이 있다면 먼저 백업하세요.

```powershell
git -c core.autocrlf=false -c core.eol=lf restore --source=153ab3b414a554c9c14f94ee7de91e1e109e42e4 --worktree -- ':(glob)docs/AI_*_2026-??-??.md' ':(exclude)docs/AI_DEMO_DEPLOY_2026-12-11.md' ':(exclude)docs/AI_DATA_LANDSCAPE_2026-11-25.md'
git -c core.autocrlf=true restore --source=153ab3b414a554c9c14f94ee7de91e1e109e42e4 --worktree -- docs/AI_QUALITY_CLOSEOUT_2026-12-01.md
```
