# 西葛西ゴルフ帖（地域インドアゴルフメディア）

運営店舗「西葛西インドアゴルフ」（https://nishikasaiindoorgolf.com/）への集客を目的とした地域メディア。運営者であることは常に開示する（景品表示法のステマ規制）。

- 編集チームの手順：`editorial/TEAM.md`
- 執筆ルール：`editorial/STYLE_GUIDE.md`
- ネタ帳：`editorial/backlog.md`
- 記事：`content/articles/*.md`／施設データ：`data/facilities.json`
- ビルド：`python3 build.py`（要 `pip install markdown`）→ `dist/`
- 採点基準：`editorial/REVIEW_RUBRIC.md`
- 公開条件（別AIの採点80点以上など）を満たした記事だけを main にプッシュして公開する。満たさない記事は `draft: true` で残し、`editorial/log.md` に【要確認】と書く
