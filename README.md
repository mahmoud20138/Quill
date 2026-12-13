# Quill · Essay editor

**[Download the editor](https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html)** · [Review steps](#how-the-review-works) · [Agent instructions](SKILL.md) · [Source credits](sources.json)

Quill helps you revise an essay while keeping your own voice. Open one HTML file, paste a draft and decide which edits to accept. You can check common English writing issues offline or use ten editorial guides with a chat or a model on your computer.

The editor is free. It needs no installation, account, API key or server. AI editing requires a separate chat or a running local model. Quill includes no model weights.

## Try it in a minute

1. **Download** [index.html](https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html) and open the saved file in your browser. If you see source code, save the page as `index.html` and open it from your Downloads folder.
2. Choose **Try an example** or paste your essay and click **Check draft**.
3. Select a suggestion to apply it. Use **Undo** to reverse the last suggested edit. Manual typing clears the suggestion history.
4. Click **Save text** to download your current draft as `essay.txt`. Save before closing the tab. Quill has no autosave.

### Example

| Original wording | Suggested edit | Why |
| --- | --- | --- |
| In order to understand how students revise, I asked them to keep a journal. | To understand how students revise, I asked them to keep a journal. | A shorter opening keeps the purpose clear. |
| The the entries showed a pattern. | The entries showed a pattern. | Remove an accidental repetition. |
| Due to the fact that only six students responded, these observations are preliminary. | Because only six students responded, these observations are preliminary. | Keep the sample size and the limitation. |

The local checker looks for selected repeated words, seven wordy expressions and sentences longer than 34 words. It uses simple English rules, so read each suggestion in context. It cannot verify facts, sources or the quality of an argument.

## Get a deeper review

Open **AI review**, select an editing level and expand the review steps to customize the prompt. You can add an earlier piece of your own writing as a voice sample. Choose a sample written for a similar audience.

| Level | Best for | Scope |
| --- | --- | --- |
| Light | A final proofread | Copy editing and proofreading only |
| Balanced | A complete draft | Sentence clarity, voice and feedback on the argument |
| Deep | An early draft | Paragraph order, reasoning and a fuller revision |

Choose **Balanced** or **Deep** and click **Start full review**. Check for **10 of 10 original guides loaded**. Expand **Guide sources** to see exactly which documents are available. Light uses only copy editing and proofreading.

Eight guides ship inside the editor. Quill requests the other two original SKILL.md files from GitHub at pinned revisions and verifies their SHA-256 checksums. No essay text goes into these requests. If the downloads fail, use the links on the review screen to save each raw file and load it with the adjacent file picker. Do this before starting the steps. The editor labels any Quill fallback still in use.

## How the review works

| Option | When to use it |
| --- | --- |
| **Copy this step** | Use any chat. Paste the prompt there, then paste its response back in Quill. Click **Use response and continue**. |
| **Copy all in one prompt** | Use a chat with a large context window. The prompt includes the remaining guides and essay. Review the result in that chat and transfer the revision manually. |
| **Run remaining steps on a local model** | Automate one request per selected guide using the local server described below. |
| **Copy-ready short prompt** | Get a compact summary of the selected steps without loading the full guides. |

In step-by-step mode, each request includes the current guide's complete main Markdown file, your original essay, the latest revision and previous notes. Samples go to the first two voice-related steps only. Voice profiling, writing coach and reader review add notes without replacing the essay. Editing steps expect the full essay followed by a separate line containing `<<<NOTES>>>` and a brief explanation. If a response has the wrong format, correct it or retry the step.

At the end, compare the revision with the original before choosing **Apply revision**. A basic check flags changes to numbers, common quotation marks and citation patterns. It cannot validate meaning or evidence. **Save text** keeps the revised essay. Closing the review discards its progress.

### Automatic local review

1. Start a trusted local server with an OpenAI-compatible chat completions API on `127.0.0.1` at port 1234, 8080 or 11434. Load a model and copy its exact ID.
2. Open **Run remaining steps on a local model**, select the port, enter the ID and choose **Run on this computer**. No token is sent. The server must allow browser requests from the editor's origin.
3. Use **Stop** to interrupt and resume from the current step. If the browser blocks loopback requests, use manual mode. Keep your server bound to loopback.

The proofreading guide alone exceeds 50,000 characters. Allow enough context for the guide, two draft copies, notes and the output. The displayed character count is approximate for token budgeting. Models may ignore some instructions. Quill never runs upstream scripts or fetches related files referenced inside a guide.

### The ten guides

| Step | What the reviewer considers |
| --- | --- |
| [Voice profile](references/voice/guide.md) | Which vocabulary, tone and rhythms are characteristic of the author? |
| [Style match](references/style/guide.md) | Which phrases should stay because they sound like the writer? |
| [Writing coach](references/coach/guide.md) | Where does the argument need a clearer explanation? |
| [Essay structure](references/essay/guide.md) | How do the evidence and counterarguments support the thesis? |
| [Academic precision](references/academic/guide.md) | Has a tentative finding become an unjustified certainty? |
| [Natural phrasing](references/humanizer/guide.md) | Can a vague phrase be made concrete using the supplied facts? |
| [Conciseness](references/concise/guide.md) | Which words can be removed without changing the meaning? |
| [Copy editing](references/copy/guide.md) | Are names, terms and spelling consistent? |
| [Proofreading](references/proof/guide.md) | Are there language errors or ambiguous units? |
| [Reader review](references/reader/guide.md) | What question might a first-time reader still have? |

## Privacy and responsible use

Quill has no analytics or hosted essay backend. Basic checks and prompt assembly run in the browser. Full review can contact GitHub for two public guides. Automatic mode sends each request to your chosen local server, which may log or forward data depending on your configuration. Browser extensions and enhanced spellcheck may have their own data policies. The prompt contains your essay and, when applicable, your writing sample. Once you paste it into another service, that service's privacy terms and usage limits apply.

Keep your original drafts, follow your institution's AI policy and disclose assistance when required. Quill cannot guarantee a detector score or watermark status.

## For developers and agent users

Clone the project and open `index.html`. The generated editor is ready to use.

```sh
git clone https://github.com/mahmoud20138/Quill.git
cd Quill
```

For an agent that supports skills, place [SKILL.md](SKILL.md) and the [references](references) directory together under a folder named `quill-editor` in the agent's skills directory. Ask it to “Use quill-editor in Balanced mode on this draft and explain the three most important changes.”

Edit [stages.json](stages.json) to adjust the review steps or [template.html](template.html) to change the interface. Run the following from the project root with Python 3.10 or newer.

```sh
python generate.py
python -m pip install playwright
python -m playwright install chromium
python test.py
git submodule update --init upstream/style upstream/reader
python test_review.py
```

To build a personal offline copy with all ten main guides, initialize the two submodules above and run `python generate.py --local-guides`. Open `Quill-local.html` locally. This file is ignored by Git. Check upstream permissions before redistributing it. The full-review test uses pinned source files and a simulated model to verify prompt contents, step order, response handling and fallback behavior.

The generator rebuilds both `index.html` and `SKILL.md`. Only the tests need Playwright. They cover the example, suggested edits, undo, three review levels, prompt contents and text downloads at mobile and desktop widths. Set `CHROMIUM_PATH` to use an existing Chromium executable.

## Credits and license

Maintained by [Mahmoud Ali](https://github.com/mahmoud20138). The [project license](LICENSE) covers the original interface, integration and instructions. Third-party guides retain their individual licenses and notices.

[The source manifest](sources.json) records ten repositories and exact revisions. Eight selected guides are included as `guide.md` with their notices. Style match and reader review load the originals at runtime because redistribution terms for those two files were unclear. Independent Quill alternatives are included for offline fallback. The guides are reference material. External scripts and tools mentioned in them are optional and excluded from the editor.

To inspect all ten upstream repositories locally, run `git submodule update --init`. This optional step downloads additional projects. It is unnecessary for editing essays.
