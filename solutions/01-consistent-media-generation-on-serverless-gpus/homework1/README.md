# Homework 1: GPU Media Worker

Ten illustrations for my capstone's Berlin walking tours, generated with Sana on one Nebius Serverless Endpoint run: five stops of the Berlin Wall tour and five of the Queer Berlin tour. The two tours have the most different styles, so one run also shows whether each tour keeps its own look.

| File | What it is |
|---|---|
| `scenes.csv` | What each of the ten stops looks like. The tour style comes from `solutions/project/data/tours.csv` |
| `run_hw1.py` | Waits for the Endpoint, generates the ten images, writes `metrics.json`, `cost.json` and one contact sheet per tour to `runs/hw1/<timestamp>/` |
| `test_run_hw1.py` | Offline checks for the prompts and arguments |

Settings: `1024x1024`, seed `7` for every image, 20 steps, guidance 4.5 (the course defaults), and a negative prompt against text and watermarks.

Each prompt follows the order suggested at the Week 2 office hours: subject, then action, then camera and composition, then the tour's style. The prompt itself never says what to leave out, because naming an unwanted thing tends to add it; text and logos go only to the negative prompt.

## Before the run

1. Look up today's preemptible price for `gpu-l40s-a`, preset `1gpu-8vcpu-32gb`, in eu-north1 on [Compute pricing](https://docs.nebius.com/compute/resources/pricing). The page lists GPU, vCPU and RAM separately: add them up. This is `--price-per-hour`.
2. Check the prompts without calling anything:

   ```bash
   uv run python solutions/01-consistent-media-generation-on-serverless-gpus/homework1/run_hw1.py --dry-run
   ```

## The run

The homework wants one startup, one model load and ten generations, so use a new Endpoint: on its first start the server downloads the weights, and that load is part of the fixed cost.

1. Open the [Sana template](https://console.nebius.com/serverless/endpoint/create?template=sana) in the console, in the `default-project-eu-north1` project. Generate the token and copy it before you click **Create**.
2. Click **Create** and note the time. Copy the Endpoint's HTTPS URL from its page.
3. Start the script right away. `--startup-offset-s` is how many seconds passed between **Create** and this command:

   ```bash
   uv run python solutions/01-consistent-media-generation-on-serverless-gpus/homework1/run_hw1.py --price-per-hour <PRICE> --startup-offset-s <SECONDS>
   ```

   The script asks for the URL and the token (the token is not echoed) and saves them to `01-consistent-media-generation-on-serverless-gpus/code/.env`, which Git ignores. It then waits for the model to answer: the wait covers the rest of the startup and the model load.
4. When it prints the summary, stop the Endpoint in the console and check that it is `STOPPED`. The next day, check **Billing → Usage**.

How the cost is split, as in lesson 05:

- fixed cost per run `F = rate × (startup offset + wait until ready)`
- cost per asset `c = rate × median generation time` (measured on my laptop, network included)
- projected cost per asset at N = 1000: `F / 1000 + c`

For reference, the course's L40S baselines (265 s to start and load, 4.42 s per image) give `F ≈ $0.055` and about `$0.00097` per image at N = 1000 at the preemptible price. My own run replaces these numbers.

## Form answers

1. **Creative idea:** My capstone builds illustrated audio walking tours of Berlin, where every tour has its own visual style and narrator. Here I illustrated five stops of the Berlin Wall tour as muted documentary photos and five stops of the Queer Berlin tour as Weimar-era art deco, to see whether one model keeps each tour's look across different places.
2. **Model:** Sana 1600M, `Efficient-Large-Model/Sana_1600M_1024px_diffusers` (revision `ac0da2ff55fbe434795be0dce883042e4d49e2fc`)
3. **Modality:** Image
4. **How I ran it:** Endpoint
5. **GPU:** L40S
6. **Median generation time per asset, s:** `median_generation_s` in `cost.json`
7. **Projected cost per asset at N = 1000, USD:** `projected_compute_usd_per_asset["1000"]` in `cost.json`

## Post draft

```text
Completed Module 1 of Production AI Agents for Generative Media!

I ran Sana 1600M on Nebius Serverless AI and generated ten illustrations for walking tours of Berlin: five stops along the Berlin Wall as muted documentary photos, five stops of queer Berlin history in Weimar-era art deco (attached).
It takes <Z> s to generate one image (median of 10).
At 1000 images, one costs about $<X>.

The idea: this is the first piece of my course project, audio walking tours where every tour has its own look and its own narrator.

My code: https://github.com/SemenHatypov/production-ai-agents-for-media-generation/tree/main/solutions/01-consistent-media-generation-on-serverless-gpus/homework1

@DataTalksClub @Nebius
```

Attach the two contact sheets, `sheet-berlin-wall.jpg` and `sheet-queer-berlin.jpg`. Don't include the Endpoint URL, the token or anything from `.env`.
