[English](../README.md)

<p align="center">
  <img src="Showcase/app-icon.png" width="96" alt="Disk Space 앱 아이콘">
</p>

<h1 align="center">MacFreeSpace</h1>

<p align="center">
  <strong>내 Mac에서 무엇이 공간을 쓰고 있고, 지우면 어떤 영향이 있을까요?</strong><br>
  용도별 사용량을 살펴보고, 남길 파일을 확인한 뒤 사본을 하나씩 정리하세요.
</p>

<p align="center">
  <a href="https://github.com/ComBba/MacFreeSpace/releases/tag/v0.1.0-preview.2">미리보기 다운로드</a> ·
  <a href="#시작하기">시작하기</a> ·
  <a href="#macbook-air-실측-사례">실제 정리 내역</a> ·
  <a href="#정리할-수-있는-범위">정리 범위</a> ·
  <a href="Desktop/README.md">개발자 안내</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Showcase/dashboard-dark.png">
  <img src="Showcase/dashboard-light.png" alt="디스크 전체 사용률, 용도별 공간과 선택한 범주의 정리 위험을 함께 보여 주는 macOS 대시보드" width="100%">
</picture>

**MacFreeSpace의 macOS 앱은 Disk Space입니다.** macOS 14 이상에서 로컬로 실행됩니다.

위 대시보드는 예시 데이터입니다. 아래는 실제 MacBook Air 한 대에서 측정한 결과입니다.

## MacBook Air 실측 사례

**여유 공간이 79.88 GB에서 86.03 GB로 늘었습니다.** 2026년 12월 12일 같은 디스크에서 정리 전후를 비교한 결과입니다. 실행 중인 빌드 작업과 Android 가상 기기, 시간별 백업 24개는 유지했습니다.

> **어떻게 측정했나요?** Disk Space로 사용량을 확인하고 별도 로컬 도구로 아래 작업을 수행했습니다. 미리보기 앱이 여섯 작업을 일괄 실행하지는 않습니다. [현재 앱에서 할 수 있는 일](#정리할-수-있는-범위)을 먼저 확인하세요.

[![MacBook Air 실측 보고서. 여유 공간 순증가 6.15 GB와 여섯 가지 작업의 측정값](Showcase/macbook-air/00-overview.png)](Showcase/macbook-air/00-overview.png)

아래 항목을 누르면 작업별 측정값과 확인 절차를 볼 수 있습니다. 요약과 상세 화면은 당시 실행 기록으로 작성한 보고서입니다.

| 정리 대상 | 처리 범위 | 측정값 | 사용에 미치는 영향 |
| --- | --- | ---: | --- |
| [비활성 CI 의존성](Showcase/macbook-air/01-ci.png) | 4개 작업공간의 폴더 17개 | 2.17 GB | 다음 빌드에서 패키지를 다시 설치할 수 있습니다. |
| [오래된 npx 실행 캐시](Showcase/macbook-air/02-npx.png) | 60일 넘게 변경이 없던 항목 11개 | 1.53 GB | 해당 도구를 다시 쓰면 다운로드가 필요할 수 있습니다. |
| [완료된 검증 작업의 임시 DB](Showcase/macbook-air/03-test-db.png) | 대용량 테스트 전용 DB 4개 | 1.08 GB | 운영 DB와 가장 최근의 시험 폴더는 유지했습니다. |
| [APFS 중복 저장 블록 최적화](Showcase/macbook-air/04-apfs.png) | 검증용 브라우저와 업데이트 캐시 파일 41개 | 0.92 GB | 기존 경로에서 따로 수정할 수 있습니다. 바뀐 블록은 공간을 다시 씁니다. |
| [과거 CI 로그 압축 보관](Showcase/macbook-air/05-logs.png) | 로그 934개를 ZIP 2개로 보관 | 0.30 GB | 모두 풀어 SHA-256을 대조했습니다. 필요할 때 압축을 풀어 읽습니다. |
| [격리된 uv 캐시](Showcase/macbook-air/06-uv.png) | 종료된 검증 환경 2곳 | 0.27 GB | 평소 쓰는 Python 개발 환경의 캐시는 유지했습니다. |

**항목 합계 6.27 GB와 순증가량 6.15 GB가 다른 이유**

로그는 압축 전후의 파일 할당량을 비교했고, 나머지는 각 작업 직전과 직후의 여유 공간 변화를 측정했습니다. 작업 사이에도 다른 앱이 디스크를 사용합니다. 전체 결과에는 처음과 마지막의 여유 공간 차이인 **6,152,003,584바이트**를 썼습니다. 다른 Mac의 예상 확보량은 사용 환경에 따라 달라집니다.

<details>
<summary>정리 직후 실제 앱 화면 보기 · 여유 공간 86.03 GB</summary>

![정리 직후 MacBook Air에서 캡처한 Disk Space 시작 화면. 전체 494.33 GB 중 사용 가능한 공간 86.03 GB, 사용률 82.6%](Showcase/macbook-air/07-app-after.png)

</details>

[실제 앱 화면 원본](Showcase/macbook-air/07-app-after.png) · [실측 보고서 PDF](Showcase/macbook-air/DiskSpace-report.pdf) · [여섯 항목의 상세 화면 모아 보기](Showcase/macbook-air/README.md)

## 시작하기

**미리보기 2는 영어로 시작합니다.** 오른쪽 위 설정에서 **Language → Korean**을 선택하면 아래 화면처럼 한국어로 사용할 수 있습니다.

**처음에는 ‘예시로 둘러보기’를 눌러 보세요.** 내 파일을 읽지 않고 앱 캐시, 자동 빌드 자료, 다운로드, 백업의 차이를 확인할 수 있습니다.

- **Apple Silicon**에서 [미리보기 ZIP과 체크섬](https://github.com/ComBba/MacFreeSpace/releases/tag/v0.1.0-preview.2)을 받을 수 있습니다. 압축을 풀면 `DiskSpace.app`이 나옵니다.
- **실제 디스크 검사**에는 [Python 3.14](https://www.python.org/downloads/macos/)의 macOS용 표준 설치본이 필요합니다. 앱은 `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3`를 사용합니다.
- 미리보기는 로컬 임시 서명만 적용했습니다. Apple Developer ID 서명과 공증 전이라 macOS가 실행을 차단할 수 있습니다. 이 경우 보안 설정을 유지하고 아래 방법으로 직접 빌드하세요.

<details>
<summary>소스에서 빌드하기</summary>

Xcode Command Line Tools와 Python 3.14가 설치된 Mac에서 실행하세요. 현재 Mac의 CPU용 앱을 임시 빌드 폴더에 만듭니다.

```sh
git clone https://github.com/ComBba/MacFreeSpace.git
cd MacFreeSpace
APP="$(sh Desktop/build.sh)" && open "$APP"
```

빌드와 검증 절차는 [Mac 앱 안내](Desktop/README.md)에 있습니다.

</details>

## 내 디스크 읽기

1. **내장 디스크 분석**을 선택합니다. 기본 검사에서는 사진·음악·문서·다운로드 등 개인 폴더를 제외합니다. 빠진 영역은 ‘부분 조사’에서 확인하세요.
2. **용도별 사용량**에서 큰 항목을 선택합니다. 오른쪽에 용도, 정리했을 때의 영향, 먼저 확인할 사항이 나옵니다. 예를 들어 캐시를 지우면 다음 실행 때 다시 다운로드해야 할 수 있습니다.
3. **나중에 검토**로 판단을 미뤄도 됩니다. 표시는 이번 보고서에만 남습니다. 검사를 실행하거나 항목을 표시해도 파일은 그대로입니다.

![앱 캐시에서 자동 빌드 자료, 다운로드, 백업으로 이동하며 위험 안내가 바뀌는 실제 앱 시연](Showcase/guided-review.gif)

[정지 화면으로 백업 보호 안내 보기](Showcase/protected-backups.png) · [다크 모드 보기](Showcase/dashboard-dark.png)

## 정리할 수 있는 범위

검사 화면 상단에서 **정리 도구**를 엽니다. 예시나 저장된 보고서를 보고 있다면 집 모양 버튼으로 시작 화면에 돌아오세요.

| 대상 | 앱에서 할 수 있는 일 | 복구와 주의점 |
| --- | --- | --- |
| 다운로드 사본 | 보관할 파일과 사본을 직접 고릅니다. 내용과 속성이 일치하면 확인한 사본 하나를 휴지통으로 옮깁니다. | Finder 휴지통에서 ‘되돌려 놓기’를 사용하세요. 앱은 휴지통을 비우지 않습니다. 즉시 확보량은 **0 B**입니다. |
| Disk Space 자체 테스트 빌드 | 같은 내용의 최신 실행 파일을 남기고 확인한 이전 사본 하나를 영구 삭제합니다. | 휴지통을 거치지 않습니다. 복구하려면 보존한 사본을 기존 위치로 복사하세요. |
| 오래된 로그·문서와 소스 | 선택한 로컬 폴더의 자료를 메모리에서 압축하고 풀어 절감 가능성을 추정합니다. | 원본을 유지합니다. 압축 예상량은 현재 여유 공간에 더하지 않습니다. |
| CI·캐시·Git 작업공간·Docker·백업 | 점유량과 위험을 확인합니다. | 사용 중인 작업, 재생성 비용, 복구 필요성을 확인하기 전에는 자동으로 지우지 않습니다. |

![휴지통에서 복원할 수 있는 다운로드 정리와 영구 삭제되는 개발자용 빌드 정리를 구별한 화면](Showcase/cleanup-tools.png)

다운로드 정리는 **다운로드 폴더 바로 아래의 512 MiB 이하** 일반 파일만 지원합니다. 지원 확장자는 `txt`, `md`, `log`, `csv`, `json`, `pdf`, `png`, `jpg`, `jpeg`, `zip`입니다. 중복 검사 결과는 집계로만 제공하므로 두 파일은 직접 선택해야 합니다. 다른 앱이 해당 경로를 사용하거나 동기화 중이면 그대로 두세요.

## 표시된 용량은 얼마나 돌려받을 수 있나요?

상단은 볼륨 전체의 여유 공간이고, 막대는 검사 범위에서 확인한 고유 공간입니다. **큰 막대가 곧 정리할 수 있는 용량을 뜻하지 않습니다.** APFS 공유 블록, 스냅숏과 다른 앱의 쓰기 때문에 처리한 파일 크기와 디스크 여유 공간의 변화가 다를 수 있습니다.

## 터미널에서 검사하기

```sh
python3 -B report.py "$HOME/Downloads" --duplicates
python3 -B report.py . --developer
python3 -B report.py "$HOME/Downloads" --archive documents
```

위 명령은 JSON 보고서를 출력합니다. 중복 대조와 압축 분석은 파일 본문을 읽으므로 동기화되지 않는 로컬 자료에 사용하세요. 저장한 결과는 앱에서 다시 열거나 `--compare`로 같은 폴더의 변화와 비교할 수 있습니다.

[개발 도구 진단](DEVELOPERS.md) · [압축과 복원 시험](BUNDLE.md) · [안전 설계](SAFETY.md) · [구현 현황과 한계](DEVELOPMENT.md) · [계획](PLAN.md) · [화면 재생성](Showcase/README.md)
