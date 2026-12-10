# Homework 2: Media Agent

My Homework 1 generator, turned into an agent with a judge. The agent illustrates the same ten Berlin walking-tour stops with Sana: it starts a GPU Endpoint, writes a prompt per stop, generates the image and sends it to a separate judge. On `RETRY` it changes the prompt by the judge's fix and generates again. Then it stops the Endpoint.

| File | What it is |
|---|---|
| `criteria.csv` | What the judge must see in each stop's image |
| `briefs.py` | One brief per stop: the Homework 1 scene, the tour style and the judge's checklist |
| `review.py` | The judge: a separate agent that returns a typed `Review`, `PASS` or `RETRY` with a fix |
| `studio.py` | The rules around the GPU and the judge, in code |
| `gpu.py` | The spot L40S Sana Endpoint, and a fake GPU for runs without credits |
| `media_agent.py` | The agent, its four tools and the run that stops the GPU whatever happens |
| `run_hw2.py` | The command line: runs everything and saves the results to `runs/hw2/<timestamp>/` |
| `golden/cases.csv`, `golden/sources.csv` | The judge's test set: real photos with known verdicts, and their authors and licences |
| `judge_eval.py` | Runs the candidate judge models on the test set and picks one, as in lesson 2.4 |
| `test_hw2.py`, `test_run_hw2.py`, `test_judge_eval.py` | Offline tests with scripted models: no GPU, no Token Factory |

## How it works

The agent has four tools: `start_gpu`, `generate_image(stop_id, prompt)`, `review_image(image)` and `stop_gpu`. It decides when to start and stop the GPU and what to write in the prompts. Everything that costs money or carries credentials is set in code: the container image, the GPU (`gpu-l40s-a`, spot), the token, the seed and the size.

The rules that protect money live in `studio.py`, not in the prompt:

- no image without a running GPU;
- no prompt that says what to leave out ("no text", "without people"): Sana follows negations badly, and the negative prompt already covers text, logos and faces. The refused prompt costs no attempt, and the agent may rewrite it up to 3 times in a row;
- at most 3 attempts per stop, and none after a stop has a `PASS`;
- one review per image: asking the judge again returns the saved verdict, not a second vote;
- only an image the judge passed counts as accepted, whatever the agent's answer says;
- the run stops the Endpoint in `finally` and then deletes it, even when the agent breaks.

The judge is a separate agent with its own instructions and one pinned model, as in lesson 2.4. A `RETRY` must name the problems and a fix, or the answer is refused and the judge is asked again.

## The judge's criteria

For every stop, the judge gets the image and a checklist:

1. **Must show:** the landmark's key features from `criteria.csv`, for example a red-brick bridge with arches, two towers and a yellow train for the Oberbaum Bridge.
2. **Style:** the image looks like the tour's style, for example a muted documentary photograph for the Berlin Wall tour or a Weimar-era art deco illustration for Queer Berlin.
3. **Must not show:** readable text, letters or signs; logos or watermarks; a face in close-up.

## Testing the judge

Before the judge decides which images to keep, I tested it on images with known verdicts, as in lesson 2.4. Without GPU credits, the test set is 18 Wikimedia Commons photos of the stops and variants of them: a muted documentary look, and a small signature in a corner. Each case pairs one image with one stop's checklist and the verdict a careful judge should give:

- details missing: the memorial's watchtower without the rusted rods, the rods without the wall, the chapel from inside;
- the wrong style: sunny colour photos, a night photo, photos for the art deco Queer Berlin tour;
- text: Checkpoint Charlie's signs, the Reichstag's inscription, an advertising banner, a signature in the corner;
- the wrong place: the Oberbaum Bridge checked as the Wall Memorial, and the Riksdag in Stockholm as the Reichstag.

```bash
uv run python solutions/02-multi-agent-media-workflows/homework2/judge_eval.py
```

The photos aren't in git: the script downloads 1024 px previews to `runs/hw2-golden/` and saves each model's verdicts there. It ranks the models as the lesson does: the fewest false acceptances, then the most right answers, then the fewest tokens.

| Model | Right | False acceptances | False rejections | Tokens |
|---|---|---|---|---|
| `zai-org/GLM-5.3-Flash` | 18/18 | 0 | 0 | 53,669 |
| `MiniMaxAI/MiniMax-M3.1-Flash` | 17/18 | 0 | 1 | 47,347 |
| `nvidia/Nemotron-3.5-Super-VL` | 17/18 | 1 | 0 | 43,431 |

So the judge is `zai-org/GLM-5.3-Flash`, the default in `run_hw2.py`. This is one run, and verdicts can change between runs.

What the test taught me:

- My labels were wrong twice. All three models said `RETRY` for the Reichstag because of its inscription, and at full size "DEM DEUTSCHEN VOLKE" is readable. Two said `RETRY` for the Oberbaum Bridge because of lettering on a building at the edge and traffic signs. I looked at the images and relabelled both.
- A real photo of Berlin almost never passes "no readable text, letters or signs". Only one case expects `PASS`, so this set measures false acceptances well and false rejections poorly. Homework 1's Sana images will add the `PASS` cases.

## Before the run

1. Put the Token Factory key in `02-multi-agent-media-workflows/code/.env` as `NEBIUS_API_KEY=...`. Git ignores this file.
2. Check the task and the checklists without calling anything:

   ```bash
   uv run python solutions/02-multi-agent-media-workflows/homework2/run_hw2.py --dry-run
   ```

3. Try the agent and the judge without a GPU. The fake GPU draws grey placeholders, so the judge should answer `RETRY`, and the run shows the attempt cap at work:

   ```bash
   uv run python solutions/02-multi-agent-media-workflows/homework2/run_hw2.py --fake-gpu --stops wall-01
   ```

   With Homework 1's images, `--fake-gpu runs/hw1/<timestamp>` replays them instead.

## The run

Needs the AI Cloud credits and a `nebius` CLI profile for `default-project-eu-north1`.

```bash
uv run python solutions/02-multi-agent-media-workflows/homework2/run_hw2.py --price-per-hour <PRICE>
```

`<PRICE>` is the spot price per hour of `gpu-l40s-a` with `1gpu-8vcpu-32gb`, as in Homework 1. The script prints every tool call. When it ends, check that nothing is left:

```bash
nebius ai endpoint list
```

It saves to `runs/hw2/<timestamp>/`:

- the images, `<stop>-<attempt>.png`;
- `reviews.json`: each image's prompt, generation time and verdict, with the problems and the fix;
- `trace.json`: every tool call in order;
- `summary.json`: the accepted images, the share rejected, the GPU time and its cost, and the tokens of the agent and the judge.

## Form answers

1. **GPU tools:** Serverless Endpoint
2. **Media:** images with Sana 1600M
3. **Criteria:** the stop's landmark features are clearly visible; the image matches the tour's style; no readable text, letters or signs; no logos or watermarks; no face in close-up

## Post draft

```text
Completed Module 2 of Production AI Agents for Generative Media!

I turned my Homework 1 generator into an agent: it illustrates Berlin walking-tour stops with Sana on a serverless GPU,
and a separate judge checks each image against 3 criteria before I keep it: the landmark, the tour's style, and no text or close-up faces.

What surprised me: <one thing the judge caught, or missed>.

My code: https://github.com/SemenHatypov/production-ai-agents-for-media-generation/tree/main/solutions/02-multi-agent-media-workflows/homework2

@DataTalksClub @Nebius
```
