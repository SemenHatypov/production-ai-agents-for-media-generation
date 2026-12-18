# Homework 3: Factory Scale Challenge, prepared

[The assignment](../../../cohorts/2026/homework/03-batch-media-generation-at-scale/homework.md):
one illustration for each of 200 orders on Spot GPUs, an interrupted group recovered without
redrawing saved pictures, and a judge review of every picture.

Status: everything that runs without AI Cloud credits is done. The orders, limits, judge brief and
cost estimate are ready. The GPU run waits for the credits.

## The idea

A Berlin winter storybook, tied to the capstone's Berlin walking tours. Each child plays with the
first gift on their wishlist at a Berlin spot in the snow:

> Whimsical children's storybook illustration in soft watercolor and ink. A 7-year-old child
> happily playing with a telescope on a snowy hill in Volkspark Friedrichshain, with sledge tracks
> behind, on a snowy winter afternoon in Berlin. They are shown full body in the middle of the
> picture, smiling, with the gift clearly visible in their hands or right beside them. Warm golden
> light, gentle falling snow, rounded friendly shapes, cozy pastel colors.

The rules behind the prompts:

* **Only what the picture shows.** The worker's Sana has no negative prompt, and Homework 2
  showed that image models follow "no ..." badly. `orders.py` refuses a prompt with a negation.
* **One gift per picture.** Many wishlists list three or four things. The picture shows the first,
  and the `gift` column carries it to the judge. The homework's sample brief passes the whole
  wishlist, which would make the judge ask for gifts the prompt never drew.
* **Gifts a picture can show.** Items like "filament", "design software" or "tracks" are rewritten
  as things a child holds, such as "a 3D printer with bright spools of filament". "Lego set"
  becomes "a set of building bricks", so no brand reaches the judge's "no logos" rule.
* **Spots with little signage.** Eight Berlin spots (Tiergarten, Landwehr Canal, Tempelhofer Feld
  and others), picked so that "Must not show: lettering or logos" stays reachable. Each order ID
  always gets the same spot.
* **Age words.** Toddler up to 3, child up to 12, teenager from 13: the 200 orders run from 1 to 18.

## Files

| File | What it does |
|---|---|
| `orders.py` | Builds `orders.csv` from the course's [200 orders](../../../examples/mediafactory/data/kids.csv) and checks it with the worker's own `load_kids` |
| `orders.csv` | 200 rows: the course columns plus `wish`, `greeting`, `prompt` for the worker and `gift`, `scene` for the judge |
| `plan.py` | Groups, limits and the cost estimate; refuses a plan whose worst case breaks the budget |
| `plan.json` | The saved plan, with the order IDs of each group |
| `test_hw3.py` | 29 offline tests |
| `summary.json` | The homework's summary template, filled in honestly: the run hasn't happened yet, so nothing was generated or spent. Replace it with the real run's summary |

```bash
uv run python solutions/03-batch-media-generation-at-scale/homework3/orders.py
uv run python solutions/03-batch-media-generation-at-scale/homework3/plan.py
cd solutions/03-batch-media-generation-at-scale/homework3 && uv run python -m pytest -q
```

## Limits, chosen before launch

| Limit | Value | Why |
|---|---|---|
| Groups | 4 groups of 50, one at a time on one Spot GPU | Each fresh Job spends about 400 s starting and loading Sana and then about 1 s per picture (lesson 3.3). Fewer, bigger groups pay that startup fewer times |
| Job timeout | 20 min on every Job, the replacement included | A group of 50 needs about 7.5 min |
| Budget | $2.00 | Worst case, all 5 Jobs to their timeout plus 200 reviews: $1.45 at $0.85/h |
| Deadline | 120 min from the first submission | Expected about 37 min of Job time plus waits |
| Minimum pass rate | 50% cumulative PASS, checked after each group | Lesson 3.3 passed 12 of 25 on its own checklist. Below the floor, stop and report how far the run got |

Expected cost: about **$0.56**, of which $0.52 is GPU and $0.04 is judge. These figures use the
lesson 3.3 Spot price of $0.85/h (30 Nov 2026). Homework 2 quoted $2.07/h for an H100 Spot VM, and
at that price the worst case is over $2.00, so `plan.py` refuses it. Check the
[Spot prices](https://docs.nebius.com/signup-billing/spot-prices) before launch and pass the current
price with `--spot-usd-per-hour`.

## The run, once credits arrive

1. **Check the account.** In the 3.1 notebook run **Check your account** and confirm the bucket,
   the project (`default-project-eu-north1`) and one free preemptible VM under
   **Administration → Limits → Quotas**. Check that the judge model is available (already done:
   `google/gemma-3-27b-it` on 17 Dec 2026).
2. **Submit the groups one at a time** with `SpotBatch.submit(group_name, rows)`, using the rows of
   `orders.csv` and the group names in `plan.json`. Every Job gets `--preemptible
   --follows-spot-price` and a 20 min timeout.
3. **Interrupt one group.** After 5 PNGs of `orders-051-100` reach the bucket, cancel the Job and
   wait for it to stop. Save the IDs with a complete, readable PNG and their SHA-256 fingerprints,
   as lesson 3.2 does.
4. **Replace it.** Submit the other 45 IDs as a new group with the same timeout. From its
   illustration timings, read which IDs it actually drew. An ID on both lists counts as a redraw.
   Check that the 5 original fingerprints didn't change.
5. **Review.** Create the judge once with `live_judge()`. For each saved picture, call
   `review_picture(..., brief=judge_brief(order))` with the brief from `orders.py`. After each
   group, compare the cumulative PASS share with the 50% floor.
6. **Summarize.** Fill in the homework's `summary.json`: the elapsed time from the first submission
   to the final outcome, including waits; the GPU cost of every Job, the interrupted one and the
   replacement included; and the review fees.
7. **Clean up.** No active Jobs. Check **Billing → Usage** the next day.

Form answers come from `summary.json`: elapsed minutes, peak parallel Jobs (1), total cost, and
redrawn pictures (target 0).
