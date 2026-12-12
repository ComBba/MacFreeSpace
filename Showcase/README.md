# 공개용 앱 이미지

모든 화면은 `Desktop/example.json`의 공개 예시를 실제 macOS 앱으로 렌더링한 결과입니다. 개인 파일, 실제 검사 결과, 확보 용량의 실측치는 포함하지 않습니다. 화면 안에서도 예시 데이터임을 표시합니다.

| 파일 | 용도 |
| --- | --- |
| `app-icon.png` | 앱에서 사용하는 512 × 512 아이콘 |
| `dashboard-light.png` | 앱 캐시의 용도와 정리 위험을 보여주는 라이트 화면 |
| `dashboard-dark.png` | 백업 보호 안내를 보여주는 다크 화면 |
| `protected-backups.png` | 백업 보호 안내를 보여주는 라이트 화면 |
| `cleanup-tools.png` | 휴지통 이동과 영구 삭제의 차이를 설명하는 정리 도구 화면 |
| `guided-review.gif` | 앱 캐시, 자동 빌드 자료, 다운로드, 백업의 실제 화면을 순서대로 보여주는 반복 GIF |

## 다시 생성하기

macOS에서 앱을 빌드한 뒤 출력된 `.app` 경로를 전달합니다. Xcode Command Line Tools에 포함된 Swift와 macOS 기본 프레임워크를 사용합니다.

```sh
sh Desktop/build.sh
swift Showcase/generate.swift /path/to/DiskSpace.app
```

스크립트는 실제 앱의 `--fixture`와 `--render`를 호출합니다. GIF는 렌더링한 네 화면을 가공 없이 3.2초씩 표시하며 반복합니다. 결과 이미지는 이 폴더의 기존 생성물을 교체합니다. 임시 렌더링 파일은 실행 종료 시 정리합니다.
