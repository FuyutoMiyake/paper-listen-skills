# オプション　Cloudflare Access で自分だけが読める環境を作る

通常の利用には不要です。ここで作る配信環境は、利用者自身のアカウントに属します。ローカルの原稿・PDF・音声は GitHub に置きません。クラウドに配置する HTML には原文 PDF、音声、メモが含まれます。外部保存の許可と利用条件を確認した公開可能な資料だけを使います。機密資料、職員・患者の情報は扱いません。権限を確認できなければローカルで止めてください。

## 1. 空のサイトを用意する

Node.js 22.19 以降と npm を用意します。SET はこのファイルのあるディレクトリ、LIB は作成済みのライブラリです。NAME は既存の Worker と重ならない自分専用の新しい名前にしてください。更新時も同じ名前を使います。コマンド例は macOS / Linux 用です。

```sh
LIB="$HOME/PaperListen"
NAME="my-listener-choose-a-unique-name"
STAGE="$(mktemp -d)/empty"
uv run --python 3.12 "$SET/scripts/cloud.py" "$STAGE" --name "$NAME" --root "$LIB"
cd "$STAGE"
npm install
npx wrangler deploy --dry-run
```

この段階では文献を一切含みません。アカウントの所有者本人がブラウザでログインします。チャットに秘密情報を貼らないでください。既存のサイトを上書きしないよう、ログイン先・Worker 名と空の一覧だけが対象であることを確認します。本人がデプロイを希望している場合だけ進めます。

```sh
npx wrangler login
npx wrangler whoami
npx wrangler deploy
```

設定前の Worker は 403 を返します。公開の静的ホスティングにフォールバックしません。

## 2. Google ログインと本人限定の許可

1. [Google を ID プロバイダーに登録](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/google/)し、[Workers の本番 URL を Access で保護](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/)します。サブパスも含めホスト全体を対象にします。別ドメインの経路は追加しません。
2. Access アプリは Allow で本人のメールアドレスを1つだけ許可します。Google だけをログイン方法に指定し、他の Allow や Bypass、メールのワンタイム PIN は使いません。変更時は既存の組織全体の設定を変更しないでください。
3. Access のチームドメイン（https:// から始まり末尾のスラッシュなし）、対象アプリの AUD、本人のメールアドレスを次の順に、ローカルの対話入力で Worker のシークレットとして登録します。秘密鍵や Google のパスワードは入力しません。

```sh
npx wrangler secret put ACCESS_ISSUER
npx wrangler secret put ACCESS_AUD
npx wrangler secret put OWNER_EMAIL
```

4. 未ログインの新しいブラウザでは Access のログイン画面になり、本人でサインインすると空の一覧が開くことを確認します。認証なしで本文や一覧が返る、許可した本人も開けない、設定内容を確認できない場合は、教材を配置せず止めます。

## 3. 選択した教材のみを反映

新しい空の作業先に、**配信を継続する全 ID** を --approved-id で一つずつ指定します。省略した教材は次の配信一覧から外れます。以前のバージョンやバックアップの消去を保証する操作ではありません。下の example は自分の登録済み ID に置き換えます。本人の明示的な承諾なしに送信しないでください。

```sh
NEXT="$(mktemp -d)/selected"
uv run --python 3.12 "$SET/scripts/cloud.py" "$NEXT" --name "$NAME" --root "$LIB" --approved-id example
cd "$NEXT"
npm install
npx wrangler deploy --dry-run
npx wrangler whoami
```

対象アカウント、名前、ID 一覧を確認します。許可した場合だけ `npx wrangler deploy` を実行します。未ログインで一覧、記事、分割ファイルの直接 URL にアクセスして教材が返らないこと、本人のログイン後に一覧、本文、音声を開けることを確かめます。配信先は本人にのみ知らせます。作業先は原文と同等に扱い、不要になったステージだけを削除します。

- [署名・発行元・対象アプリを検証](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/)した上でメールアドレスを照合します。[run_worker_first](https://developers.cloudflare.com/workers/static-assets/binding/) を有効にし、プレビュー URL は無効にします。シークレットが不足するとアクセスを拒否します。
- cloud.py は都度新しい静的ファイルを用意します。一つの HTML を最大 40 個の 12 MiB 以下のファイルに分割し、本人のリクエスト時だけ順番に返します。大きな論文は端末メモリやプランの上限に注意してください。問題がある場合はローカルで利用してください。
- 開発者向けのローカル検証には、ダウンロードしたリポジトリのルートで `node tests/worker.mjs /path/to/dry/index.js` を実行します。入力はステージ側で `npx wrangler deploy --dry-run --outdir /path/to/dry` を実行して作ります。
