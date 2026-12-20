# millie-readwise

[English](README.md) | **한국어**

[밀리의서재](https://www.millie.co.kr) 전자책 하이라이트를 [Readwise](https://readwise.io)로 동기화하는 비공식 명령줄 도구입니다.

📝 개발 배경과 과정: [밀리의서재 하이라이트 1,677개를 Readwise로 옮긴 이야기](https://sunforest3.tistory.com/15)

> [!WARNING]
> 이 프로젝트는 (주)케이티밀리의서재 및 Readwise, Inc.와 무관하며, 두 회사의 승인이나 지원을 받지 않았습니다. 공개되지 않은 웹 API를 사용하므로 예고 없이 동작하지 않을 수 있습니다. 본인 계정에 한해 사용하시기 바라며, 사용에 따른 책임은 사용자에게 있습니다.

## 목차

- [개요](#개요)
- [주요 기능](#주요-기능)
- [요구 사항](#요구-사항)
- [설치](#설치)
- [설정](#설정)
- [사용법](#사용법)
- [동작 방식](#동작-방식)
- [제한 사항](#제한-사항)
- [면책 조항](#면책-조항)

## 개요

밀리의서재는 하이라이트를 책 단위로만 조회할 수 있고, 내보내기 기능을 제공하지 않습니다. Readwise 또한 밀리의서재 연동을 지원하지 않습니다.

`millie-readwise`는 밀리의서재 서재에 있는 모든 하이라이트를 가져와 Readwise로 전송합니다. Readwise로 옮긴 하이라이트는 간격 반복 복습 기능에 활용할 수 있고, Notion, Obsidian 등 노트 도구로 내보낼 수 있습니다.

## 주요 기능

- **전체 동기화**: 서재에 있는 모든 책의 하이라이트를 가져옵니다.
- **증분 동기화**: 이미 전송한 하이라이트를 기록하여, 이후 실행 시에는 새 하이라이트만 전송합니다.
- **자동 인증**: 설정된 계정으로 로그인하며, 세션이 만료되면 자동으로 다시 로그인합니다.
- **메타데이터 포함**: 책 제목, 저자, 표지, 메모, 작성 시각, 밀리의서재 책 페이지 링크를 함께 전송합니다.
- **사전 점검 모드**: Readwise로 전송하지 않고 동기화 대상만 확인할 수 있습니다.

## 요구 사항

- [uv](https://docs.astral.sh/uv/) (Python 3.10 이상)
- 아이디와 비밀번호로 로그인하는 밀리의서재 계정
  - 간편 로그인(카카오, 네이버, Apple, Google) 계정은 밀리의서재 계정 설정에서 비밀번호를 먼저 설정해야 합니다.
- Readwise 계정 및 [Access Token](https://readwise.io/access_token)

## 설치

```bash
git clone https://github.com/sunforest30/millie-readwise.git
cd millie-readwise
uv sync
```

## 설정

템플릿을 복사하여 설정 파일을 만들고, 파일 권한을 제한합니다.

```bash
cp config.example.yml config.yml
chmod 600 config.yml
```

`config.yml`에 값을 입력합니다.

```yaml
millie:
  username: ""   # 밀리의서재 아이디 또는 휴대폰 번호
  password: ""   # 밀리의서재 비밀번호
readwise:
  token: ""      # Readwise Access Token
```

| 항목 | 설명 |
| --- | --- |
| `millie.username` | 밀리의서재 아이디 또는 가입된 휴대폰 번호 |
| `millie.password` | 밀리의서재 비밀번호 |
| `readwise.token` | [readwise.io/access_token](https://readwise.io/access_token)에서 발급한 토큰 |

> [!IMPORTANT]
> `config.yml`에는 밀리의서재 비밀번호가 **평문**으로 저장됩니다. 이 파일은 `.gitignore`에 포함되어 있으나, 같은 컴퓨터의 다른 사용자나 프로그램이 읽을 수 없도록 `chmod 600 config.yml`로 권한을 제한하십시오. 절대 커밋하거나 공유하지 마십시오.

## 사용법

Readwise로 전송하지 않고 동기화 대상을 미리 확인합니다.

```bash
uv run millie-readwise --dry-run
```

동기화를 실행합니다.

```bash
uv run millie-readwise
```

출력 예시:

```
Logged in to Millie.
팩트풀니스: 197 new
...
Done: 1677 new highlights from 35 books
```

여러 번 실행해도 결과는 같습니다. 아직 전송되지 않은 하이라이트만 전송됩니다. 정기적으로 실행하려면 `cron` 또는 macOS `launchd`에 명령을 등록하십시오.

## 동작 방식

1. **인증**: 밀리의서재 웹사이트와 동일한 방식으로 로그인합니다. 세션은 `.millie_session.json`에 저장되어 만료 전까지 재사용되며, 만료되면 자동으로 다시 로그인합니다.
2. **수집**: 하이라이트가 있는 책 목록을 조회한 뒤, 책별 하이라이트를 가져옵니다. 서버 부하를 줄이기 위해 요청 사이에 짧은 간격을 둡니다.
3. **전송**: [Readwise Highlights API](https://readwise.io/api_deets)를 통해 책 단위로 하이라이트를 전송합니다.
4. **상태 기록**: 전송한 하이라이트 ID를 `.millie_synced.json`에 기록합니다. 처음부터 다시 동기화하려면 이 파일을 삭제하십시오.

실행 중 생성되는 로컬 파일:

| 파일 | 용도 |
| --- | --- |
| `config.yml` | 사용자 계정 정보 (Git 추적 제외) |
| `.millie_session.json` | 밀리의서재 세션 캐시 (Git 추적 제외) |
| `.millie_synced.json` | 전송 완료된 하이라이트 ID (Git 추적 제외) |

## 제한 사항

- 제목과 저자가 같은 책은 Readwise에서 한 권으로 병합됩니다.
- "종이책 문장" 항목은 동기화되지 않습니다.
- Readwise에서는 하이라이트를 영구 삭제하기 어렵습니다. 첫 동기화 전에 `--dry-run`으로 확인하십시오.
- 밀리의서재 웹사이트가 변경되면 예고 없이 동작하지 않을 수 있습니다.
- 이 도구는 공식 연동이 아니라 밀리의서재 웹사이트가 내부적으로 사용하는 비공개 API를 활용합니다. 본인 하이라이트의 개인 백업 용도로 제작되었으며, 사용 전 밀리의서재 및 Readwise 이용약관을 확인하십시오.

## 면책 조항

이 프로젝트는 개인 사용을 위한 독립적인 비공식 프로젝트입니다. 인증된 사용자 본인의 하이라이트에만 접근하며, 도서 본문을 내려받거나 저장, 재배포하지 않습니다. 밀리의서재 및 Readwise 이용약관 준수에 대한 책임은 사용자에게 있으며, 작성자는 본 소프트웨어 사용으로 발생하는 결과에 대해 어떠한 책임도 지지 않습니다.
