# Paper Listen

Read an English PDF while a voice follows the text, one sentence at a time. Click a line to hear it again, check a phrase in context, or leave a pause for shadowing.

**[Download the standalone app](https://github.com/FuyutoMiyake/paper-listen-skills/releases/latest/download/Paper-Listen-Standalone.zip)** · [Full project with skills](https://github.com/FuyutoMiyake/paper-listen-skills/releases/latest/download/Paper-Listen-Full.zip) · [Try the demo](#try-the-demo) · [Add a paper](#add-a-paper) · [Update a JIF](#journal-impact-factors) · [Optional skills](#optional-skills)

| Find a paper | Listen and follow along |
| --- | --- |
| [![Paper Listen library showing three fictional papers with sample journal impact factors and tags](docs/images/library.png)](docs/images/library.png) | [![The PDF highlights the spoken sentence while the side panel explains its structure and vocabulary](docs/images/reader.png)](docs/images/reader.png) |

These screenshots show the included demo. Its papers, journals and Journal Impact Factors (JIFs) are fictional. The example notes were written for the demo. Imported papers start with automatic grammar hints and dictionary definitions.

## Try the demo

The [app](app/) runs on its own. No AI agent, cloud account or API key is required. The commands below use a macOS or Linux shell. Testing was done on macOS with Chrome.

1. Install [uv](https://docs.astral.sh/uv/), Chrome, curl, and either FFmpeg or LAME. On a Mac with Homebrew and Chrome, run `brew install uv ffmpeg`.
2. Unzip the project, open a terminal in the folder containing this README and run the following command.

```sh
uv run --python 3.12 app/paper_listen.py --root "$HOME/PaperListenDemo" demo
```

3. Open `~/PaperListenDemo/index.html` in your browser. Choose **How sleep shapes the memory of new words** and press **Play**. Use Space to pause, the arrow keys to move between sentences, R to replay, L to loop and B to bookmark.

The demo needs an empty folder. Reopen the generated page to use it again. The first build downloads Python dependencies and [Kokoro voice files](https://github.com/thewh1teagle/kokoro-onnx). The app checks the model files against SHA-256 hashes and caches them locally. To skip synthesis, append `--device-voice` to the demo or import command. That option needs an installed English voice for playback.

If Chrome is unavailable, install Chromium for the extraction and verification scripts.

```sh
uv run --python 3.12 --with playwright==1.58.0 python -m playwright install chromium
```

## Add a paper

Use a trusted, text-based English PDF up to 64 MiB that you have permission to process. Replace the file path and example metadata. Keep the library outside Git. This example creates a separate library for real papers.

```sh
LIB="$HOME/PaperListen"
PDF="$HOME/Downloads/my-paper.pdf"
uv run --python 3.12 app/paper_listen.py --root "$LIB" add "$PDF" \
  --id my-paper --title "My paper" --journal "Journal name" --year 2025 --tags "Sleep,Memory"
uv run --python 3.12 app/paper_listen.py --root "$LIB" verify my-paper
```

Open `~/PaperListen/index.html`. Each reader is a single HTML file containing the original PDF, text coordinates, a local dictionary and, by default, [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) narration using the American English voice `af_heart`. No server is required. Keep the HTML as private as the PDF.

**Check the reading order.** PDF.js extracts text and coordinates. Multi-column pages, formulas, references and scanned pages may need manual review or OCR. Automatic hints use local language rules and WordNet. They can misinterpret a sentence. For reviewed notes, see [the paper preparation workflow](https://github.com/FuyutoMiyake/paper-listen-skills/blob/main/skills/paper-listen/SKILL.md).

## Journal Impact Factors

A JIF describes the **journal** for a particular year. A paper's publication year is a separate field. Check the journal name, ISSN, metric year and value against the publisher or Journal Citation Reports. Supply a public HTTPS page showing that value. The app checks the format and displays a link. It does not fetch, license or verify the metric for you.

After setting `JIF`, `JIF_YEAR` and `SOURCE_URL` to verified values, run the command below. You can also pass those three options during import.

```sh
uv run --python 3.12 app/paper_listen.py --root "$LIB" metadata my-paper \
  --jif "$JIF" --jif-year "$JIF_YEAR" --jif-source "$SOURCE_URL"
```

Shelf edits leave the PDF and narration untouched. Changing the journal clears its old JIF. Leave an unverified JIF blank or remove it with `metadata my-paper --clear-jif`. Never put private access links or credentials in the source field.

## Maintain a library

```sh
# Find IDs and refresh the library page after updating the app
uv run --python 3.12 app/paper_listen.py --root "$LIB" list
uv run --python 3.12 app/paper_listen.py --root "$LIB" init

# Rebuild an automatically annotated reader from the same original PDF
uv run --python 3.12 app/paper_listen.py --root "$LIB" update "$PDF" --id my-paper
```

Back up your library first. Use a new ID for a different PDF. For a reviewed edition, put the original working folder immediately after the PDF argument. To retain device speech, pass `--device-voice` again. Check saved sentences if the sentence boundaries change.

## Optional skills

The [full project](https://github.com/FuyutoMiyake/paper-listen-skills) includes three optional workflows for Codex or Claude Code. The installer copies the same app code used by the standalone commands.

| Skill | When to use it |
| --- | --- |
| [paper-listen-setup](https://github.com/FuyutoMiyake/paper-listen-skills/tree/main/skills/paper-listen-setup) | Check prerequisites, create a library and optionally prepare private hosting. |
| [paper-listen](https://github.com/FuyutoMiyake/paper-listen-skills/tree/main/skills/paper-listen) | Review PDF extraction, write sentence-specific notes and build a narrated reader. |
| [paper-listen-update](https://github.com/FuyutoMiyake/paper-listen-skills/tree/main/skills/paper-listen-update) | Correct metadata, check a JIF source or rebuild an existing reader. |

From the full project, run **one** command, then start a new agent session.

```sh
uv run --python 3.12 install.py codex
# Or
uv run --python 3.12 install.py claude
```

The installer targets `~/.agents/skills` or `~/.claude/skills`. It stops if a matching skill exists. To upgrade, back up the old skill folders outside the skill search path before running it again. Your library lives separately. If you use a remote agent, passages may be shared with that provider. Keep confidential material out of agent sessions.

## Privacy and optional hosting

![Data flow from PDF extraction and audio generation to optional owner-only hosting through Cloudflare Access](docs/images/network.png)

[Editable draw.io diagram](docs/images/network.drawio) · [High-resolution diagram](docs/images/network.drawio.png)

- The standalone app processes papers locally. Library search matches the loaded catalog in memory. It never sends queries, interprets them as HTML or saves search history. The input limit is 256 UTF-16 code units.
- Favorites, bookmarks and playback position live in the browser. They do not sync across devices. Clearing site data can remove them.
- Hosting is optional. The [Cloudflare guide](https://github.com/FuyutoMiyake/paper-listen-skills/blob/main/skills/paper-listen-setup/1219_cloudflare.md) describes staging selected readers behind Google sign-in. Check your rights to upload the PDF, figures, notes, audio and journal metadata separately. Do not upload clinical or confidential data.

## Reproduce the checks

Run the following from the full project to test a temporary install, a synthetic PDF, extraction, audio, highlights, search, bookmarks, JIF updates, local staging and the standalone import path.

```sh
uv run --python 3.12 --script tests/smoke.py --audio
```

Omit `--audio` for a faster run without synthesis. The test does not evaluate the quality of study notes, device voice output or live Cloudflare access. To rebuild the bundled browser dependencies, use Node.js, npm and `python3 tools/rebuild.py`.

## License

Original code and skill instructions are available under the [MIT License](LICENSE). PDF.js, wink-nlp, wink-eng-lite-web-model and WordNet have [separate notices](app/assets/licenses). The repository does not include model weights, your articles or your library. The MIT license does not grant rights to third-party papers, models or journal metrics.
