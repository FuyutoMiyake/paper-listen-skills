---
name: paper-listen-update
description: Refresh journal metadata, update a Journal Impact Factor with its source, correct notes or rebuild narration for an existing Paper Listen entry. Use for an existing local library. For a first import use paper-listen.
---

# Update a Paper Listen library

Use the installed sibling `paper-listen/paper_listen.py` as CLI. In a source checkout use `app/paper_listen.py`. Set LIB to the user's library outside Git. Use the command below to identify the exact ID. Keep the catalog and its contents private.

```sh
uv run --python 3.12 "$CLI" --root "$LIB" list
```

## Update the shelf

For a real Journal Impact Factor, match the journal and ISSN to the publisher or Journal Citation Reports. Check the exact value and metric year on the cited page. The paper year can differ. Avoid predictions, five-year metrics, CiteScore, demo values and private or signed links. If evidence is missing, leave the field blank and report why. Never send the paper or the user's catalog to a lookup service.

```sh
uv run --python 3.12 "$CLI" --root "$LIB" metadata "$ID" --journal "$JOURNAL" --jif "$JIF" --jif-year "$YEAR" --jif-source "$PUBLIC_HTTPS_URL"
```

For a requested removal use `metadata "$ID" --clear-jif`. Use `--tags` for a comma-separated replacement. Correcting the journal clears its previous JIF unless a complete new value is supplied. Metadata edits affect the shelf only. Verify the displayed value, year and link and confirm the reader file stayed unchanged.

## Rebuild a reader

Use the same PDF and ID. Preserve a backup of the current library and any reviewed working files outside Git. Use the sibling paper-listen workflow to check sentence order, notes and regenerate any changed audio. Keep the original voice mode unless asked to change it.

```sh
uv run --python 3.12 "$CLI" --root "$LIB" update "$PDF" "$WORK" --id "$ID"
uv run --python 3.12 "$CLI" --root "$LIB" verify "$ID"
```

For automatic notes omit the WORK argument. Append --device-voice for a device-voice reader. If a reviewed work folder is missing, prepare a new reviewed extraction with the original PDF. A different edition needs a new ID. Confirm the saved sentences if sentence boundaries changed. Report what changed and what remains unverified. Keep hosting separate unless explicitly requested.
