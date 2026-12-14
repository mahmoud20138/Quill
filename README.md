![Quill — Essay editor](assets/banner.webp)

<p align="center">
  <strong>Check your draft offline or review it with your preferred AI model.</strong>
</p>
<p align="center">
  <a href="https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html"><strong>Download editor</strong></a> &nbsp; · &nbsp;
  <a href="https://github.com/mahmoud20138/Quill/archive/refs/heads/main.zip"><strong>Get Windows launcher</strong></a> &nbsp; · &nbsp;
  <a href="#connect-a-local-llm-or-api">Connect a model</a> &nbsp; · &nbsp;
  <a href="#inspect-llm-activity">Inspect requests</a> &nbsp; · &nbsp;
  <a href="#the-ten-guides">Explore the guides</a>
</p>

Paste your text and click **Review draft**. Quill shows the original and proposed revision together. Basic English checks work offline for free. Connect one local model or cloud API for an AI edit in a single request.

![Quill’s editor with one Review draft button](assets/editor.webp)

## Try it in a minute

1. Download [index.html](https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html) and open the saved file in your browser. If the link shows source code, save it as `index.html`.
2. Paste your text or choose **Try an example**. Click **Review draft** or press **Ctrl + Enter** (**⌘ + Enter** on Mac).
3. Inspect the changes. Choose **Copy revision**, **Apply revision**, or **Close** to keep your original. Use **Undo** to reverse an applied revision.
4. Choose **Save text** to download your current draft as `essay.txt`. Save before closing the tab. Quill has no autosave.

### Example

| Original wording | Suggested edit | Why |
| --- | --- | --- |
| In order to understand how students revise, I asked them to keep a journal. | To understand how students revise, I asked them to keep a journal. | A shorter opening keeps the purpose clear. |
| The the entries showed a pattern. | The entries showed a pattern. | Remove an accidental repetition. |
| Due to the fact that only six students responded, these observations are preliminary. | Because only six students responded, these observations are preliminary. | Keep the sample size and the limitation. |

The local checker looks for selected repeated words, seven wordy expressions and sentences longer than 34 words. It uses simple English rules, so read each suggestion in context. It cannot verify facts, sources or the quality of an argument.

## Compare drafts

The review opens a comparison automatically. To compare two versions yourself, choose **Compare drafts** and paste the other version under **Edit revised text**. **Use current draft as original** sets a fresh baseline after an edit.

![Quill showing the original and revised versions of an essay with three highlighted changes](assets/comparison.webp)

- **Old vs new** shows both drafts, with removed words struck through in red and additions underlined in green.
- **Inline** shows edits in context. **Changes only** lists individual edits with a **Revert** button for each one.
- Edit the new version to update the comparison. Choose **Apply revision** to put it in the editor, or **Close** to keep your current draft.

Counts describe text changes, not writing quality. Punctuation and spacing can change without altering word counts. For very large rewrites, Quill may highlight whole drafts to keep the editor responsive.

## AI vs human estimates

Paste your essay and click **AI detector**, or open that panel when comparing drafts. Enter a separate [Sapling detector API key](https://sapling.ai/docs/api/detector/) and check the number of drafts before pressing **Send to Sapling**. This optional action sends the displayed unscored drafts to Sapling. Charges may apply. The editor requests zero retention and keeps detector results and the detector key only for the current review. The launcher can help if your browser blocks the direct request.

**Flagged** is the share of text Sapling flags, using its `ai_fraction` value. **Unflagged** is the remaining share. Neither proves authorship. Quill shows a warning if this split is unavailable. Changing the text clears its displayed result until you scan again or restore the same draft.

The free offline comparison also shows the percentage of revised words marked as additions. This counts edited wording regardless of who edited it. No detector runs automatically.

### Auto review

Connect an editing model, paste the essay and open **AI detector → Auto review settings**. Enter your Sapling key, set the unflagged target and round limit, then click **Start auto review**. This also works in the comparison window after an edit. The defaults are 80% and three rounds, with a hard maximum of five. The target is a preference, not a validated threshold for authorship.

Quill checks the current revision first and skips editing if it meets the target. Each round asks your model to revise the best draft, then scores the candidate with Sapling. The model receives the original, current best text and optional author sample. Each run uses at most one editing call per round and one additional detector request for the starting draft. Cached scores are reused. Both providers may bill you, even for requests stopped after submission.

Quill skips large length changes and changes to protected numbers, quotes or citation markers. These checks cannot guarantee meaning or factual accuracy. Automatic review requires at least 500 characters and stops for low confidence, repeated drafts, two rounds without improvement, errors, the target or the round limit. A persistent 100% flagged estimate can occur even after editing. If no score improves, Quill retains your starting draft.

Use **Stop** to end an active run. The best scoring draft appears in the comparison view. Select **Preview** on a round to inspect another version, then **Apply revision** only after checking the text. Closing clears the round scores. You can still inspect the editing calls in **LLM activity**.

## Connect a local LLM or API

**On Windows**, [download the ZIP](https://github.com/mahmoud20138/Quill/archive/refs/heads/main.zip), extract it and double-click **Start-Quill.cmd** with Python 3.10+ installed. On macOS or Linux run `python3 launch.py`. Keep the terminal open while editing. The launcher uses the Python standard library and serves Quill only on your computer. It does not install or start a model.

You can also open **index.html** directly without Python. Some servers block requests from local files. Use the launcher if that happens.

1. Click **Connect model**. Quill opens **Custom** with `http://localhost:20128/v1` already filled in. You can edit the address or choose another provider. Once connected, the button reads **Model settings**.
2. For a local model, start its API server and load a model. For a cloud service, enter your own API key. Check the displayed destination before entering a key.
3. Click **Load models** and select a chat model in **Model ID**, or type its exact ID. Some providers allow chat requests without listing models.
4. Click **Test model**. Quill sends only “Reply with OK.” This is a real inference request and may incur a small charge. Optionally save the connection as described below. Click **Use model** when ready.
5. Paste your essay and click **Review draft**. The bottom bar shows the model and destination. For local English checks while keeping your model connected, choose **Options → Use offline checks while connected**.
6. Choose **Model settings → Disconnect** to drop the active connection. Reloading also clears the active connection. Saved profiles remain locked until you unlock them again. Closing settings without saving keeps your previous connection.

| Provider | Default API base | Setup |
| --- | --- | --- |
| **Custom (default)** | `http://localhost:20128/v1` | Start your local OpenAI-compatible server |
| [LM Studio](https://lmstudio.ai/docs/developer/openai-compat) | `http://127.0.0.1:1234/v1` | Start the local server |
| [Ollama](https://docs.ollama.com/api/openai-compatibility) | `http://127.0.0.1:11434/v1` | Use an installed chat model |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | `http://127.0.0.1:8080/v1` | Start llama-server with a GGUF model |
| [OpenRouter](https://openrouter.ai/docs/quickstart) | `https://openrouter.ai/api/v1` | Use a provider/model ID |
| [OpenAI](https://platform.openai.com/) | `https://api.openai.com/v1` | Use an API key and a Chat Completions model |
| [Gemini](https://ai.google.dev/gemini-api/docs/openai) | `https://generativelanguage.googleapis.com/v1beta/openai` | Use the OpenAI-compatible interface |

Quill appends `/models` and `/chat/completions`. The default local endpoint requests streaming so you can see the revision as it arrives. Quill also accepts a single JSON reply. Change **Stream replies** in **LLM activity** to override this for the current tab. The launcher allows the listed services plus custom loopback ports with an empty path or `/v1`. Custom remote HTTPS services require direct browser mode and permission from the provider for browser requests.

**Local key.** Enter your key in the API key field or unlock an encrypted profile. If you use the launcher, you can also set the `QUILL_LOCAL_API_KEY` environment variable on your computer before starting Quill. Leave the field empty to use that key for model discovery and chat at exactly `http://localhost:20128/v1`. A key you type takes priority. The launcher never uses the default key for Sapling or other addresses. Opening the HTML file directly uses only the key you enter or unlock.

**Privacy and costs.** Use a trusted local copy. Quill keeps keys entered in the editor in memory unless you explicitly save an encrypted profile. Quill sends the active key as a bearer credential to your selected provider, through your loopback launcher if used. It does not include keys in prompts. Avoid saving it in browser autofill. Never put credentials in the URL, source files or GitHub. A cloud review sends your essay and relevant sample to the chosen service. **Review draft** sends one editing request when a model is active. Model tests and optional detector features have separate controls and may cost extra.

## Review options

You can start with the defaults. **Options** lets you adjust the single editor or prepare a prompt to copy into a separate chat.

| Level | What the editor does |
| --- | --- |
| Light | Checks copy and proofreading issues only |
| Balanced | Uses all ten checks for clarity, precision and voice |
| Deep | Also allows changes to paragraph order and structure |

Expand **Writing sample** to include an example of your own voice. It is included only if voice or style is selected. Expand the check count to choose which instructions to include. **View prompt** lets you examine or copy the instructions and draft without sending them to a model.

By default Quill combines short instructions for all selected checks into a single prompt. For a model with a large context window, enable **Include full guides in the same request**. Eight guides are bundled. If selected, style and reader guides load from GitHub at pinned revisions. These downloads contain no draft or model key. Quill verifies their SHA-256 checksums and reports any local alternatives it used. The combined prompt can be very long. Check the size in **View prompt** first.

Offline review always uses the local English rules. The optional detector and its automatic review rounds run only when you start them separately.

## Inspect LLM activity

Open **LLM activity** at the top of Quill or click the activity line during a review. Choose a call from the list and switch between **Request** and **Response**. The panel shows the destination, model, status, elapsed time and any token counts the provider supplies. Use **JSON** for the request body or a summary of the reply. **Copy view** copies the selected text.

| Goal | Steps |
| --- | --- |
| Try a model without sharing your essay | Connect your model. Open **LLM activity → Send a custom prompt**, type a message and click **Send prompt**. Only that message goes into the chat. The editor stays unchanged. |
| Inspect a request before sending | Select **Options → Preview the request before sending**. Click **Preview & send**, read the messages, then choose **Send request** or **Cancel request**. |
| Watch the text arrive | With **Stream replies** enabled, the review window shows the latest text as it arrives. The activity panel has the full response and the time to first text. |

![An example prompt and reply in the LLM activity panel using a simulated local model](assets/activity.webp)

Preview applies to the main editing request and optional Auto review editing calls. Model discovery, **Test model**, custom prompts and Sapling scans have their own send buttons. Auto review can send its initial scan to Sapling before the first editing preview. Cancelling a preview prevents that model request. Stopping a request already sent may still incur charges. Quill does not automatically retry failed requests or apply interrupted replies.

**Keep your drafts private.** The panel keeps the latest 20 model calls and previews in memory in this tab, including draft text and writing samples. Closing the review leaves these entries available. **Clear history**, disconnecting or reloading removes them. Quill excludes request headers, masks configured keys in the activity view and displays selected response fields. Check copied text for sensitive details before sharing it.

## Save API connections

1. Open **Connect model** or **Model settings**. Fill in the provider, URL, key if required, and model ID.
2. Open **Save a connection** (or **Saved connections**). Enter a non-sensitive profile name and a unique passphrase of at least ten characters. Click **Save encrypted profile**, then **Use model**.
3. Next time, select the profile, enter its passphrase and click **Unlock**. Verify the URL before clicking **Use model**. Unlocking alone sends no request.
4. **Delete saved** removes the selected saved copy. **Disconnect** separately clears the active connection.

Quill encrypts each profile with AES-GCM using a key derived from your passphrase with PBKDF2-SHA256 and a random salt. Only the profile name is stored in plaintext. There is no passphrase recovery. Saved data belongs to this browser profile and origin. Clearing site data removes it. Prefer the launcher for a consistent address across restarts. Direct file storage depends on browser behavior and file location.

The launcher defaults to `http://127.0.0.1:49393/`. Close any previous Quill terminal with Ctrl+C before restarting. If another application uses this port, set the `QUILL_PORT` environment variable to a free port and keep using that same port.

A basic check flags changes to numbers, quotation marks and citation patterns. Read the revised text before applying it. Quill cannot verify meaning, attribution or evidence.

### Troubleshooting

- **WinError 10053** — A browser connection was aborted during a reply. The launcher now drops disconnected replies without sending a second response. If the result is missing, check the provider logs before retrying. The original request may have completed.

- **Connection failed** — Check that the server is running and the port matches. Try the local launcher if browser requests are blocked.
- **401 or 403** — Verify credentials, access and the selected endpoint. **404** can indicate a wrong model or base URL. **429** means you should check rate limits or quota.
- **Waiting for a local model** — Check that your local API is running and the selected model is loaded. Try **Model settings → Test model**. During review, **Use offline checks** appears after eight seconds without text. It stops waiting and checks the original draft with local English rules.
- **Timeouts** — Reviews wait up to 60 seconds for the first text or a complete JSON reply. Streams allow 30 seconds between text chunks and five minutes overall. A partial reply stays in **LLM activity** and is never applied. Model discovery waits 12 seconds, a connection test waits 25 seconds for its first reply, and a detector request waits 30 seconds.
- **Retrying** — If streaming fails, **Retry without streaming** switches this tab to single JSON replies and sends a fresh request. If full guides were enabled, **Retry with short prompt** omits the long references for one attempt. Quill never resends a request automatically. A provider may still process or bill a cancelled request.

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

Quill has no analytics or hosted essay backend. Running the optional detector sends text to Sapling even if your editing model is local. Basic checks and prompt assembly run in the browser. Including full guides can contact GitHub for two public guides. AI review sends the combined prompt to the connected model. Browser extensions and enhanced spellcheck may have their own data policies. The prompt contains your essay and, when applicable, your writing sample. Once you paste it into another service, that service's privacy terms and usage limits apply.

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
python test_compare.py
python test_detection.py
python test_auto_review.py
python test_connections.py
python test_activity.py
python test_waits.py
python test_profiles.py
python test_launcher.py
git submodule update --init upstream/style upstream/reader
python test_review.py
```

To build a personal offline copy with all ten main guides, initialize the two submodules above and run `python generate.py --local-guides`. Open `Quill-local.html` locally. This file is ignored by Git. Check upstream permissions before redistributing it. The review test verifies content and checksums using these same pinned sources.

The generator rebuilds `index.html` and `SKILL.md`. Only tests require Playwright. The tests use simulated providers and a local streaming server to cover single-request editing, guide verification, offline checks, comparison, undo, encrypted profiles and mobile layouts. Set `CHROMIUM_PATH` to use an existing Chromium executable.

## Credits and license

Word comparison uses [jsdiff 8.0.3](https://github.com/kpdecker/jsdiff) under the [BSD 3-Clause license](vendor/jsdiff-LICENSE).

[Quill emblem](assets/quill.png) · [Repository banner](assets/banner.webp) · [Agent instructions](SKILL.md) · [Source credits](sources.json)


Maintained by [Mahmoud Ali](https://github.com/mahmoud20138). The [project license](LICENSE) covers the original interface, integration and instructions. Third-party guides retain their individual licenses and notices.

[The source manifest](sources.json) records ten repositories and exact revisions. Eight selected guides are included as `guide.md` with their notices. Style match and reader review load the originals at runtime because redistribution terms for those two files were unclear. Independent Quill alternatives are included for offline fallback. The guides are reference material. External scripts and tools mentioned in them are optional and excluded from the editor.

To inspect all ten upstream repositories locally, run `git submodule update --init`. This optional step downloads additional projects. It is unnecessary for editing essays.
