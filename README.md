# Paper Listen Skills

英語の論文を、原文のレイアウトを見ながら一文ずつ聴ける教材に変えます。Codex と Claude Code で使える、個人のライブラリを作るためのスキル2つをまとめました。

**[ZIP をダウンロード](https://github.com/FuyutoMiyake/paper-listen-skills/archive/refs/heads/main.zip)** · [初期設定](skills/paper-listen-setup/SKILL.md) · [論文の追加](skills/paper-listen/SKILL.md) · [本人限定のWeb配信](skills/paper-listen-setup/1219_cloudflare.md)

| 論文を探す | 原文を見ながら聴く |
| :--- | :--- |
| [![論文一覧。デモ用のJIF、検索、分野別のタグ、再生時間、お気に入りを表示](docs/images/library.png)](docs/images/library.png) | [![再生中の一文を黄色で示し、右側に英文の構造と語句の意味を表示](docs/images/reader.png)](docs/images/reader.png) |

開発者のWeb版に架空の教材を表示した例です。各誌の JIF（Journal Impact Factor）は画面説明用の架空の値で、数値の横に「Demo」と表示しています。画像をクリックすると拡大できます。配布版では日本語の操作画面とシンプルな論文一覧を使い、JIF は表示しません。

| スキル | できること |
| --- | --- |
| paper-listen-setup | 動作環境を調べて空のライブラリを作ります。Cloudflare Access による非公開配信も選べます。 |
| paper-listen | PDF を解析し、英文解説と音声を作成してライブラリに追加します。しおり、検索、タグ、お気に入り、再生速度、繰り返し再生に対応します。 |

一覧の検索は、読み込み済みの論文名とタグをブラウザ内で絞り込みます。検索語を外部に送信せず、HTML として扱わず、検索履歴にも保存しません。入力上限は半角英数字や一般的な日本語で256文字です。[検索機能の5つのルール](skills/paper-listen/SKILL.md#library-search)

## まず試す

macOS の Chrome で動作確認しています。ローカルで使う場合は Cloudflare の契約や音声 API キーは不要です。配布物に論文、音声、モデルの重みは含みません。

1. ZIP を展開して、フォルダを Codex または Claude Code で開きます。
2. 次の文章を貼り付けます。最初はテスト用の短い英文だけを使います。

> このフォルダの README と install.py を確認し、使っているエージェントに合う2つのスキルをインストールしてください。既存のスキルは上書きしないでください。必要な環境を確認して、空のローカル版 Paper Listen を作り、tests/smoke.py --audio で音声まで検証してください。クラウドへの配置は不要です。

3. 新しいセッションを開いて、自分が利用できる英語 PDF を添付します。

> Paper Listen でこの PDF を追加してください。段組みと読み順を確認し、Kokoro の英語音声と一文ごとの構文・語句解説を付けて、再生できるところまで確認してください。

既定の一覧は `~/PaperListen/index.html` です。ブラウザで開き、読みたい論文を選びます。原文中の文を押すとその位置から再生されます。Space で一時停止、B でしおりを切り替えます。

## コマンドでセットアップする場合

必要なものは [uv](https://docs.astral.sh/uv/)、Google Chrome または Playwright Chromium、curl、ffmpeg または lame です。Mac で Homebrew を使う場合は `brew install uv ffmpeg` で準備できます。初回に Python 3.12 と依存パッケージ、Kokoro の公開モデルを取得します。

展開したフォルダで、使用する方のコマンドを1つ実行します。

```sh
# Codex
uv run --python 3.12 install.py codex

# Claude Code
uv run --python 3.12 install.py claude
```

[Codex](https://developers.openai.com/codex/skills/) は `~/.agents/skills`、[Claude Code](https://code.claude.com/docs/en/skills) は `~/.claude/skills` にコピーします。同名のスキルがある場合は停止します。更新時は古い2フォルダをスキル検索範囲外に退避してから、新しい版を入れてください。

```sh
# Chrome がない場合のみ
uv run --python 3.12 --with playwright==1.58.0 python -m playwright install chromium

# 空のライブラリを作成
uv run --python 3.12 skills/paper-listen-setup/scripts/setup.py

# 一時環境で PDF 生成、抽出、音声、登録・更新、再生、配信用ファイルの選別を検証
uv run --python 3.12 --script tests/smoke.py --audio
```

テスト用の英文と解説は架空のものです。音声生成を省くには最後の --audio を外します。手元の原稿を利用せず、一時ライブラリはテスト後に破棄します。テストはエージェントによる解説の内容や Cloudflare 上の実配信までは確認しません。

## どこで何を処理するか

PC内で教材を作り、そのままブラウザで読めます。別の端末からも読む場合は、選んだ教材だけを Cloudflare に配置できます。

![配布版のネットワーク構成図。作成用PCからの教材の配置と、閲覧端末からCloudflare Accessを経由する認証付きの閲覧経路](docs/images/network.png)

[編集用の原図（draw.io）](docs/images/network.drawio) · [高解像度PNG](docs/images/network.drawio.png)

- PDF の文字座標を PDF.js で抽出し、エージェントが読み順を確認して文ごとの解説を書きます。スキャン画像、表、数式、段組みでは修正が必要なことがあります。入力は 64 MiB 以下の信頼できるテキスト PDF を対象にしています。
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) の [ONNX 版](https://github.com/thewh1teagle/kokoro-onnx) を使い、米国英語の af_heart で音声をローカル生成します。モデルは初回取得後にハッシュを照合し、端末にキャッシュします。端末の英語音声も選べます。
- 完成した教材は一論文につき一つの HTML です。原文 PDF、音声、解説をすべて内包します。ブラウザで任意の PDF を取り込む画面はありません。しおりはブラウザごとに残り、サイトデータの削除で失われることがあります。
- **原文や生成物を GitHub に入れないでください。** ライブラリは Git の外に作ります。生成 HTML を渡すと元の PDF も渡ります。オンラインのエージェントには本文が送られることがあります。患者情報、院内資料、未公開の機密情報は入力しないでください。所属先や出版社の利用条件を確認してください。
- 端末をまたいで読む場合のみ、[Cloudflare 設定手順](skills/paper-listen-setup/1219_cloudflare.md)を使えます。既定ではアップロードしません。本人認証があっても第三者の著作物を配信する権利は別途確認が必要です。

## 同梱ライブラリ

PDF.js、wink-nlp、wink-eng-lite-web-model、WordNet の[ライセンスと表示事項](skills/paper-listen/assets/licenses)を同梱しています。Node.js と npm のある環境で `python3 tools/rebuild.py` を実行すると、公開パッケージから表示用ライブラリと圧縮辞書を再作成できます。Kokoro 本体の重みや学習データは同梱しません。

## ライセンス

自作のコードとスキルの説明は [MIT License](LICENSE) で公開しています。配布時は著作権表示と許諾文を残してください。第三者のライブラリと辞書にはそれぞれの利用条件が適用されます。このリポジトリのライセンスは、利用者が取り込む論文や外部モデルには及びません。
