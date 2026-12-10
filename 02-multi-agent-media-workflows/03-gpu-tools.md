---
video_url: "https://drive.google.com/file/d/1019dzNHCYowaTgl-yD5Fm_9yxtQiXgDT/view?usp=drive_link"
prev_url: 02-agent.md
next_url: 04-judge-loop.md
---
# 2.3 Starting and Stopping GPUs from the Agent

> ⚠️ **Read this first**
>
> ⚠️ **This lesson starts GPUs.** Run the notebook's **Clean up** cell at the end, even after a failed run, and check that nothing is `RUNNING`.

In 2.1 we created the Sana and Wan2.2 Endpoints in the console, and they kept running: an Endpoint bills while it's `RUNNING`, even when nobody calls it. An agent needs a GPU for a few seconds of generation at a time. Keeping one running for it all day is the expensive way to give it one.

In this lesson the agent gets the GPU itself. First it starts a Sana Endpoint, makes the keyframe and stops the Endpoint. Then it makes several keyframe options in one Job, a GPU that stops by itself. Whatever happens to the agent, our code stops the Endpoints and cancels the Jobs it leaves behind.

From here on we make one card: Emma's animated Christmas card from [1.4](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md). This lesson makes its keyframe; [2.4](04-judge-loop.md) checks the keyframe before any video is made.

## Learning goals

By the end of this lesson you can:

- give an agent tools to start and stop a GPU Endpoint, while your code, not the agent, sets everything that costs money or carries credentials;
- make sure every Endpoint and Job a run creates is stopped or cancelled when the run ends, even when it breaks, and find the ones a lost kernel left behind;
- choose between an Endpoint and a Job for an agent's GPU work, and put several options into one Job so the start and the model load are paid once;
- tell a preempted spot Job from a failed one, and create it again only when it was preempted.

The notebook's first cell lists the checks for when you're done.

**Time and cost.** About 30 minutes of work, plus the waits: every Endpoint and every Job starts from scratch. Our run on 2026-11-30, on spot H100s, priced at $2.07 per hour (the H100 spot price from 1.5):

- the Sana Endpoint ran 261 s from create to stop, for one image: about $0.15;
- the Job ran 210 s for four options, 8 s of it generating: about $0.12.

## Setup

You need:

- 2.1 and 2.2 done: your project folder with `gen.py`, and `NEBIUS_API_KEY` in `.env`;
- the `nebius` CLI with your profile, and the AWS CLI for your bucket, as in [1.4](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#set-up-the-cli-and-the-bucket).

**Add the library and the files.** In your project folder, add [`nebius-serverless`](https://mnrozhkov.github.io/nebius-serverless/), a Python library for Serverless Endpoints and Jobs that uses your `nebius` CLI profile. It's an open-source project, not an official Nebius product.

```bash
uv add "nebius-serverless>=0.2.1,<0.3"
```

In Git Bash on Windows or a terminal on macOS or Linux:

```bash
BASE=https://raw.githubusercontent.com/DataTalksClub/production-ai-agents-for-media-generation/main/02-multi-agent-media-workflows/code
curl -fLO "$BASE/03-gpu-tools.ipynb"
curl -fLO "$BASE/gpu_utils.py"
curl -fLO "$BASE/job_gen.py"
curl -fLO "$BASE/agent_utils.py"
```

In Windows PowerShell, use `curl.exe`:

```powershell
$base = 'https://raw.githubusercontent.com/DataTalksClub/production-ai-agents-for-media-generation/main/02-multi-agent-media-workflows/code'
curl.exe -fLO "$base/03-gpu-tools.ipynb"
curl.exe -fLO "$base/gpu_utils.py"
curl.exe -fLO "$base/job_gen.py"
curl.exe -fLO "$base/agent_utils.py"
```

- [`gpu_utils.py`](code/gpu_utils.py): finds and deletes `agent-...` Endpoints and unfinished Jobs, and copies files from your bucket.
- [`job_gen.py`](code/job_gen.py): the script the Job runs. The notebook copies it into the Job.
- [`agent_utils.py`](code/agent_utils.py): the 2.2 model with two fallbacks, the tool-call logger and an image gallery. 2.4 uses it too.

**A bucket for the Job.** The Job writes its images to Object Storage, and the notebook copies them to your laptop with the AWS CLI. Reuse your bucket from Module 1, or create one as in the [Object Storage quickstart](https://docs.nebius.com/object-storage/quickstart), and add its name to `.env`, without `s3://`. If the bucket isn't in `eu-north1`, also set `S3_ENDPOINT_URL`, as in [`.env.example`](code/.env.example).

```bash
BUCKET=<your-bucket>
```

Open [`03-gpu-tools.ipynb`](code/03-gpu-tools.ipynb) and run section 0, "Setup".

## Who decides what

Every tool in this lesson follows one split:

- **The agent decides when** it needs a GPU: when to start the Endpoint, when to stop it, what prompts to send to the Job.
- **Our code decides everything that costs money or touches credentials:** the container image, the GPU and the disk, spot or on-demand, the auth token, how many Endpoints and options at most, and the cleanup when the run ends.

The agent sees model names and prompts, nothing else. Its instructions say to stop the Endpoint as soon as it has the image, but instructions only work while the agent runs. So the cleanup is in our code, around the whole run.

## 1. An Endpoint the agent starts and stops

```mermaid
sequenceDiagram
    participant A as media_agent
    participant T as Tools (our code)
    participant E as Sana Endpoint (H100, spot)
    A->>T: start_endpoint("sana")
    T->>E: create(), or start() if stopped
    T->>E: wait() until /v1/models answers
    T-->>A: "The sana endpoint is ready"
    A->>T: generate_image(prompt)
    T->>E: image request with the token
    T-->>A: image path
    A->>T: stop_endpoint("sana")
    T->>E: stop()
    Note over T,E: When the run ends, finally: stop_endpoints()<br/>Clean up cell: delete_endpoints()
```

Two choices in this section are about cost:

- **Stop during the run, delete after it.** A stopped Endpoint isn't billed for its GPU and keeps its configuration and URL ([Stop and start](https://docs.nebius.com/serverless/maintenance/stop-start)). Its disk is released, though: a restart pulls the image and loads the model again, about as long as the first start. So stopping saves money only if the agent doesn't need the model again soon.
- **Spot.** A spot GPU is cheaper, but Nebius can take it back, and then the Endpoint stops. For a run that must not be interrupted, use on-demand, at the regular price.

Run section 1 of the notebook, "An Endpoint the agent starts and stops". While `start_endpoint` waits, the library prints every state change of the Endpoint. Most of the run is the start, not the image: in our run, 261 s from create to stop for one image.

## 2. Keyframe options in one Job

```mermaid
sequenceDiagram
    participant A as job_agent
    participant T as Tools (our code)
    participant J as Sana Job (H100, spot)
    participant S as Bucket
    A->>T: generate_keyframe_options(prompts)
    alt no prompts, or more than 4
        T-->>A: ModelRetry
    end
    T->>J: create(): job_gen.py and request.json
    T->>J: wait() until the Job ends
    J->>S: image-0.png ... and metrics.json
    Note over T,J: Preempted: create the Job<br/>once more, only once
    T->>S: copy the images to out/jobs/
    T-->>A: image paths
    Note over T,J: When the run ends, finally:<br/>cancel_job() for every Job that hasn't ended
```

An Endpoint waits for requests, so someone has to stop it. A Job runs one piece of work and stops by itself, as in [1.4](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md), and bills only while it runs. They suit different work:

| | Endpoint | Job |
| --- | --- | --- |
| Use it for | Trying things one at a time: generate, look, regenerate | Deciding up front: pick the prompts, then run them all |
| Stops billing | When our code stops it | By itself, when the work is done |
| Start and model load | Once, then every request reuses it | Once per Job |

A Job pays the same start as a new Endpoint, so the agent asks for up to four options at once: one Job, one Sana load. In our run, the four-option Job ran 210 s, and 202 s of it was the start and the model load `[calc: 210 − 8 s of generation]`. Each option added about 2 s `[calc: 8 s / 4]`; a second Job would have paid the 202 s again.

**Preempted or failed?** Only a preemption is worth a second Job: Nebius took the GPU back, and the same request can work. Any other end would fail again and bill again, so our code raises it. The second Job is created in our code, not by a library setting, so you see it and that it bills too.

The Job agent writes the prompts and makes the options. It doesn't look at them or pick one: a separate judge does that in 2.4.

Run section 2 of the notebook, "Jobs: keyframe options in one Job". The run cell prints how long the run took. Almost all of it is the Job's start and model load, the fixed cost F from [1.5](../01-consistent-media-generation-on-serverless-gpus/05-measuring-costs.md).

## Common failures and recovery

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ValidationError: Project or region configuration is missing or ambiguous` from `create()` | No `nebius` CLI profile for the library to read | Set up the CLI profile as in Module 1, and check it with `nebius ai endpoint list` |
| `AccessError` from `create()` | Your sign-in expired, or your account can't create Endpoints or Jobs in this project | `nebius ai endpoint list` shows the same problem. Sign in again, or ask for access |
| `RuntimeError: The sana endpoint is ERROR`, or `WaitTimeout` from `start_endpoint` | The Endpoint didn't start: no free GPU, the container failed, or the model didn't answer within 30 minutes | Read the Endpoint's logs in the console. `finally` stops it, and "Clean up" deletes it |
| `RuntimeError: The sana endpoint is STOPPED`, or a connection error from `generate_image` | Nebius took the spot GPU back, and the Endpoint stopped | Run again. If it keeps happening, use `pricing="on-demand"` in `start_endpoint` |
| `SSLError: CERTIFICATE_VERIFY_FAILED` from `generate_image` after the Endpoint is ready | `REQUESTS_CA_BUNDLE` points to a CA bundle without the public roots. `requests` in `gen.py` uses it; the library's readiness check doesn't | Add an empty `REQUESTS_CA_BUNDLE=` to `.env` and run the setup cell again, or add the public roots to that bundle |
| An `agent-...` Endpoint is `RUNNING` after the run ended | An interrupt during `create()` can finish creating it after `finally` ran, or a kernel restart lost `endpoints` | Run the "Clean up" cell |
| "Clean up" prints `still there after 600 s` | A delete or cancel takes longer than 10 minutes, or Nebius keeps refusing it | Run the cell again a few minutes later. If it stays, check `nebius ai endpoint list` or `nebius ai job list` |
| `AssertionError: Set BUCKET in .env`, a `ValidationError` about volumes, or `AccessError: The bucket ... was not found` | `BUCKET` is missing, has `s3://` in it, is misspelled, or is in another project | Set it to the bucket's name only, and check it with `aws s3 ls`. Nothing was created |
| `CalledProcessError` from `aws s3 cp` after the Job | The AWS CLI isn't set up for your bucket, or `BUCKET` is wrong | Set up the AWS CLI as in [1.4](../01-consistent-media-generation-on-serverless-gpus/04-serving-vs-batch.md#set-up-the-cli-and-the-bucket) |
| `RuntimeError: Job ... ended FAILED` | The script in the Job failed | Read why: `nebius ai job logs <job-id>` |
| The Job waits, then `ERROR` with `NotEnoughResources`; or `ended ERROR` after running a while | No free GPU; or the spot GPU was taken back twice | Try again later, or use `pricing="on-demand"` in `ns.Job(...)`, at the regular price |

## What bills

| Resource | Billed while |
| --- | --- |
| Endpoint | It's `RUNNING`, idle or not. Stopped: no compute, but mounted volumes still bill ([Stop and start](https://docs.nebius.com/serverless/maintenance/stop-start)). Nothing after you delete it |
| Job | Running. It stops by itself when the work is done, or at the 1-hour timeout. A Job created again after preemption bills again |
| Bucket | Stored data, all the time: the Job writes to `jobs/` |

Rates: [Nebius pricing](https://docs.nebius.com/compute/resources/pricing), [Object Storage pricing](https://docs.nebius.com/object-storage/resources/pricing).

**Clean up.** Run the notebook's "Clean up" cell, at the end, even after a failed run. It deletes every `agent-...` Endpoint and every Job of the run that hasn't ended, and waits until they're gone. Jobs that already ended stay: they don't bill, and their logs are still there. Then check in a terminal that nothing is `RUNNING`:

```bash
nebius ai endpoint list
nebius ai job list
```

## References

1. [`nebius-serverless`](https://mnrozhkov.github.io/nebius-serverless/) (library docs): `ns.Endpoint`, `ns.Job`, `wait()`, `stop()` and `start()`. Not an official Nebius product. Its [image agent example](https://github.com/mnrozhkov/nebius-serverless/tree/main/examples/agents/endpoints-image-agent) is this lesson's section 1 as a script.
2. [Serverless AI: stop and start](https://docs.nebius.com/serverless/maintenance/stop-start) (docs): what a stopped Endpoint keeps and what it bills.
3. [Serverless AI: jobs](https://docs.nebius.com/serverless/jobs/manage) (docs): create, check and cancel Jobs.
4. [Serverless AI: lifecycle](https://docs.nebius.com/serverless/lifecycle) (docs): the states an Endpoint and a Job go through.
5. [PydanticAI](https://pydantic.dev/docs/ai/) (framework docs): agents, tools, `ModelRetry` and event stream handlers.
6. [The `try` statement](https://docs.python.org/3/reference/compound_stmts.html#the-try-statement) (Python reference): when `finally` runs.

<!-- nav:start -->
[← Previous: 2.2 Creating the Media Agent](02-agent.md) · [Next: 2.4 Review Images Before Making a Video →](04-judge-loop.md)
<!-- nav:end -->
