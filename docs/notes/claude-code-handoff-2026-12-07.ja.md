# 2026-12-07 のハンドオフ

[English](claude-code-handoff-2026-12-07.md) · [計画書](plan.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

2026-12-07 に保守者の依頼で、コミット `8bef205` の時点で、クラウドの作業環境の Claude Opus 5.5 のセッションが書きました。kirimasim シリーズの公開リポジトリのレビューを受けたもので、保守者はおすすめの方針を選び（「おすすめで」）、変更のプッシュを依頼しました。[CLAUDE.md](../../CLAUDE.ja.md) がこのノートより優先します。

## このセッションが変えたこと

- README に kirimasim シリーズの表を足しました。シリーズのすべてのリポジトリと、kirimasim の[一緒に動かした版](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.ja.md)へリンクします。
- 未実施：リポジトリにはまだ topics がありません。このセッションはリポジトリの設定を変えられなかったので、保守者がリポジトリのページで付けます。
- このノートを足し、[文書の案内](../README.ja.md)からリンクしました。`tools/check_docs.py` と `tools/check_hygiene.py` を実行しました。コードは変えていないので、テストは実行していません。

## 残っていること

- F1：[計画書](plan.ja.md)の M1 でリリース 0.1.0 を出すとき、kirimasim と同じように `CHANGELOG.md` とその日本語版を始めます。リリースそのものは保守者が決めます。
- F2：kirimasim-fmi が kirimasim-ams の作る FMU を初めて動かしたら（その M5 から）、使った版を添えて kirimasim の互換表に行を足すか、足すよう依頼します。
