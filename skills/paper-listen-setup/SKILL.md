---
name: paper-listen-setup
description: "Set up Paper Listen from scratch on a new computer, check the local PDF and Kokoro pipeline, or configure optional private hosting with Cloudflare Access. For routine paper additions use paper-listen."
---

# Paper Listen setup

Default to a local library. The sibling paper-listen folder contains the reader. Resolve both skill directories from the actual installation, even if the user is working elsewhere. Never link to the author's instance or use an existing cloud account by inference.

## Local setup

1. Check for uv, Chrome or Playwright Chromium, curl, and either ffmpeg or lame. Use the user's package manager for missing prerequisites with permission. If Chrome is absent, use `uv run --python 3.12 --with playwright==1.58.0 python -m playwright install chromium`. Voice files are fetched on the first Kokoro run and checked by SHA-256. Do not install a system service.
2. Set SET to the directory containing this file, SK to its installed sibling paper-listen (or the app directory at the repository root in a checkout), and LIB to an empty private directory outside Git, default "$HOME/PaperListen". Keep generated content off shared/synced folders unless explicitly chosen. Run:

```sh
uv run --python 3.12 "$SET/scripts/setup.py" --reader "$SK" --root "$LIB"
```

3. Open the local index.html and confirm the empty or existing shelf. To verify synthesis with synthetic data, run `uv run --python 3.12 --script tests/smoke.py --audio` from the downloaded repository. If only installed skills are present, run a disposable example through the sibling SKILL.md. Do not use real documents for a setup test. Name any untested stage. When a real paper is requested, use the sibling skill in the chosen LIB.
4. Check that the generated shelf follows the five [library search rules](../paper-listen/SKILL.md#library-search). Use the same shelf template for local and hosted builds.
5. Return the local index path and explain how to add the first PDF. Stop here unless the user requested hosting.

## Optional hosting

Read [the private deployment steps](1219_cloudflare.md). A private website still transfers the paper and notes to an external provider. Confirm the target account, the right to host each edition, and the exact approved list. The Worker is a separate deployment, never the GitHub repository. Prefer local only if any condition is unclear. Do not collect secrets in chat or run a deployment without authorization.
