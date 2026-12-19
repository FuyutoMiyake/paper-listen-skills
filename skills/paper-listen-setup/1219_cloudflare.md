# Optional private hosting with Cloudflare Access

Local reading works without a cloud account. Hosting sends the complete selected readers, including PDF, notes and narration, to Cloudflare. Check permissions first. Keep private files and credentials out of Git. Use Node.js 22.19 or later, npm and a unique Worker name in your own account.

## Start with an empty Worker

Run these commands in one shell from the full repository root. For installed skills set SET to the installed paper-listen-setup directory instead. Keep the generated staging directories private.

```sh
SET="$PWD/skills/paper-listen-setup"
LIB="$HOME/PaperListen"
NAME="my-listener-choose-a-unique-name"
STAGE="$(mktemp -d)/empty"
uv run --python 3.12 "$SET/scripts/cloud.py" "$STAGE" --name "$NAME" --root "$LIB"
cd "$STAGE"
npm install
npx wrangler deploy --dry-run
npx wrangler login
npx wrangler whoami
```

Confirm the account and name, then run `npx wrangler deploy` for the empty Worker. It denies access until configured.

## Restrict access before adding material

1. [Configure Google as the identity provider](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/google/) and [protect the entire workers.dev hostname](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/) with Access. Do not add other routes.
2. Use a single Allow policy for your own email and require Google sign-in. Avoid bypass rules, other providers and one-time PINs for this app. Do not change organization-wide settings for this purpose.
3. Enter the team URL (HTTPS, no trailing slash), application audience tag and owner email at the local prompts. Never paste credentials into chat.

```sh
npx wrangler secret put ACCESS_ISSUER
npx wrangler secret put ACCESS_AUD
npx wrangler secret put OWNER_EMAIL
```

4. Verify that signed-out requests reach Access and the owner sees the empty shelf. Stop before uploading any material if either check fails.

## Stage a complete selection

Repeat --approved-id for **every** reader to keep. Omitting an ID excludes it from the next build and does not guarantee deletion from older versions or backups. Staging checks reader hashes, not publishing rights.

```sh
NEXT="$(mktemp -d)/selected"
uv run --python 3.12 "$SET/scripts/cloud.py" "$NEXT" --name "$NAME" --root "$LIB" --approved-id my-paper
cd "$NEXT"
npm install
npx wrangler deploy --dry-run
npx wrangler whoami
```

Review the destination and selected IDs. Only with authorization, run `npx wrangler deploy`. Confirm that signed-out requests cannot read the library, papers or asset chunks. Test reading and playback after owner sign-in.

The Worker [validates the Access token](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) and checks the email. It uses [Worker-first routing](https://developers.cloudflare.com/workers/static-assets/binding/) with preview URLs disabled. Readers are split into at most 40 chunks of 12 MiB each. Use local reading if a device or account limit prevents loading. To check denial locally, bundle the staged project with `npx wrangler deploy --dry-run --outdir /path/to/dry`, then run `node tests/worker.mjs /path/to/dry/index.js` from the repository root.
