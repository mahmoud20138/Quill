![Quill — Essay editor](assets/banner.webp)

<p align="center">
  <strong>Check your draft offline or review it with your preferred AI model.</strong>
</p>
<p align="center">
  <a href="https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html"><strong>Download editor</strong></a> &nbsp; · &nbsp;
  <a href="https://github.com/mahmoud20138/Quill/archive/refs/heads/main.zip"><strong>Get Windows launcher</strong></a> &nbsp; · &nbsp;
  <a href="#connect-a-local-llm-or-api">Connect a model</a> &nbsp; · &nbsp;
  <a href="#multi-agent-review">Build a team</a> &nbsp; · &nbsp;
  <a href="#inspect-llm-activity">Inspect requests</a> &nbsp; · &nbsp;
  <a href="#the-ten-guides">Explore the guides</a>
</p>

Quill helps you revise an essay while keeping your own voice. Open the free HTML editor, paste a draft and decide which edits to accept. Basic checks work offline without an account. For deeper feedback, use a local model, cloud API or separate AI chat.

![Quill showing a sample essay beside three suggested edits](assets/editor.webp)

## Try it in a minute

1. **Download** [index.html](https://github.com/mahmoud20138/Quill/raw/refs/heads/main/index.html) and open the saved file in your browser. If you see source code, save the page as `index.html` and open it from your Downloads folder.
2. Choose **Try an example**, or paste your essay and select **Offline → Check draft**. Switch to **AI review** for model-assisted edits.
3. Select a suggestion to apply it. Use **Undo** to reverse the last suggested edit. Manual typing clears the suggestion history.
4. Click **Save text** to download your current draft as `essay.txt`. Save before closing the tab. Quill has no autosave.

### Example

| Original wording | Suggested edit | Why |
| --- | --- | --- |
| In order to understand how students revise, I asked them to keep a journal. | To understand how students revise, I asked them to keep a journal. | A shorter opening keeps the purpose clear. |
| The the entries showed a pattern. | The entries showed a pattern. | Remove an accidental repetition. |
| Due to the fact that only six students responded, these observations are preliminary. | Because only six students responded, these observations are preliminary. | Keep the sample size and the limitation. |

The local checker looks for selected repeated words, seven wordy expressions and sentences longer than 34 words. It uses simple English rules, so read each suggestion in context. It cannot verify facts, sources or the quality of an argument.

## Compare drafts

Click **Compare drafts** to paste a second version under **Edit revised text** or inspect the offline edits you accepted after **Check draft**. Choose **Use current draft as original** to start a fresh comparison. Quick AI edits and full reviews open the same view automatically. Comparison runs locally without calling an AI model.

![Quill showing the original and revised versions of an essay with three highlighted changes](assets/comparison.webp)

- **Old vs new** shows both drafts, with removed words struck through in red and additions underlined in green.
- **Inline** shows edits in context. **Changes only** lists individual edits with a **Revert** button for each one.
- Edit the new version to update the comparison. Choose **Apply revision** to put it in the editor, or **Close** to keep your current draft.

Counts describe text changes, not writing quality. Punctuation and spacing can change without altering word counts. For very large rewrites, Quill may highlight whole drafts to keep the editor responsive.

## AI vs human estimates

Paste your essay and click **AI detector**, or open that panel when comparing drafts. Enter a separate [Sapling detector API key](https://sapling.ai/docs/api/detector/) and check the number of drafts before pressing **Send to Sapling**. This optional action sends the displayed unscored drafts to Sapling. Charges may apply. The editor requests zero retention and keeps detector results and the detector key only for the current review. The launcher can help if your browser blocks the direct request.

**Document AI score** is Sapling’s whole-document assessment. **Flagged** is Sapling’s `ai_fraction` expressed as a percentage. It measures the share of non-whitespace characters in sentences scoring at least 0.5. **Unflagged** is the remaining share. All sentences can exceed the threshold even when the document score is well below 100%. Expand **Detector details** to inspect the two raw values, model version when supplied, and scan time. Neither value proves authorship. Short passages and mixed writing can be misclassified. A missing fraction is shown as unavailable. Changing a draft invalidates its displayed result until you request another scan or restore the exact previously scored text.

The free offline comparison also shows the percentage of revised words marked as additions. This counts edited wording regardless of who edited it. No detector runs automatically.

### Auto review

Connect an editing model, paste the essay and open **AI detector → Auto review settings**. Enter your Sapling key, set the unflagged target and round limit, then click **Start auto review**. This also works in the comparison window after an edit. The defaults are 80% and three rounds, with a hard maximum of five. The target is a preference, not a validated threshold for authorship.

Quill checks the current revision first and skips editing if it meets the target. Each round asks your model to revise the best draft, then scores the candidate with Sapling. The model receives the original, current best text and optional author sample. Each run uses at most one editing call per round and one additional detector request for the starting draft. Cached scores are reused. Both providers may bill you, even for requests stopped after submission.

Quill skips large length changes and changes to protected numbers, quotes or citation markers. These checks cannot guarantee meaning or factual accuracy. Automatic review requires at least 500 characters and stops for low confidence, repeated drafts, two rounds without improvement, errors, the target or the round limit. A persistent 100% flagged estimate can occur even after editing. If no score improves, Quill retains your starting draft.

Use **Stop** to end an active run. The best scoring draft appears in the comparison view. Select **Preview** on a round to inspect another version, then **Apply revision** only after checking the text. Closing clears the round scores. You can still inspect the editing calls in **LLM activity**.

## Connect a local LLM or API

**On Windows**, [download the ZIP](https://github.com/mahmoud20138/Quill/archive/refs/heads/main.zip), extract it and double-click **Start-Quill.cmd** with Python 3.10+ installed. On macOS or Linux run `python3 launch.py`. Keep the terminal open while editing. The launcher uses the Python standard library and serves Quill only on your computer. It does not install or start a model.

You can also open **index.html** directly without Python. Some servers block requests from local files. Use the launcher if that happens.

1. Click **Model settings** at the top of Quill. Choose a provider below.
2. For a local model, start its API server and load a model. For a cloud service, enter your own API key. Check the displayed destination before entering a key.
3. Click **Load models** and select a chat model in **Model ID**, or type its exact ID. Some providers allow chat requests without listing models.
4. Click **Test model**. Quill sends only “Reply with OK.” This is a real inference request and may incur a small charge. Optionally save the connection as described below. Click **Use model** when ready.
5. Paste an essay and select **AI review → Quick → Review draft** for one request. For the full guides select **Full → Preview full review**, then click **Run** with the displayed step count. Review the proposed text before applying it.
6. Choose **Model settings → Disconnect** to drop the active connection. Reloading also clears the active connection. Saved profiles remain locked until you unlock them again. Closing settings without saving keeps your previous connection.

| Provider | Default API base | Setup |
| --- | --- | --- |
| [LM Studio](https://lmstudio.ai/docs/developer/openai-compat) | `http://127.0.0.1:1234/v1` | Start the local server |
| [Ollama](https://docs.ollama.com/api/openai-compatibility) | `http://127.0.0.1:11434/v1` | Use an installed chat model |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | `http://127.0.0.1:8080/v1` | Start llama-server with a GGUF model |
| [OpenRouter](https://openrouter.ai/docs/quickstart) | `https://openrouter.ai/api/v1` | Use a provider/model ID |
| [OpenAI](https://platform.openai.com/) | `https://api.openai.com/v1` | Use an API key and a Chat Completions model |
| [Gemini](https://ai.google.dev/gemini-api/docs/openai) | `https://generativelanguage.googleapis.com/v1beta/openai` | Use the OpenAI-compatible interface |
| Custom | Your own base URL | Supports OpenAI-compatible chat completions and optional bearer authentication |

Quill appends `/models` and `/chat/completions`. Chat completions use a single JSON reply by default. You can also enable streaming for compatible text models. The launcher allows the listed services plus custom loopback ports with an empty path or `/v1`. Custom remote HTTPS services require direct browser mode and permission from the provider for browser requests.

**Privacy and costs.** Use a trusted local copy. API keys stay in memory unless you explicitly save an encrypted profile. Quill sends the active key as a bearer credential to your selected provider, through your loopback launcher if used. It does not include keys in prompts. Avoid saving it in browser autofill. Never put credentials in the URL, source files or GitHub. A cloud review sends your essay and relevant sample to the chosen service. Full reviews may make ten large requests. Start with a short example and check your provider's pricing and limits.

## Multi-agent review

Give each review step its own model, or let one model play several roles. Quill runs the workflow in the browser. The same downloaded editor works with the local launcher and needs no LangGraph installation.

1. Connect your main model in **Model settings** and paste your draft. Open **AI review**, choose **Multi-agent** under **Review type**, then click **Set up team**. For a short first run, choose **Light**.
2. Pick an **AI orchestrator**. In any role’s menu, choose **+ Add model** to enter another model ID, change provider or unlock a saved profile. Click **Add to team** to assign it to that role. Other roles can now reuse it.
3. Open **View destinations** and check the remaining call count, models and API addresses. **Preview & send one call** lets you approve just the next call and inspect the result. **Run team** continues through the whole list. Enable **Preview each LLM request before sending** in the main AI panel to approve each call individually.
4. Follow progress in **LLM activity**. Review the comparison and **Completed steps and notes** to see each agent’s model, focus and feedback. Your draft changes only when you select **Apply revision**.

![A Light review with separate models for planning, copy editing and proofreading](assets/team.webp)

| Stage | What happens |
| --- | --- |
| Plan | The orchestrator reads the original and selected tasks, orders the specialists and gives each a specific focus. Quill validates the role list and keeps the model assignments you chose. |
| Specialists | Each selected specialist runs once, in sequence, with its guide, the original, the latest draft and earlier notes. Only the voice and style roles receive the writing sample directly. Later notes can reflect it. |
| Final review | The orchestrator compares the team's draft and notes with the original, reconciles edits and returns a revision for your approval. |

**Call budget.** Light uses two specialists and two orchestrator calls. All ten specialists with orchestration use twelve calls. Choose **Off · fixed order** in the orchestrator menu to skip both orchestrator calls and retain per-step model selection. Provider charges and context limits apply to each request. Quick, Full and detector-based Auto review continue to use the main model.

**Recovery and privacy.** Stop and resume while the review is open. A failed step pauses the run. Inspect the response, then retry that step or change a pending specialist’s model. If planning fails, you can switch to fixed order. If final review fails, choose **Compare without final review** to inspect the last specialist draft. An interrupted request may still be billed. Closing the review discards unfinished work. Team assignments stay in this tab until you reset them, change the main connection, disconnect or reload. Saved encrypted profiles remain separate.

## Inspect LLM activity

Open **LLM activity** at the top of Quill or click the activity line during a review. Choose a call from the list and switch between **Request** and **Response**. The panel shows the destination, model, status, elapsed time and any token counts the provider supplies. Use **JSON** for the request body or a summary of the reply. **Copy view** copies the selected text.

| Goal | Steps |
| --- | --- |
| Try a model without sharing your essay | Connect your model. Open **LLM activity → Send a custom prompt**, type a message and click **Send prompt**. Only that message goes into the chat. The editor stays unchanged. |
| Read the prompt before sending | In **AI review**, check **Preview each LLM request before sending**. For Quick review, click **Preview & send**. Read the system instructions and user message, then choose **Send request** or **Cancel request**. |
| Work through a full review | Select **Full → Preview full review → Preview & send one step**. Quill pauses after that guide. Alternatively, run all steps with previews enabled and approve each request individually. |
| Watch the text arrive | Enable **Stream replies** in **LLM activity** before sending. Quill displays partial text and the time to the first text chunk. If the provider rejects streaming, turn it off and try again. |

![An example prompt and reply in the LLM activity panel using a simulated local model](assets/activity.webp)

Preview applies to Quick, Full, Multi-agent and Auto review model calls. Model discovery, **Test model**, custom prompts and Sapling scans have their own send buttons. Auto review can send its initial scan to Sapling before the first editing preview. Cancelling a preview prevents that model request. Stopping a request already sent may still incur charges. Quill does not automatically retry failed requests or apply interrupted replies.

**Keep your drafts private.** The panel keeps the latest 20 model calls and previews in memory in this tab, including draft text and writing samples. Closing the review leaves these entries available. **Clear history**, disconnecting or reloading removes them. Quill excludes request headers, masks configured keys in the activity view and displays selected response fields. Check copied text for sensitive details before sharing it.

## Save API connections

1. Open **Model settings**. Fill in the provider, URL, key if required, and model ID.
2. Open **Save a connection** (or **Saved connections**). Enter a non-sensitive profile name and a unique passphrase of at least ten characters. Click **Save encrypted profile**, then **Use model**.
3. Next time, select the profile, enter its passphrase and click **Unlock**. Verify the URL before clicking **Use model**. Unlocking alone sends no request.
4. **Delete saved** removes the selected saved copy. **Disconnect** separately clears the active connection.

Quill encrypts each profile with AES-GCM using a key derived from your passphrase with PBKDF2-SHA256 and a random salt. Only the profile name is stored in plaintext. There is no passphrase recovery. Saved data belongs to this browser profile and origin. Clearing site data removes it. Prefer the launcher for a consistent address across restarts. Direct file storage depends on browser behavior and file location.

The launcher defaults to `http://127.0.0.1:49393/`. Close any previous Quill terminal with Ctrl+C before restarting. If another application uses this port, set the `QUILL_PORT` environment variable to a free port and keep using that same port.

## Get a deeper review

Select **AI review** and choose the editing level. Under **Advanced options**, expand the review steps to customize the prompt. You can add an earlier piece of your own writing as a voice sample. Choose a sample written for a similar audience.

| Level | Best for | Scope |
| --- | --- | --- |
| Light | A final proofread | Copy editing and proofreading only |
| Balanced | A complete draft | Sentence clarity, voice and feedback on the argument |
| Deep | An early draft | Paragraph order, reasoning and a fuller revision |

Choose **Balanced** or **Deep** and select **Full → Preview full review**. Check for **10 of 10 original guides loaded**. Expand **Guide sources** to see exactly which documents are available. Light uses only copy editing and proofreading.

Eight guides ship inside the editor. Quill requests the other two original SKILL.md files from GitHub at pinned revisions and verifies their SHA-256 checksums. No essay text goes into these requests. If the downloads fail, use the links on the review screen to save each raw file and load it with the adjacent file picker. Do this before starting the steps. The editor labels any Quill fallback still in use.

## How the review works

| Option | When to use it |
| --- | --- |
| **Manual review and prompts → Copy this step** | Use any chat. Paste the prompt there, then paste its response back in Quill. Click **Use response and continue**. |
| **Manual review and prompts → Copy all in one prompt** | Use a chat with a large context window. The prompt includes the remaining guides and essay. Review the result in that chat and transfer the revision manually. |
| **Multi-agent → Set up team** | Assign a different model to each step and optionally use an AI orchestrator to plan and review the edits. |
| **Run steps** | Automate one request per selected guide using your configured local or cloud provider. |
| **Advanced options → Copy short prompt** | Get a compact summary of the selected steps without loading the full guides. |

In step-by-step mode, each request includes the current guide's complete main Markdown file, your original essay, the latest revision and previous notes. Samples go to the first two voice-related steps only. Voice profiling, writing coach and reader review add notes without replacing the essay. Editing steps expect the full essay followed by a separate line containing `<<<NOTES>>>` and a brief explanation. If a response has the wrong format, correct it or retry the step.

At the end, compare the revision with the original before choosing **Apply revision**. A basic check flags changes to numbers, common quotation marks and citation patterns. It cannot validate meaning or evidence. **Save text** keeps the revised essay. Closing the review discards its progress.

### Troubleshooting

- **WinError 10053** — A browser connection was aborted during a reply. The launcher now drops disconnected replies without sending a second response. If the result is missing, check the provider logs before retrying. The original request may have completed.

- **Connection failed** — Check that the server is running and the port matches. Try the local launcher if browser requests are blocked.
- **401 or 403** — Verify credentials, access and the selected endpoint. **404** can indicate a wrong model or base URL. **429** means you should check rate limits or quota.
- **Long requests** — Use **Stop** to interrupt a staged review. Completed steps remain available while the review window stays open. A provider may still process or bill an interrupted request.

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

Quill has no analytics or hosted essay backend. Running the optional detector sends text to Sapling even if your editing model is local. Basic checks and prompt assembly run in the browser. Full review can contact GitHub for two public guides. Automatic mode sends each request to your chosen local or cloud server. Browser extensions and enhanced spellcheck may have their own data policies. The prompt contains your essay and, when applicable, your writing sample. Once you paste it into another service, that service's privacy terms and usage limits apply.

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
python test_agents.py
python test_profiles.py
python test_launcher.py
git submodule update --init upstream/style upstream/reader
python test_review.py
```

To build a personal offline copy with all ten main guides, initialize the two submodules above and run `python generate.py --local-guides`. Open `Quill-local.html` locally. This file is ignored by Git. Check upstream permissions before redistributing it. The full-review test uses pinned source files and a simulated model to verify prompt contents, step order, response handling and fallback behavior.

The team tests cover role assignments, ordering, per-provider credentials, invalid plans, retries, cancellation and a twelve-call run with the original guides. The activity tests use intercepted requests and a local streaming server. They require no account, API key or running model.

The generator rebuilds both `index.html` and `SKILL.md`. Only the tests need Playwright. They cover the example, suggested edits, undo, three review levels, prompt contents and text downloads at mobile and desktop widths. Set `CHROMIUM_PATH` to use an existing Chromium executable.

## Credits and license

Word comparison uses [jsdiff 8.0.3](https://github.com/kpdecker/jsdiff) under the [BSD 3-Clause license](vendor/jsdiff-LICENSE).

[Quill emblem](assets/quill.png) · [Repository banner](assets/banner.webp) · [Agent instructions](SKILL.md) · [Source credits](sources.json)


Maintained by [Mahmoud Ali](https://github.com/mahmoud20138). The [project license](LICENSE) covers the original interface, integration and instructions. Third-party guides retain their individual licenses and notices.

[The source manifest](sources.json) records ten repositories and exact revisions. Eight selected guides are included as `guide.md` with their notices. Style match and reader review load the originals at runtime because redistribution terms for those two files were unclear. Independent Quill alternatives are included for offline fallback. The guides are reference material. External scripts and tools mentioned in them are optional and excluded from the editor.

To inspect all ten upstream repositories locally, run `git submodule update --init`. This optional step downloads additional projects. It is unnecessary for editing essays.
