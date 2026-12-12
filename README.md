<p align="center">
  <img src="Showcase/app-icon.png" width="96" alt="Disk Space 앱 아이콘">
</p>

<h1 align="center">Disk Space</h1>

<p align="center">
  <strong>내 Mac에서 무엇이 공간을 쓰고 있고, 지우면 어떤 영향이 있을까요?</strong><br>
  용도별 사용량을 살펴보고, 남길 파일을 확인한 뒤 사본을 하나씩 정리하세요.
</p>

<p align="center">
  <a href="https://github.com/ComBba/Public/releases/tag/v0.1.0-preview.1">미리보기 다운로드</a> ·
  <a href="#시작하기">시작하기</a> ·
  <a href="#정리할-수-있는-범위">정리 범위</a> ·
  <a href="Desktop/README.md">개발자 안내</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Showcase/dashboard-dark.png">
  <img src="Showcase/dashboard-light.png" alt="디스크 전체 사용률, 용도별 공간과 선택한 범주의 정리 위험을 함께 보여 주는 macOS 대시보드" width="100%">
</picture>

**macOS 14 이상 · 한국어와 영어 · 로컬 실행**

화면의 용량은 예시입니다. 내 Mac의 수치는 직접 검사한 뒤 확인할 수 있습니다.

## 시작하기

**처음에는 ‘예시로 둘러보기’를 눌러 보세요.** 내 파일을 읽지 않고 앱 캐시, 자동 빌드 자료, 다운로드, 백업의 차이를 확인할 수 있습니다.

- **Apple Silicon**에서 [미리보기 ZIP과 체크섬](https://github.com/ComBba/Public/releases/tag/v0.1.0-preview.1)을 받을 수 있습니다. 압축을 풀면 `DiskSpace.app`이 나옵니다.
- **실제 디스크 검사**에는 [Python 3.14](https://www.python.org/downloads/macos/)의 macOS용 표준 설치본이 필요합니다. 앱은 `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3`를 사용합니다.
- 미리보기는 로컬 임시 서명만 적용했습니다. Apple Developer ID 서명과 공증 전이라 macOS가 실행을 차단할 수 있습니다. 이 경우 보안 설정을 유지하고 아래 방법으로 직접 빌드하세요.

<details>
<summary>소스에서 빌드하기</summary>

Xcode Command Line Tools와 Python 3.14가 설치된 Mac에서 실행하세요. 현재 Mac의 CPU용 앱을 임시 빌드 폴더에 만듭니다.

```sh
git clone https://github.com/ComBba/Public.git
cd Public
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
