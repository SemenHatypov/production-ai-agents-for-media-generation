## Homework 2: Media Agent

> [!NOTE]
> You need your Homework 1 idea and model, and lessons [2.1](../../../../02-multi-agent-media-workflows/01-environment-preparation.md) to [2.4](../../../../02-multi-agent-media-workflows/04-judge-loop.md). See [Module 2](../../../../02-multi-agent-media-workflows/README.md).
> Stop or delete every Endpoint and Job when you're done. A forgotten Endpoint bills while it's `RUNNING`.

In this homework, you turn your Homework 1 into an agent: it generates your media assets with a GPU tool, and a judge checks each asset before you keep it.

### Start from Homework 1

Use the same creative idea and the same model as in [Homework 1](../01-consistent-media-generation-on-serverless-gpus/homework.md). If you skipped it, pick an idea from its list and a model from the [Serverless AI Cookbook templates](https://github.com/nebius/serverless-ai-cookbook/blob/main/templates/README.md).

### Build the agent

1. **A GPU tool.** Run your model on a Serverless Endpoint the agent starts and stops, or in a Serverless Job, as in [2.3](../../../../02-multi-agent-media-workflows/03-gpu-tools.md). Your code sets the image, the GPU and the token; the agent only sends prompts.
2. **Generation.** The agent turns your idea into prompts and generates the assets with the tool.
3. **A judge.** A separate agent with its own instructions checks each asset against your criteria and returns `PASS`, or `RETRY` with what to fix, as in [2.4](../../../../02-multi-agent-media-workflows/04-judge-loop.md). On `RETRY`, the agent generates the asset again, up to a limit you set in code.
4. **A trace.** Print every tool call with `NamedCallback`, as in 2.2.

The judge sees the asset in a form a model can read: an image, a few frames of a video, or text about an audio asset, such as a transcript of speech.

### Requirements

* Your GPU tools run on a Serverless Endpoint or a Serverless Job.
* Nothing is left running when you're done: check with `nebius ai endpoint list` and `nebius ai job list`.

### Question 1

Which GPU tools did your agent use?

- Serverless Endpoint
- Serverless Job
- Both

### Question 2

What media did your agent generate? Name the kind of media and the model, for example "images with Sana".

### Question 3

What criteria does your judge check? List them.

## Learning in Public

Share your assets and one thing your judge caught, or missed, in a short post. Tag DataTalksClub and Nebius, and submit the post link with your homework. Don't share credentials, Endpoint tokens or bucket keys.

See the [learning in public guide](https://datatalks.club/docs/courses/zoomcamp-logistics/learning-in-public/) for more ideas.

### Example post for LinkedIn

```text
Completed Module 2 of Production AI Agents for Generative Media!

I turned my Homework 1 generator into an agent: it generates <media> on a serverless GPU,
and a separate judge checks each asset against <N> criteria before I keep it.

What surprised me: <one thing the judge caught, or missed>.

My code: <LINK>

@DataTalksClub @Nebius
```

## Submit the results

* Submit your results here: https://courses.datatalks.club/production-ai-agents-generative-media/homework/module2
* All questions are about your own run. Any honest answer counts.
