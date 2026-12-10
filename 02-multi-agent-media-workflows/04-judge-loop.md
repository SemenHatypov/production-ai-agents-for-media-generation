---
video_url: "https://drive.google.com/file/d/1-lB3_eA2q7o0_AW2USHK48DRrpjzJPCO/view?usp=drive_link"
prev_url: 03-gpu-tools.md
next_url: ../03-batch-media-generation-at-scale/01-batch-jobs.md
---
# 2.4 Review Images Before Making a Video

In 2.3 the Job agent made four keyframe options, and nobody looked at them. The next step, the video, is the slow one: a Wan2.2 Job for one clip takes about 21 minutes of H100, from the run in [1.5](../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md). A keyframe that breaks the brief wastes all of it.

In 2.2 the agent checked its own image with `view_image`: the model that wrote the prompt graded its own result. So in this lesson a separate judge reviews every keyframe against the brief, and our code, not the prompt, decides that only a keyframe that passed can become a video.

The brief is the same card as in 2.3: Emma's telescope on snow under a starry sky, with no people and no text.

## Learning goals

By the end of this lesson you can:

- write a brief as "must show" and "must not show" items that a model can check from one image;
- build an image judge as a separate agent whose answer is a typed `Review`: a verdict your code acts on, the problems, and a fix for the prompt;
- test a judge on images with known verdicts before you trust it, tell a false acceptance from a false rejection, and pin the judge model;
- put the rules that protect the expensive step in tool code: caps on batches and videos, one saved verdict per image, and no video without a `PASS`, and test them without an LLM;
- run a review-and-retry loop in which the judge's fix shapes the next batch, and that ends cleanly when nothing passes.

The notebook's first cell lists the checks for when you're done.

**Time.** About 30 minutes on your laptop. No GPU, no bucket and no `nebius` CLI.

## Setup

You need 2.2 and 2.3 done: `NEBIUS_API_KEY` in `.env`, and [`agent_utils.py`](code/agent_utils.py) from 2.3 in your project folder.

Download the notebook and the fixtures: three Module 1 images and one clip. Keep their file names: the notebook finds them by name.

In Git Bash on Windows or a terminal on macOS or Linux:

```bash
BASE=https://raw.githubusercontent.com/DataTalksClub/production-ai-agents-for-media-generation/main/02-multi-agent-media-workflows
curl -fLO "$BASE/code/04-judge-loop.ipynb"
mkdir -p judge-fixtures
curl -fL -o judge-fixtures/02-first-image.png "$BASE/assets/judge-fixtures/02-first-image.png"
curl -fL -o judge-fixtures/2b_gift_under_stars.webp "$BASE/assets/judge-fixtures/2b_gift_under_stars.webp"
curl -fL -o judge-fixtures/h100_k01_illustration.png "$BASE/assets/judge-fixtures/h100_k01_illustration.png"
curl -fL -o judge-fixtures/h100_k01_clip.mp4 "$BASE/assets/judge-fixtures/h100_k01_clip.mp4"
```

In Windows PowerShell:

```powershell
$base = 'https://raw.githubusercontent.com/DataTalksClub/production-ai-agents-for-media-generation/main/02-multi-agent-media-workflows'
curl.exe -fLO "$base/code/04-judge-loop.ipynb"
New-Item -ItemType Directory -Force judge-fixtures | Out-Null
curl.exe -fL -o judge-fixtures/02-first-image.png "$base/assets/judge-fixtures/02-first-image.png"
curl.exe -fL -o judge-fixtures/2b_gift_under_stars.webp "$base/assets/judge-fixtures/2b_gift_under_stars.webp"
curl.exe -fL -o judge-fixtures/h100_k01_illustration.png "$base/assets/judge-fixtures/h100_k01_illustration.png"
curl.exe -fL -o judge-fixtures/h100_k01_clip.mp4 "$base/assets/judge-fixtures/h100_k01_clip.mp4"
```

In the course repository, the notebook finds [`assets/judge-fixtures/`](assets/judge-fixtures/) by itself.

Open [`04-judge-loop.ipynb`](code/04-judge-loop.ipynb) and run section 0, "Setup".

## What's real and what's replayed

The point of this lesson is the control flow around the judge, so the generation tools don't start GPUs. They replay a recorded run: the first new batch of prompts gets two images that break the brief, the second gets one that meets it, and the video tool returns a recorded clip. The keyframe tool takes the same prompts as 2.3's Job tool, so the agent and the rules don't change when you put the real tools back.

The judge and the agent are real LLM calls. Your verdicts and the agent's path can differ from ours.

```mermaid
---
config:
  htmlLabels: false
  flowchart:
    htmlLabels: false
---
flowchart LR
    brief["Brief<br/>must show, must not show"] --> agent["media_agent<br/>writes the prompts"]
    agent -- "prompts" --> kf["generate_keyframe_options"]
    kf -- "images" --> agent
    agent -- "image" --> rev["review_image"]
    rev --> judge["image_judge<br/>one pinned model"]
    judge -- "Review" --> rev
    rev -- "PASS, or RETRY with a fix" --> agent
    agent -- "keyframe" --> gate{"gate<br/>reviewed? PASS?<br/>no video yet?"}
    gate -- "no: ModelRetry with the reason" --> agent
    gate -- "yes" --> vid["generate_video"]
    classDef replay fill:#FFEDD5,stroke:#EA580C,color:#7C2D12
    classDef llm fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    class kf,vid replay
    class agent,judge llm
```

*Orange: replayed, no GPU. Blue: real LLM calls. The gate is plain code. The tools keep the batches, the reviews and the clip in one* `Card`*.*

## 1. A judge that returns a decision

The judge is a second agent with its own instructions and one job: compare an image with the brief. Two choices make its answer usable by code:

- **A brief it can check.** "Must show" and "must not show" are things you can see in one image, or not. "Whimsical" or "cozy" can't gate anything, so they stay in the idea and out of the checklist. The image becomes a video, so the brief rules out people and text, as 1.4's illustration prompt did.
- **A typed answer, not free text.** The judge returns a `Review`: `verdict` is `PASS` or `RETRY`, so code can branch on it; `problems` and `fix` tell the agent what to change. A `RETRY` without a fix gives the agent nothing to act on, so a validator refuses it, and PydanticAI asks the judge again.

A valid `Review` can still be wrong. That's what section 2 tests.

Run section 1 of the notebook, "The image judge".

## 2. Test the judge before you trust it

The test images are chosen so that a careless judge fails:

- one image meets the brief, so a judge that says `RETRY` to everything fails;
- one breaks it in the obvious way, with a person in the frame;
- one breaks it in a corner, with a small signature, so a judge that only looks at the main subject fails.

A reference verdict is our label, and a label can be wrong too. When a model disagrees, look at the image before you decide who is right.

**Two kinds of mistakes.**

| Mistake | What happens next |
| --- | --- |
| False acceptance: `PASS` on an image that breaks the brief | A 20-minute video Job on a bad keyframe |
| False rejection: `RETRY` on an image that meets the brief | One more keyframe batch, a few minutes |

A false acceptance is the worse one. So the notebook picks the judge model by the fewest false acceptances first, then the most right answers, then the fewest tokens.

**Why the judge has no fallback.** The media agent uses the 2.2 model with two fallbacks, so one busy model doesn't break the run. The judge doesn't: a fallback would switch to another judge on a busy minute, and you'd get verdicts from a model you didn't test. You pin one model and test that one.

## 3. Rules in code, not in the prompt

The instructions tell the agent to review every option before the video. Nothing in the prompt makes it do that. So every rule that protects the expensive step lives in the tools:

| Rule | Without it, the agent can | Checked in |
| --- | --- | --- |
| At most 2 new keyframe batches | Make batch after batch, each one a GPU Job with real tools | `generate_keyframe_options` |
| One review per image | Ask the judge again until one call says `PASS` | `review_image` |
| No video from a keyframe without a `PASS` | Skip the review, or use a keyframe that got `RETRY` | `gate()`, before `generate_video` does anything |
| One video per card | Start a second 20-minute Job | `gate()` |

A refused call doesn't crash the run: the gate sends the reason back to the agent as a `ModelRetry`, and the batch cap answers with a "Stop" message. Either way the agent learns why, and can recover or report.

The tools share their state through a `Card`, passed with `deps` ([dependencies](https://pydantic.dev/docs/ai/core-concepts/dependencies/)). The state is in memory: a new `Card()` or a kernel restart resets the caps. Limits that survive a restart are [3.4](../03-batch-media-generation-at-scale/04-run-limits.md).

`gate()` is plain code, so you test it with no agent and no LLM call: predict each case, then run the asserts. `review_image` calls the judge from inside a tool, the [agent delegation](https://pydantic.dev/docs/ai/guides/multi-agent-applications/) pattern; passing `usage=ctx.usage` counts the judge's tokens in the media agent's run.

Run section 3 of the notebook, "No video without a PASS".

## 4. The review-and-retry loop

With the replay, the expected path is: the first batch, two `RETRY`s, a second batch with new prompts, one `PASS`, one video. Ours went that way: the judge rejected the person and the corner signature, and passed the third image.

Two things to read in the output:

- **Did the fix reach the prompts?** Compare the second batch's prompts with the fixes from the first batch's reviews. The replay ignores the prompts, so here the second batch is better only because it's the next recording. With 2.3's real Job tool, the fix is what changes the image.
- **What passed, and what didn't get checked.** Nobody reviewed the clip. In the replay it wasn't even made from the keyframe that passed: 1.4 made it from `h100_k01_illustration.png`. Watch it once: a good keyframe can still make a bad video. Evaluating videos is Module 4.

**When nothing passes.** After two batches without a `PASS`, the tools refuse a third batch and any video, and the agent tells you why there's no video. That's a normal end, not an error: read the fixes, change the brief or the prompts, and start a new `Card()`.

Run section 4 of the notebook, "Run the review-and-retry loop". No Job ran, so there's nothing to clean up.

## Common failures and recovery

| Symptom | Cause | Fix |
| --- | --- | --- |
| `AssertionError: Put agent_utils.py next to this notebook` | `agent_utils.py` isn't in the notebook's folder | Copy it from 2.3, or download it as in [2.3's Setup](03-gpu-tools.md#setup) |
| `AssertionError: Put the judge-fixtures folder next to this notebook` | The fixtures are missing, or in a folder with another name | Download them as in Setup |
| `FileNotFoundError` for one fixture | A file was renamed or not downloaded | Keep the names from Setup: the replay finds the images by name |
| `KeyError: 'NEBIUS_API_KEY'` | `.env` isn't in the notebook's folder, or has no key | Add the key from 2.2 to `.env`, and run section 0 again |
| A model's column shows `error` in section 2 | That model didn't answer: no image input, a timeout, or an answer that isn't a `Review` | Run the cell again. If it stays, leave that model out: it can't be your judge |
| A model disagrees with a reference verdict | A borderline image, such as the small corner signature, or a wrong label | Look at the image. If the model is right, the label is wrong; if it keeps missing it, the brief doesn't say it clearly enough |
| `UnexpectedModelBehavior` from the judge | It kept returning a `RETRY` without a problem or a fix | Run the cell again: the validator asks a few times, then gives up |
| The agent's answer says there's no video | Two batches, and no option got `PASS` | Expected end: read the fixes in the gallery, and run section 4 again with a new `Card()` |
| The same tool shows up twice in the tool calls, for example `generate_video` before and after a `review_image` | The gate refused the first call and told the agent why | Not an error: that's the gate working |

## References

1. [PydanticAI: multi-agent applications](https://pydantic.dev/docs/ai/guides/multi-agent-applications/) (framework docs): agent delegation, and `usage=ctx.usage` to count the delegate's tokens.
2. [PydanticAI: dependencies](https://pydantic.dev/docs/ai/core-concepts/dependencies/) (framework docs): `deps_type`, `deps=` and `ctx.deps`.
3. [PydanticAI: input](https://pydantic.dev/docs/ai/core-concepts/input/) (framework docs): sending an image to a model with `BinaryContent`.
4. [PydanticAI](https://pydantic.dev/docs/ai/) (framework docs): structured output with `output_type`, `ModelRetry` and `FallbackModel`.
5. [Nebius Token Factory](https://docs.tokenfactory.nebius.com/quickstart) (docs): the OpenAI-compatible API the agent and the judge use.

<!-- nav:start -->
[← Previous: 2.3 Starting and Stopping GPUs from the Agent](03-gpu-tools.md) · [Next: 3.1 Batch Generation with Serverless Jobs →](../03-batch-media-generation-at-scale/01-batch-jobs.md)
<!-- nav:end -->
