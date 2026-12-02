# 데드 오어 얼라이브 5 플러스 (PS Vita) 한글패치

PS Vita 일본판 **DEAD OR ALIVE 5 PLUS(デッド オア アライブ 5 プラス, PCSG00167)**용 비공식 한국어 패치입니다. 다음 항목을 한국어로 바꿨습니다.

- **게임 문자열:** 메뉴·도움말·튜토리얼·커맨드 트레이닝·콤보 챌린지·스토리 대사(자막)·칭호·기술명·온라인 문구 등 일본어 문자열 7,292개 전체
- **영어로만 된 문자열:** 메뉴·스테이지명·BGM 곡명·기술명·칭호 등 677개
- **게임 글꼴:** 4종에 KS X 1001 한글 2,350자 (원본 글꼴의 쓰이지 않는 한자 칸 재사용)
- **그림 글자:** 약 700장
  - 메인 메뉴·하위 메뉴 제목, 캐릭터 이름, 난이도, 일시정지·결과 메뉴
  - 대전 연출(준비·파이트·그레이트·더블 K.O.·타임 업·승자 등)과 기술 판정 문구(카운터 스트라이크·크리티컬 스턴 등)
  - 칭호 화면, 로딩·저장 표시, 파워 블로 안내 띠, 스토리 뉴스 자막 띠
- **타이틀 로고:** 원래 로고는 그대로 두고 아래에 작게 「데드 오어 얼라이브 5 플러스」를 넣었습니다.
- **메뉴 언어:** 일본어판 '메뉴 언어'의 일본어 항목을 한국어로 바꿨습니다(음성은 일본어).

현재 배포판은 **v1.0 (2026-12-02)**입니다.

[패치 다운로드](https://github.com/snake759494/doa5-plus-vita-korean-patch/releases/latest) · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

![타이틀](docs/images/01_title.png)

릴리즈에 첨부한 파일은 **DOA5Plus_Vita_KO_v1.0.zip** 하나입니다. 안에 게임 파일 7개에 각각 적용하는 xdelta 7개와 한 번에 적용하는 **한글패치_적용.bat**이 들어 있습니다.

저장소에는 제작 소스와 한국어 번역만 공개합니다. 다음 파일은 넣지 않았습니다.
- 원본 게임과 패치를 적용한 게임 파일
- 게임에서 추출한 파일
- 일본어 원문
- 글꼴 파일과 외부 실행 파일

GitHub가 자동으로 만드는 Source code ZIP/TAR는 저장소 소스를 압축한 것이며, 게임 파일이 아닙니다.

## 게임 소개 및 대상 버전

『데드 오어 얼라이브 5 플러스』는 코에이테크모게임스(Team NINJA)가 2013년 3월 20일 일본에서 발매한 PS Vita용 3D 대전 격투 게임입니다. PS3·Xbox 360판 『DEAD OR ALIVE 5』를 휴대용으로 옮기면서, 터치 조작으로 싸우는 「터치 배틀」, 커맨드 연습을 돕는 「트레이닝 플러스」, PS3판과의 크로스 플레이를 더했습니다. 스토리 모드에서는 카스미·하야테·헬레나 등 시리즈 캐릭터의 이야기를 시점을 바꿔 가며 따라갑니다.

이 패치는 **일본판 PCSG00167 (앱 버전 1.00)**에만 적용됩니다. 파일 이름보다 아래 표의 크기와 해시가 맞는지가 중요합니다.

## 적용할 원본

`ux0:app/PCSG00167/` 아래의 **복호화된** `.lnk` 파일 7개가 대상입니다.

| 파일 | 원본 크기(B) | 원본 MD5 | 원본 SHA-256 | 결과 크기(B) | 결과 SHA-256 |
| --- | --- | --- | --- | --- | --- |
| `common.lnk` | 88,451,072 | `c7831a11d11a618b0d23005989263be1` | `a1671e88c1dd5ffd…` | 88,451,072 | `52bb56862df41425…` |
| `message.lnk` | 7,770,112 | `ede2a6ad775b2c0a032824e542532087` | `ace6f132dadd0514…` | 7,737,344 | `4cff6f63c04eca9a…` |
| `patch_02_catalog.lnk` | 2,727,936 | `c3a9eb9fa75f02d3119417d57fd95853` | `be91a909bf281983…` | 2,707,456 | `836a583348c563f0…` |
| `patch_02_title_update.lnk` | 622,592 | `0f363645bd20319697f91764494aba1a` | `6ae34e3e9d8cd7fe…` | 624,640 | `bd7efff6b772434f…` |
| `rtm_common.lnk` | 6,490,112 | `1cdbd9488eb4cca0de49fa064257c7e5` | `6956bad0ec7c135f…` | 6,490,112 | `3c5999738f824aec…` |
| `sprite_common.lnk` | 104,255,488 | `e1a1af99af9b7aae182a5af29dc89afd` | `a4c0a6642c7c3b8b…` | 104,255,488 | `aa68ae040b698ce7…` |
| `sprite_ingame.lnk` | 25,772,032 | `f80e7a73bdcc7af04cf2e9212603a913` | `84b379fd581422f1…` | 25,772,032 | `6ea2b8eaa4988d8a…` |

전체 해시는 [release_manifest.json](release_manifest.json)에 있습니다. 원본 게임 파일은 사용자가 직접 준비해야 합니다.

## 패치 적용 방법

### 1. 복호화된 원본 파일 준비

- **Vita3K:** 게임을 설치하면 `ux0/app/PCSG00167/`에 복호화된 파일이 생깁니다. 이 파일을 그대로 쓰면 됩니다.
- **실기:** NoNpDrm 등으로 설치한 게임 폴더의 파일은 암호화되어 있습니다. psvpfsparser 등으로 복호화한 `.lnk`를 준비하세요.

MD5가 위 표와 같은지 확인합니다.

```powershell
Get-FileHash -Algorithm MD5 .\message.lnk
```

다르면 적용을 중단하세요.

### 2. xdelta 적용

**한 번에 적용 (Windows):**
1. 릴리즈에서 `DOA5Plus_Vita_KO_v1.0.zip`을 받아 압축을 풉니다.
2. 같은 폴더에 `xdelta3.exe`(또는 `xdelta.exe`)와 복호화된 원본 `.lnk` 7개를 넣습니다.
3. `한글패치_적용.bat`을 실행합니다. 원본 MD5를 하나씩 확인한 뒤 `rePatch\PCSG00167\` 폴더에 패치된 7개 파일을 만듭니다. MD5가 다르거나 파일이 없으면 멈추고, 원본은 건드리지 않습니다.

**파일별로 직접 적용:**

1. 릴리즈에서 `DOA5Plus_Vita_KO_v1.0.zip`을 받아 압축을 풉니다.
2. xdelta UI의 **Apply Patch**에서 Patch = `message_KR.xdelta`, Source File = 원본 `message.lnk`, Output File = 새 이름(예: `message_new.lnk`)으로 적용합니다.
3. 나머지 6개 파일도 같은 방법으로 적용합니다.

xdelta는 호환성을 위해 압축·2차 압축·파일 경로 헤더 없이 만들었습니다. xdelta 자체는 [공식 프로젝트](https://github.com/jmacd/xdelta)를 참고하세요.

명령줄로는 다음과 같이 합니다.

```powershell
foreach ($f in 'common','message','patch_02_catalog','patch_02_title_update','rtm_common','sprite_common','sprite_ingame') {
  .\xdelta3.exe -d -s ".\$f.lnk" ".\${f}_KR.xdelta" ".\out\$f.lnk"
}
```

### 3. 게임에 넣기

- **Vita3K:** 만들어진 7개 파일로 `ux0/app/PCSG00167/`의 같은 이름 파일을 덮어씁니다(원본은 따로 보관).
- **실기:** rePatch 플러그인을 설치하고, 7개 파일을 `ux0:rePatch/PCSG00167/`에 넣습니다.

### 4. 언어 설정

게임 실행 → 옵션 → 언어 설정 → 메뉴 언어를 **한국어/일본어 음성**(원래 '일본어' 자리)으로 고릅니다. 본체 언어가 일본어면 처음부터 이 항목입니다. 스토리 자막은 옵션의 '자막'을 켜야 나옵니다.

## 스크린샷

| | |
| --- | --- |
| ![타이틀](docs/images/01_title.png) | ![메인 메뉴](docs/images/02_main_menu.png) |
| ![파이팅 메뉴](docs/images/03_fighting.png) | ![타임 어택 코스](docs/images/04_time_attack.png) |
| ![스토리 메뉴](docs/images/07_story.png) | ![타임 차트](docs/images/08_timechart.png) |

![대전 연출](docs/images/09_hud_big.png)
![기술 판정 문구](docs/images/10_hud_moves.png)
![안내 띠·라벨](docs/images/11_labels.png)

## 한글화 범위

- **게임 문자열(`message.lnk`, `patch_02_*.lnk`):** 일본어 문자열 7,292개 전체와 영어로만 된 문자열 677개
- **글꼴(`common.lnk`):** 게임 글꼴 4종에 한글 2,350자
- **그림 글자(`sprite_common.lnk`, `sprite_ingame.lnk`, `rtm_common.lnk`, `common.lnk`, `patch_02_catalog.lnk`):** 위 목록 참고
- **원문 유지:** 음성, 3D 배경 속 소품 글씨, 브랜드 로고(TECMO·Team NINJA·PlayStation 등), 'K.O.' 표기, 메인 메뉴 엠블럼의 'DEAD OR ALIVE 5' 로고, 온라인 국가 코드(PRI·AZE 등 3글자), 영어·프랑스어 등 다른 메뉴 언어

## 알려진 한계

- 실행 파일(eboot)은 고치지 않았습니다. 일본어판 글꼴 크기를 바꾸면 게임이 글자를 그리지 못해, 쓰이지 않는 한자 칸에 한글을 넣었습니다.
- Vita3K에서 치트(입력 주입)로 직접 조작하며 다음을 확인했습니다.
  - 타이틀, 메인 메뉴와 하위 메뉴, 옵션 전체, 칭호, 콤보 챌린지, 커맨드 리스트
  - 아케이드·서바이벌·타임 어택 대전(HUD·판정 문구·결과·랭킹), 스토리 1장(동영상 자막·대전)
- 스토리 2장 이후와 온라인 대전은 화면으로 확인하지 못했습니다(문자열은 모두 번역되어 있습니다).
- 실기 Vita에서는 확인하지 못했습니다. 문제가 있으면 이슈로 알려 주세요.
