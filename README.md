# 🎮 오이·뮤즈 네온 벙커

한 손 방치형 2인 콤비 디펜스 — 왼쪽 **네온 벙커**를 지키는 근접 탱커 **오이**와 원거리 딜러 **뮤즈**가 오른쪽에서 몰려오는 적을 자동으로 막아냅니다.

- 100% 한글 UI · 모바일 390×844 세로 한 손 플레이
- 16비트 네온 사이버펑크 도트 아트 (모든 스프라이트는 `tools/build_sprites.py`가 픽셀 단위로 생성)
- 스킬 3종: 🥒 오이 절임 폭탄 / ✨ 뮤즈 프롬프트 빔 / 👑 건엽 방장 명령
- 웨이브마다 새 적: 버그짱구 · 스팸봇 · 피싱상어 · 렉괴물 · 먹통대왕(보스)
- 방치 보상(localStorage) · Web Audio 칩튠 BGM·효과음(음성 없음)

## 실행
정적 파일만 있으면 됩니다. `index.html`을 열거나 GitHub Pages 주소로 접속하세요.

## 구조
```
index.html            화면 골격
css/style.css         네온 UI
js/sprites-data.js    픽셀 아트 데이터(생성물)
js/audio.js           Web Audio 칩튠 BGM + 효과음
js/game.js            전투·웨이브·스킬·강화·저장
tools/build_sprites.py  스프라이트 생성기
```
