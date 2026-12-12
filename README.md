# 주식 올인원 · 미장/국장 (Stock Mate)

미국·한국 주식을 한 화면에서 보는 **모바일 퍼스트 PWA**입니다.
`index.html` 한 파일(+ 아이콘·manifest·service worker)로 동작하고, 외부 라이브러리를 쓰지 않습니다.

- Pickle 미니앱: **주식 올인원 · 미장/국장** (앱 탭 목록에서 열기)
- GitHub Pages 배포 준비 완료 (아래 "배포하기" 참고)

## 탭 구성

| 탭 | 내용 |
| --- | --- |
| 💼 포트폴리오 | 국장(원)·미장(달러) 종목 추가/수정/삭제, 총 평가금액 **원화 통합** + 미국 자산 달러 별도, 투자원금, 평가손익·수익률, 수익률 게이지, 종목별 비중 도넛(SVG), 환율 적용, localStorage 자동 저장, JSON 내보내기/불러오기 |
| 🧮 계산기 | **물타기 계산기** — 보유 수량·평단가 + 추가 단가/수량(또는 추가 금액 모드) → 새 평단가, 총 수량, 총 투자금, 평단 변화율, **본전까지 필요한 상승률**, 목표가 기준 세후 순수익. 내 종목 1탭 불러오기. **실수령 계산기** — 국장 수수료·거래세, 미장 수수료·양도세(250만원 공제 후 22%, 연간 누적 반영) |
| 📈 시황 | USD/KRW 환율 **15분 자동 갱신**(open.er-api.com, 실패 시 저장값 유지·수동 입력), 코스피·코스닥·나스닥·S&P500 지수 보드(값 직접 입력 + 마지막 기록 시각), 관심종목 리스트 + 네이버금융·야후파이낸스·트레이딩뷰 원탭 차트 링크 |
| 📝 매매일지 | 매수/매도, 단가·수량, 목표가·손절가, 이유 메모, 태그(장투·스윙·배당·물타기) 기록 및 필터링, 날짜별 그룹 |

그 밖에 **상승/하락 색상 규칙 토글**(한국식 빨강↑·파랑↓ ↔ 미국식 초록↑·빨강↓)을 헤더에서 바로 바꿀 수 있습니다.
설정한 색상 규칙은 모든 탭에 적용됩니다.

## 데이터 기준 · 정직성

- **환율**: `https://open.er-api.com/v6/latest/USD` (무료, CORS 허용). 실제 브라우저에서 응답 `access-control-allow-origin: *` 확인 완료. 15분마다 갱신을 시도하고, 실패하면 마지막 값을 그대로 씁니다.
- **지수·종목 시세**: 무료 실시간 시세 API는 브라우저 CORS를 막아 두어(네이버금융 JSON API·야후 차트 API 모두 `fetch` 불가 확인) **직접 입력 + 마지막 기록 시각** 방식입니다. 실시간인 척하지 않습니다. 각 종목에는 실제 차트로 넘어가는 링크가 붙어 있습니다.
- 기본 지수 값은 2026-12-11 장 마감 기록입니다. 탭해서 새 값과 등락률을 넣으면 그 시각이 기록됩니다.
- Pickle 앱 안(미니앱 화면)에서는 외부 네트워크가 막혀 환율 자동 갱신이 되지 않을 수 있습니다. 그때는 "직접 입력"으로 환율을 넣으면 원화 환산이 바로 맞춰집니다.

## 저장

- 모든 입력은 브라우저 `localStorage`에 **항목 단위 키**로 저장됩니다: `sm.cfg`(색상 규칙·환율), `sm.pf.ids` + `sm.pf.<id>`, `sm.wl.*`, `sm.jr.*`, `sm.idx.<지수>`.
- 서버로 아무것도 보내지 않습니다. 기기를 바꾸면 JSON 내보내기 → 불러오기로 옮기면 됩니다.

## 배포하기 (GitHub Pages)

저장소만 만들면 바로 올릴 수 있게 준비해 두었습니다.

```bash
cd stock-site
git init -b main
git add .
git commit -m "feat: 주식 올인원 · 미장/국장 PWA"
git remote add origin https://github.com/gustn0508-dev/stock-mate.git
git push -u origin main
```

1. GitHub 저장소 **`stock-mate`** 를 만듭니다(빈 저장소).
2. 위 명령으로 푸시합니다.
3. 저장소 → Settings → Pages → Source 를 **GitHub Actions** 로 지정하면 `.github/workflows/pages.yml` 이 자동 배포합니다.
   (Actions 없이 **Deploy from a branch: main / (root)** 로 해도 됩니다. 사이트는 저장소 루트의 `index.html` 을 그대로 씁니다.)
4. 주소: `https://gustn0508-dev.github.io/stock-mate/`
5. iPhone Safari 로 열고 **공유 → 홈 화면에 추가** 하면 주소창 없는 앱처럼 실행됩니다(아이콘·테마 색 적용).

> `manifest.webmanifest` 의 `start_url`·`scope` 는 `./` 상대 경로라서 어떤 하위 경로에 올려도 그대로 동작합니다.

## 파일

```
stock-site/
├─ index.html              # 앱 전체 (CSS·JS 인라인)
├─ manifest.webmanifest    # PWA 매니페스트 (standalone, #0b1018)
├─ sw.js                   # 서비스 워커 (문서 network-first, assets SWR)
├─ assets/
│  ├─ icon-192.png
│  ├─ icon-512.png
│  └─ apple-touch-icon.png # 180×180 RGB
├─ .nojekyll
└─ .github/workflows/pages.yml
```

아이콘 원본 스크립트: `../work-stock/make_icons.py` · 미리보기: `../downloads/stock-pwa-icon-preview.png`

## 디자인 메모

- 다크 핀테크: 배경 `#0b1018`, 카드 `#121a2b`, 에메랄드 `#12d9a4`, 숫자는 JetBrains Mono 계열 tabular.
- 상승/하락 색은 CSS 변수 `--up` / `--dn` 하나만 바꾸면 전체에 적용(`body[data-cc="us"]`).
- 모바일 퍼스트(최대 520px 셸), 하단 4탭 고정 바, iOS safe-area(`env(safe-area-inset-*)`) 대응, 가로 스크롤 없음.
