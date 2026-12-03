# 재빌드

## 준비물
- Python 3.10 이상, Pillow, NumPy
- xdelta3 (`PATH`에 있어야 `tools/release.sh`가 동작)
- 나눔스퀘어네오 글꼴 5종 → `fonts/`
- 일본판 PCSG00167(앱 1.00)의 **복호화된** 원본 7개 → `orig/`
  - `common.lnk`, `message.lnk`, `patch_02_catalog.lnk`, `patch_02_title_update.lnk`, `rtm_common.lnk`, `sprite_common.lnk`, `sprite_ingame.lnk`
  - 같은 폴더의 파일 이름표 `message.bin`, `patch_02_catalog.bin`, `patch_02_title_update.bin`도 넣습니다(언어 블록 짝짓기에 사용).
  - 1.01 업데이트의 복호화된 `patch_cross_play.lnk`·`patch_cross_play.bin`이 있으면 함께 넣습니다(없으면 그 파일만 건너뜀).
  - MD5는 README 표와 같아야 합니다.

## 순서

```powershell
python tools/extract.py      # work/all.json (번호→일본어 원문) 생성, 8,055개
python tools/build.py        # work/build/PCSG00167/*.lnk 생성, "untranslated JP strings: 0"
bash tools/release.sh v1.2.1   # work/dist/xdelta/*.xdelta, work/dist/DOA5Plus_Vita_KO_v1.2.1.zip (bat 포함)
```

결과 `.lnk` 8개는 README 표의 결과 SHA-256과 같아야 합니다(같은 파이썬·Pillow 버전 기준).

## 검수 도구
- `tools/measure.py <출력.txt>`: 모든 그림 글자에 대해 원본과 한글의 글자 몸통 박스를 비교합니다(±1px 넘는 항목에 X).
- `tools/emu.py`, `tools/pad.py`, `tools/mem.py`, `tools/go.py`, `tools/slow.py`, `tools/grab.py`: Vita3K를 백그라운드로 띄우고 패드 입력을 메모리에 넣어 조작·캡처하는 검수용 스크립트입니다.
  - `tools/vita3k_patch/PCSG00167.txt`를 Vita3K의 `patch/` 폴더에 넣으면 `sceCtrlPeekBufferPositive`에 입력 주입 훅이 걸립니다(1.00용 `PCSG00167.txt`, 1.01용 `PCSG00167_101.txt` 중 설치한 버전에 맞는 것을 `PCSG00167.txt` 이름으로). 검수용이며 배포 파일에는 들어가지 않습니다.
  - GPU Vulkan 화면 생성이 실패하는 환경에서는 `V3K_ICD` 환경 변수에 Chrome의 `vk_swiftshader_icd.json` 경로를 넣으면 소프트웨어 Vulkan으로 실행됩니다(매우 느림).
