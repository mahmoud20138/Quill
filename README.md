# Quill · Essay editor

**[Download the editor](https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html)** · [Review steps](#how-the-review-works) · [Agent instructions](SKILL.md) · [Source credits](sources.json)

Quill helps you revise an essay while keeping your own voice. Open one HTML file, paste a draft and decide which edits to accept. You can check common English writing issues offline or prepare a tailored prompt for an AI chat of your choice.

The editor is free. It needs no installation, account, API key or server. The browser version does not run a language model.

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

Click **Prepare AI review** and inspect the prompt. Choose **Copy prompt**, then paste it into a chat you trust. The **Open ChatGPT** link opens a separate tab. It does not submit the prompt. Review the response against your original, especially quotations, numbers and citations. Paste any changes you accept back into Quill before saving.

## How the review works

The browser combines the selected instructions into one prompt. A compatible agent can also consult the longer guides linked below. These are ten editing steps in a single review, not ten separate model calls.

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

Quill has no analytics or upload endpoint. Its local checks and prompt builder run in the browser. Browser extensions and enhanced spellcheck may have their own data policies. The prompt contains your essay and, when applicable, your writing sample. Once you paste it into another service, that service's privacy terms and usage limits apply.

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
```

The generator rebuilds both `index.html` and `SKILL.md`. Only the tests need Playwright. They cover the example, suggested edits, undo, three review levels, prompt contents and text downloads at mobile and desktop widths. Set `CHROMIUM_PATH` to use an existing Chromium executable.

## Credits and license

Maintained by [Mahmoud Ali](https://github.com/mahmoud20138). The [project license](LICENSE) covers the original interface, integration and instructions. Third-party guides retain their individual licenses and notices.

[The source manifest](sources.json) records ten repositories and exact revisions. Eight selected guides are included as `guide.md` with their notices. Style match and reader review use original implementations because redistribution terms for those two source files were unclear. The guides are reference material. External scripts and tools mentioned in them are optional and excluded from the editor.

To inspect all ten upstream repositories locally, run `git submodule update --init`. This optional step downloads additional projects. It is unnecessary for editing essays.
