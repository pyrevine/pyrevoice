# Pyrevoice MVP Implementation Plan

## 1. 목표 정의

Pyrevoice의 첫 MVP는 "완전 자동 유튜브 업로드 시스템"이 아니다.

초기 목표는 **검증 가능한 글로벌 테크 이슈를 선별하고, 사람이 승인할 수 있는 60초 쇼츠 발행 패키지를 생성하는 시스템**이다.

```text
테크 이슈 후보 수집
-> 같은 이슈 묶기
-> 출처 기반 검증
-> 60초 영어 스크립트 생성
-> 팩트 체크
-> 사람이 검토 가능한 발행 패키지 저장
```

자동 영상 렌더링, TTS, 유튜브 업로드는 MVP 이후 단계로 둔다.

## 2. 서비스 포지셔닝

서비스의 핵심 메시지는 아래와 같이 정의한다.

> AI 쇼츠 자동 생성기가 아니라, 근거 기반 테크 이슈를 60초로 압축하는 편집 보조 시스템이다.

차별화 포인트는 속도만이 아니라 **확실한 것과 불확실한 것을 구분하는 신뢰성**이다.

각 영상은 아래 구조를 기본 포맷으로 사용한다.

```text
0~3초: The signal
3~15초: What happened
15~35초: Why it matters
35~50초: What is still uncertain
50~60초: One takeaway
```

특히 `What is still uncertain` 섹션을 반드시 포함해 단정적인 자동 뉴스 채널과 구분한다.

## 3. MVP 산출물

MVP는 영상 파일이나 업로드 완료 상태가 아니라, 사람이 검토할 수 있는 발행 패키지를 생성한다.
수집 실행 단위 산출물과 개별 이슈 발행 패키지는 분리해서 저장한다.

예상 출력 구조:

```text
outputs/
├── runs/
│   └── 2026-04-16T090000Z/
│       ├── source_articles.json
│       ├── candidates.json
│       └── collection_report.json
└── stories/
    └── 2026-04-16/apple-ai-delay/
        ├── brief.md
        ├── evidence.json
        ├── script.json
        ├── fact_check.json
        ├── metadata.json
        └── render_plan.json
```

각 파일의 역할:

| 파일 | 목적 |
| --- | --- |
| `brief.md` | 사람이 빠르게 검토할 수 있는 이슈 요약 |
| `evidence.json` | 출처, 확인된 사실, 불확실한 점, 금지 표현 목록 |
| `script.json` | 60초 쇼츠 스크립트와 문장별 근거 claim |
| `fact_check.json` | 스크립트 검증 결과와 차단 사유 |
| `metadata.json` | 제목 후보, 설명, 태그, 메타데이터 검증 근거 |
| `render_plan.json` | 이후 영상 렌더링에 사용할 장면/자막/시각자료 지시안 |
| `source_articles.json` | 수집 실행에서 정규화된 원문 목록 |
| `candidates.json` | 수집 실행에서 생성된 이슈 후보와 점수 |
| `collection_report.json` | 수집 성공/실패, timeout, retry, 소스별 오류 기록 |

## 4. 권장 디렉터리 구조

현재 `eye`, `brain`, `hands`, `voice`, `publisher`, `core` 역할 구분은 유지하되, import 안정성을 위해 패키지 루트를 `src/pyrevoice/`로 고정한다.

```text
src/
└── pyrevoice/
    ├── __init__.py
    ├── cli.py
    ├── core/
    │   ├── __init__.py
    │   ├── schema.py
    │   ├── config.py
    │   ├── http.py
    │   └── storage.py
    ├── eye/
    │   ├── __init__.py
    │   ├── collector.py
    │   ├── sources.py
    │   └── normalize.py
    ├── brain/
    │   ├── __init__.py
    │   ├── cluster.py
    │   ├── rank.py
    │   ├── evidence.py
    │   ├── llm.py
    │   ├── script.py
    │   └── verify.py
    ├── hands/
    │   ├── __init__.py
    │   └── render_plan.py
    ├── voice/
    │   ├── __init__.py
    │   └── narration.py
    └── publisher/
        ├── __init__.py
        └── package.py
```

초기에는 `hands`, `voice`, `publisher`의 실제 렌더링, TTS, 유튜브 업로드 기능을 완성하지 않는다.
단, 이후 확장을 위해 `render_plan.json`, `metadata.json`, `publisher/package.py`의 출력 계약은 미리 정의한다.

`pyproject.toml`에는 아래 CLI entrypoint를 둔다.
기존 `[project]` metadata와 dependencies는 유지하고, 필요한 빌드/CLI/dev 설정만 추가한다.

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project.scripts]
pyrevoice = "pyrevoice.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/pyrevoice"]

[dependency-groups]
dev = ["pytest"]
```

실행 명령은 `uv run pyrevoice <command>` 형태로 통일한다.
루트의 `main.py`가 필요하다면 `pyrevoice.cli:main`을 호출하는 얇은 호환 래퍼로만 유지한다.

CLI 명령은 기본적으로 가장 최근 `run_id`를 사용하되, 재현 가능한 실행을 위해 `--run-id`를 받을 수 있어야 한다.
`story_id`는 날짜와 slug를 포함한 안정적인 ID로 생성한다.

생성 산출물은 기본적으로 버전 관리하지 않는다.
Phase 1에서 `.gitignore`에 `outputs/`, 임시 다운로드/캐시 경로, 원본 API 응답 덤프 경로를 추가한다.
공유 가능한 샘플은 실제 실행 산출물이 아니라 `tests/fixtures/` 또는 `examples/` 아래의 익명화된 최소 fixture로만 관리한다.

## 5. 핵심 데이터 모델

할루시네이션 방지를 위해 모든 생성물은 중간 데이터 계약을 거쳐야 한다.

### 5.1 SourceArticle

외부 소스에서 수집한 원문 단위 데이터다.

```text
id
run_id
source_name
source_url
title
summary
published_at
author
fetched_at
source_type
reliability_hint
canonical_url
content_hash
usage_rights
source_terms_url
content_usage_notes
raw_payload
```

`raw_payload`는 RSS entry, API 응답 메타데이터, 요약문 등 재현에 필요한 최소 원본 필드로 제한한다.
기사 본문 전체를 장기 저장하는 방식은 MVP 범위에서 제외한다.

`source_type` 예시:

```text
rss
official_blog
search_api
hacker_news
press_release
```

### 5.2 StoryCandidate

여러 기사를 묶은 하나의 이슈 후보이다.

```text
id
story_id
story_slug
headline
articles
entities
source_count
official_source_count
novelty_score
impact_score
visual_score
risk_score
publish_score
independent_source_count
source_similarity_flags
score_reasons
run_id
```

### 5.3 EvidenceSpan

원문에서 claim을 지지하는 최소 근거 단위다.

```text
source_article_id
source_url
published_at
quote
start_char
end_char
extraction_method
```

`start_char`, `end_char`는 원문 위치를 알 수 있을 때만 채운다.
RSS 요약처럼 위치가 불명확한 경우에는 `quote`와 `source_url`을 필수로 둔다.

### 5.4 FactClaim

스크립트에서 사용할 수 있는 최소 사실 단위다.

```text
id
text
source_article_ids
evidence_spans
support_level
claim_type
confidence
extraction_method
```

`support_level` 값:

```text
supported
weak
contradicted
unsupported
```

`claim_type` 값:

```text
date
number
quote
company
product
event
prediction
interpretation
```

`extraction_method` 값:

```text
rule
llm
human
fixture
```

### 5.5 EvidencePack

스크립트 생성의 유일한 입력으로 사용되는 검증 묶음이다.

```text
story_id
confirmed_facts
uncertain_points
do_not_say
source_articles
claims
evidence_spans
```

### 5.6 CollectionReport

수집 실행 단위의 성공/실패와 재시도 결과를 기록한다.

```text
run_id
started_at
finished_at
source_results
errors
article_count
candidate_count
```

`source_results`에는 소스별 요청 URL, 응답 상태, timeout 여부, retry 횟수, 수집 개수를 기록한다.

### 5.7 ScriptSegment

스크립트의 문장 또는 짧은 문단 단위다.

```text
id
segment_type
text
claims_used
duration_sec
```

`segment_type` 값:

```text
factual
interpretation
uncertainty
transition
cta
```

### 5.8 ScriptDraft

EvidencePack을 기반으로 만든 60초 스크립트다.

```text
story_id
segments
estimated_duration_sec
```

`segments`는 아래 포맷을 따르되, 각 문장은 `ScriptSegment`로 저장한다.

```text
hook
what_happened
why_it_matters
what_is_uncertain
takeaway
```

### 5.9 MetadataDraft

제목, 설명, 태그의 사실 주장을 검증하기 위한 메타데이터 모델이다.

```text
story_id
title_candidates
description
tags
title_claims_used_by_candidate
description_claims_used
policy_risk_notes
```

### 5.10 ReviewResult

발행 패키지 생성 여부를 결정하는 검증 결과다.

```text
story_id
passed
blocked_reasons
unsupported_claims
risky_phrases
metadata_risks
render_plan_risks
required_human_checks
```

### 5.11 RenderPlan

실제 영상 렌더링 전 단계에서 사람이 검토할 장면 구성안이다.

```text
story_id
scenes
asset_search_hints
prohibited_asset_notes
caption_style
estimated_duration_sec
```

각 scene에는 최소한 아래 필드를 포함한다.

```text
id
script_segment_id
screen_text
visual_intent
asset_search_hint
prohibited_asset_notes
duration_sec
```

## 6. 할루시네이션 방지 원칙

스크립트 생성 전에 아래 원칙을 코드와 프롬프트에 모두 반영한다.

1. EvidencePack에 없는 사실은 말하지 않는다.
2. 숫자, 날짜, 회사명, 제품명, 인용문은 반드시 `FactClaim.source_article_ids`와 `evidence_spans`를 가진다.
3. `unsupported` 또는 `contradicted` claim은 스크립트에 포함할 수 없다.
4. `weak` claim은 `what_is_uncertain` 섹션에서만 사용할 수 있다.
5. 모델이 일반 배경지식을 추가하지 못하게 한다.
6. 과장 표현은 검증 없이 금지한다.
7. 제목, 설명, 태그는 스크립트와 EvidencePack보다 강하게 주장할 수 없다.
8. LLM 응답은 구조화된 JSON 스키마로만 받으며, 파싱 실패나 필수 필드 누락 시 해당 단계는 실패 처리한다.
9. 원문 전체를 그대로 재배포하지 않고, 검증에 필요한 짧은 근거 스니펫과 출처 URL 중심으로 저장한다.

금지 또는 주의 표현 예시:

```text
revolutionary
breakthrough
confirmed
will change everything
guaranteed
the first ever
never seen before
```

위 표현은 명확한 근거가 없으면 `risky_phrases`로 기록하고 재작성한다.

LLM 호출 공통 규칙:

```text
temperature는 낮게 설정
입력은 EvidencePack 또는 명시된 중간 산출물로 제한
출력은 Pydantic 모델로 검증 가능한 JSON만 허용
필수 필드 누락, JSON 파싱 실패, 근거 없는 claim 생성 시 재시도 후 실패 처리
실제 API 호출 경로와 fixture replay 경로를 동일 인터페이스로 제공
```

## 7. 검증 게이트

### 7.1 Source Gate

이슈 후보가 최소 기준을 충족하는지 확인한다.

통과 조건:

```text
독립 출처 2개 이상
또는 공식 출처 1개 + 신뢰 가능한 2차 출처 1개 이상
```

`독립 출처`는 단순 도메인 수가 아니라 출처 유형, 공식 출처 여부, 제목/요약 유사도, 원천 보도 재전재 가능성을 함께 고려한다.

차단 조건:

```text
단일 블로그 또는 단일 소셜 게시물만 존재
출처 발행일이 너무 오래됨
원문 접근 실패
출처가 서로 같은 문장을 재전재한 것으로 판단됨
소스 이용 약관 또는 사용 권한이 발행 패키지 저장 방식과 충돌함
```

### 7.2 Claim Gate

스크립트에 사용할 사실 단위를 검증한다.

통과 조건:

```text
각 claim이 최소 1개 이상 source_article_ids를 가짐
각 claim이 최소 1개 이상 evidence_spans를 가짐
핵심 claim은 서로 다른 출처 2개 이상에서 지지됨
날짜, 숫자, 제품명, 회사명이 원문과 일치함
```

차단 조건:

```text
근거 없는 숫자
근거 없는 미래 예측
원문에 없는 원인/의도 추정
출처 간 충돌이 있는데 단정적으로 표현한 claim
```

### 7.3 Script Gate

생성된 스크립트를 EvidencePack과 대조한다.

통과 조건:

```text
factual, interpretation, uncertainty segment가 claims_used에 연결됨
unsupported claim 없음
불확실한 내용은 what_is_uncertain 섹션에만 존재
예상 길이 45~65초 범위
```

차단 조건:

```text
EvidencePack에 없는 배경 설명 추가
과장 표현 포함
출처가 약한 내용을 확정적으로 표현
영상 제목과 본문 claim 불일치
```

`transition`, `cta` segment는 claim 없이 허용한다.
다만 사실 주장처럼 보이는 문구가 포함되면 `factual` segment로 재분류해 검증한다.

### 7.4 Metadata Gate

제목, 설명, 태그가 스크립트보다 강하게 주장하지 않는지 확인한다.

통과 조건:

```text
제목 후보의 사실 주장이 title_claims_used_by_candidate에 연결됨
설명문의 사실 주장이 description_claims_used에 연결됨
태그가 영상 본문과 무관한 트래픽 유도용 키워드를 포함하지 않음
policy_risk_notes에 남은 고위험 항목이 없음
```

차단 조건:

```text
본문에 없는 사실을 제목에서 단정함
불확실한 내용을 제목에서 확정적으로 표현함
설명문 출처 링크가 evidence.json과 불일치함
태그가 이슈와 무관한 인기 키워드를 포함함
```

### 7.5 RenderPlan Gate

장면 구성안이 스크립트와 근거 범위를 벗어나지 않는지 확인한다.

통과 조건:

```text
각 scene의 script_segment_id가 ScriptDraft.segments에 존재함
screen_text가 연결된 script segment보다 강한 사실 주장을 하지 않음
asset_search_hint와 visual_intent가 EvidencePack/ScriptDraft의 범위를 벗어나지 않음
prohibited_asset_notes가 비어 있지 않음
scene duration 합계가 ScriptDraft.estimated_duration_sec와 크게 어긋나지 않음
```

차단 조건:

```text
존재하지 않는 script_segment_id를 참조함
화면 텍스트가 스크립트에 없는 사실을 단정함
시각자료 검색 힌트가 실존 인물, 제품, 로고, 저작권 자료를 부정확하게 암시함
금지 asset 조건이 누락되어 저작권/오인 리스크를 제어할 수 없음
```

### 7.6 Human Gate

MVP에서는 사람이 최종 승인하기 전까지 업로드하지 않는다.

사람이 확인할 최소 파일:

```text
brief.md
evidence.json
script.json
metadata.json
render_plan.json
fact_check.json
```

## 8. 이슈 랭킹 기준

최신순으로만 고르면 흔한 자동 뉴스 채널이 되기 쉽다.
각 이슈 후보는 아래 점수로 정렬한다.

```text
publish_score =
  evidence_score
+ novelty_score
+ impact_score
+ visual_score
- risk_score
```

각 점수는 `0~5` 범위로 계산한다.
`publish_score`가 같으면 `risk_score`가 낮고 `evidence_score`가 높은 후보를 우선한다.

점수 정의:

| 점수 | 의미 |
| --- | --- |
| `evidence_score` | 출처 수, 공식 출처 여부, 출처 신뢰도 |
| `novelty_score` | 어제와 비교해 새롭게 달라진 점이 있는지 |
| `impact_score` | 사용자, 산업, 시장에 실제 영향이 있는지 |
| `visual_score` | 쇼츠 영상으로 설명하기 쉬운지 |
| `risk_score` | 루머, 과장, 저작권, 정책 리스크 |

초기 규칙:

| 조건 | 점수 반영 |
| --- | --- |
| 공식 출처 1개 이상 | `evidence_score +2` |
| 독립 2차 출처 2개 이상 | `evidence_score +2` |
| 제목/요약 유사도가 높아 같은 원천 전재로 의심됨 | `independent_source_count`에서 제외 |
| 24시간 이내 새 정보 | `novelty_score +2` |
| 사용자 행동이나 산업 구조에 직접 영향 | `impact_score +2` |
| 화면으로 설명할 명확한 제품, 장면, 수치가 있음 | `visual_score +1~2` |
| 단일 루머, 익명 출처, 과장 표현 중심 | `risk_score +2~5` |

초기 구현은 LLM 판단보다 규칙 기반 점수를 우선한다.
LLM은 점수 설명을 보조하는 역할로 제한한다.

## 9. 1차 지원 소스

MVP에서는 소스를 무리하게 늘리지 않는다.

우선순위:

1. TechCrunch RSS
2. The Verge RSS
3. Hacker News
4. 주요 기업 공식 블로그
5. NASA 또는 주요 우주기관 공식 자료

초기에는 뉴스 검색 API를 보조 수단으로만 사용한다.
검색 API 결과는 중복 기사나 낮은 품질 소스가 섞일 수 있으므로 Source Gate를 반드시 통과해야 한다.

## 10. 구현 순서

### Phase 1. 데이터 계약과 수집 안정화

목표:

```text
외부 소스를 안정적으로 수집하고 SourceArticle로 정규화한다.
```

작업:

1. 패키지 루트를 `src/pyrevoice/`로 정리하고 CLI entrypoint를 추가
2. `src/pyrevoice/core/schema.py`에 Pydantic 모델 정의
3. `src/pyrevoice/core/config.py`에 환경 변수와 timeout 설정 정의
4. `src/pyrevoice/core/http.py`에 `fetch_url(url, timeout, retries)` 계층 추가
5. `src/pyrevoice/eye/collector.py`의 반환값을 `SourceArticle`로 통일
6. `pyrevoice collect`에 실제 네트워크 수집과 fixture 기반 offline mode를 모두 지원
7. RSS는 실제 네트워크 수집 시 `requests.Session.get(..., timeout=...)`으로 XML을 받은 뒤 `feedparser.parse(response.content)`로 파싱
8. 기존 `src/eye`, `src/core`, `src/brain`, `src/hands`, `src/voice`, `src/publisher` sibling 경로를 `src/pyrevoice/*` 구조로 정리하고 이전 sibling 디렉터리에는 구현 파일을 남기지 않음
9. 기존 경로 호환 shim은 두지 않고 `pyrevoice.*` import로 통일
10. 수집 실패는 빈 리스트로 삼키지 않고 `outputs/runs/<run_id>/collection_report.json`에 기록
11. NewsAPI 또는 검색 API 키는 함수 인자가 아니라 config/env에서 주입하고 params/header 기반 요청으로 처리
12. 원문 저장은 `usage_rights`, `source_terms_url`, `content_usage_notes`를 함께 남기고 필요한 짧은 스니펫 위주로 제한
13. `.gitignore`에 `outputs/`, 임시 다운로드/캐시 경로, 원본 API 응답 덤프 경로를 추가
14. `pytest`를 개발 의존성으로 추가
15. `pyproject.toml` 변경 후 `uv lock` 또는 `uv sync --group dev`를 실행해 `uv.lock`을 동기화

완료 기준:

```text
uv lock
uv run pyrevoice --help
uv run pyrevoice collect --fixture tests/fixtures/rss/
uv run python -m py_compile src/pyrevoice/cli.py src/pyrevoice/core/schema.py src/pyrevoice/eye/collector.py
uv run pytest
```

offline fixture collect 실행 시 10개 이상의 `SourceArticle`을 `outputs/runs/<run_id>/source_articles.json`에 저장하고, 소스별 성공/실패가 `outputs/runs/<run_id>/collection_report.json`에 기록된다.
실제 RSS 수집은 별도 smoke test로 분리한다.

선택 smoke test:

```text
uv run pyrevoice collect --live
```

live RSS smoke test는 네트워크 상태와 외부 소스 응답에 영향을 받으므로 Phase 1 필수 완료 기준에는 포함하지 않는다.

### Phase 2. 이슈 묶기와 랭킹

목표:

```text
단일 기사 목록이 아니라 발행 가능한 이슈 후보 목록을 만든다.
```

작업:

1. `src/pyrevoice/brain/cluster.py` 구현
2. 제목, 엔티티, URL, 발행일 기준으로 같은 이슈 묶기
3. `StoryCandidate` 생성
4. `src/pyrevoice/brain/rank.py`에서 규칙 기반 점수 계산
5. 제목/요약 유사도를 이용해 같은 원천 전재 가능성을 `source_similarity_flags`에 기록

완료 기준:

```text
uv run pyrevoice candidates
```

명령 실행 시 상위 후보 3~5개와 점수 근거를 출력한다.
후보 목록은 `outputs/runs/<run_id>/candidates.json`에도 저장한다.

### Phase 3. EvidencePack 생성

목표:

```text
스크립트 생성 전에 사용할 수 있는 사실과 사용할 수 없는 내용을 분리한다.
```

작업:

1. `src/pyrevoice/brain/evidence.py` 구현
2. `src/pyrevoice/brain/llm.py`에 `LLMClient` 또는 `ClaimExtractor` 인터페이스 구현
3. 기사별 핵심 claim 추출
4. claim에 `source_article_ids`와 `evidence_spans` 연결
5. LLM 응답은 실제 API 호출과 fixture replay를 분리
6. claim마다 `confidence`와 `extraction_method` 기록
7. `confirmed_facts`, `uncertain_points`, `do_not_say` 생성

완료 기준:

```text
uv run pyrevoice evidence --story <story_id> --run-id <run_id>
```

명령 실행 시 `evidence.json`을 저장한다.
각 claim에는 근거 스니펫 또는 원문 위치가 있어야 한다.
저장 위치는 `outputs/stories/<date>/<story_slug>/evidence.json`이다.

### Phase 4. 스크립트 생성

목표:

```text
EvidencePack만 사용해 60초 쇼츠 스크립트를 생성한다.
```

작업:

1. `src/pyrevoice/brain/script.py` 구현
2. 고정 포맷 적용
3. 문장 또는 짧은 문단을 `ScriptSegment`로 저장
4. factual, interpretation, uncertainty segment에 `claims_used` 연결
5. 제목 후보와 설명 초안 생성
6. `src/pyrevoice/hands/render_plan.py`에서 ScriptSegment 기반 `RenderPlan` 생성
7. `render_plan.json`에는 scene 순서, `script_segment_id`, 화면 텍스트, asset/search hint, 금지 asset 조건을 포함
8. LLM 제공자 결정 전에는 fixture 기반 생성 경로를 먼저 구현

완료 기준:

```text
uv run pyrevoice script --story <story_id>
```

명령 실행 시 `script.json`, `metadata.json`, `render_plan.json`을 저장한다.
저장 위치는 `outputs/stories/<date>/<story_slug>/` 아래다.

### Phase 5. 스크립트 검증과 패키징

목표:

```text
근거 없는 문장이 포함된 패키지는 발행 후보에서 제외한다.
```

작업:

1. `src/pyrevoice/brain/verify.py` 구현
2. ScriptDraft와 EvidencePack 대조
3. risky phrase 탐지
4. MetadataDraft와 EvidencePack 대조
5. RenderPlan과 ScriptDraft 대조
6. `fact_check.json` 생성
7. `src/pyrevoice/publisher/package.py`에서 사람이 볼 수 있는 `brief.md` 생성

완료 기준:

```text
uv run pyrevoice package --story <story_id>
```

명령 실행 시 `outputs/stories/<date>/<story_slug>/` 아래 발행 패키지를 생성한다.

## 11. MVP에서 하지 않을 것

초기 구현 범위를 좁히기 위해 아래 항목은 제외한다.

```text
유튜브 자동 업로드
TTS 자동 생성
영상 자동 렌더링
썸네일 이미지 생성
완전 자동 발행
다국어 확장
실시간 알림 시스템
```

이 항목들은 발행 패키지 품질이 검증된 이후 붙인다.

## 12. 테스트 계획

외부 네트워크에 의존하지 않는 테스트를 우선한다.
실제 `outputs/` 산출물은 테스트 fixture로 직접 사용하지 않는다.
테스트 fixture는 익명화하거나 최소 필드만 남긴 샘플로 제한한다.

권장 fixture 구조:

```text
tests/
└── fixtures/
    ├── rss/
    ├── llm/
    └── packages/
```

필수 테스트:

1. RSS fixture를 `SourceArticle`로 정규화하는 테스트
2. 출처가 1개뿐인 후보가 Source Gate에서 탈락하는 테스트
3. `unsupported` claim이 Script Gate에서 차단되는 테스트
4. `weak` claim이 확정 표현으로 쓰였을 때 차단되는 테스트
5. factual segment에 `claims_used`가 없으면 Script Gate에서 차단되는 테스트
6. transition 또는 cta segment가 claim 없이 통과하는 테스트
7. 제목이 스크립트보다 강한 주장을 할 때 Metadata Gate에서 차단되는 테스트
8. 존재하지 않는 `script_segment_id`를 가진 scene이 RenderPlan Gate에서 차단되는 테스트
9. `screen_text`가 스크립트보다 강한 주장을 할 때 RenderPlan Gate에서 차단되는 테스트
10. `source_articles.json`, `candidates.json`, `evidence.json`, `script.json`, `metadata.json`, `render_plan.json`, `fact_check.json`, `collection_report.json` 저장 형식 테스트
11. 네트워크 없이 실행되는 `uv run pytest` 테스트

선택 테스트:

1. 실제 RSS 소스 smoke test
2. LLM 응답 fixture 기반 script generation regression test
3. risky phrase 탐지 테스트
4. HTTP timeout/retry 동작 테스트
5. fixture 기반 expected JSON schema 비교 테스트
6. `uv run pyrevoice collect --live` 기반 live RSS smoke test

## 13. 운영 정책

MVP 운영 중에는 아래 원칙을 지킨다.

1. 사람이 승인하지 않은 콘텐츠는 업로드하지 않는다.
2. 단일 출처 이슈는 기본적으로 발행하지 않는다.
3. 루머성 이슈는 조회수가 높아 보여도 제외한다.
4. 출처가 약한 내용은 반드시 불확실성 섹션으로 이동한다.
5. 제목은 스크립트보다 강하게 주장할 수 없다.
6. 원문 기사 문장 구조를 따라 쓰지 않는다.
7. 출처 링크는 `brief.md`와 설명문 초안에 남긴다.
8. 제목, 설명, 태그의 사실 주장은 Metadata Gate를 통과해야 한다.

## 14. YouTube 정책과 플랫폼 리스크

자동화된 대량 콘텐츠는 반복 콘텐츠 또는 재사용 콘텐츠로 보일 수 있다.
따라서 MVP에서는 원본성, 검증 과정, 사람 승인 절차를 시스템에 남기는 것이 중요하다.

참고 문서:

- [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392)
- [YouTube Shorts monetisation policies](https://support.google.com/youtube/answer/12504220?hl=en-GB)
- [YouTube Data API quota costs](https://developers.google.com/youtube/v3/determine_quota_cost)

초기에는 YouTube Data API 업로드 자동화를 구현하지 않는다.
발행 패키지가 충분히 안정화된 뒤 `publisher` 모듈에서 별도 단계로 검토한다.

## 15. 성공 기준

기술적 성공 기준:

```text
하루 20개 이상 SourceArticle 수집
상위 3~5개 StoryCandidate 생성
각 후보별 EvidencePack 생성
각 핵심 claim에 evidence_spans 존재
unsupported claim 포함 시 자동 차단
metadata가 본문보다 강한 주장을 하면 자동 차단
render_plan.json 생성 및 RenderPlan Gate 통과
사람이 5분 안에 검토 가능한 brief 생성
```

콘텐츠 성공 기준:

```text
확정 사실과 불확실성이 분리되어 있음
각 핵심 사실 주장에 출처와 근거 스니펫이 있음
제목이 본문보다 과장되지 않음
단순 요약이 아니라 why it matters가 포함됨
```

채널 검증 기준:

```text
10개 이상 수동 발행 후 평균 시청 지속 시간 확인
댓글에서 사실 오류 지적이 반복되는지 확인
어떤 포맷이 저장/공유를 만드는지 확인
```

## 16. 다음 결정 사항

구현 전에 아래 항목을 확정해야 한다.

1. 1차 콘텐츠 언어: 영어
2. 1차 카테고리: AI, 미래 기술, 우주, 가젯 중 우선순위
3. LLM 제공자: OpenAI, Anthropic, Gemini 중 선택
4. 첫 주 운영 방식: 하루 1개 수동 발행 또는 하루 3개 후보 생성
5. 발행 기준: 최소 출처 수와 공식 출처 요구 여부

권장 초기값:

```text
언어: 영어
카테고리: AI + 미래 기술
LLM: 하나만 선택해 단순화
운영: 하루 3개 후보 생성, 1개 수동 발행
발행 기준: 독립 출처 2개 이상 또는 공식 출처 1개 + 2차 출처 1개
```
