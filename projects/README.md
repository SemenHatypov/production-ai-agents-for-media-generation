# Capstone project

Build a project that generates images, audio or video on Nebius Serverless AI. Publish the code and document what you built so someone else can review it.

## Choose a track

- [Standard](#standard-requirements): Build a working media generation system that applies the course modules.
- [Research](#research-requirements): Run an experiment to answer a question about media generation.

The [project ideas](ideas.md) can help you choose a problem for either track. Use the [optional proposal template](proposal-template.md) to sketch your idea or ask for feedback in Slack. You can change your idea as you work. The platform collects your finished capstone.

## Standard requirements

- Build a multimodal agent with at least two tools and at least two GPU media models.
- Run the GPU workload on Nebius Serverless AI. Use asynchronous jobs with IDs and saved state. Show that you can interrupt a run and resume without repeating finished work.
- Process a batch of 100 input records for images and audio or 10 for video. Store the generated media in object storage.
- Evaluate quality against human-labelled examples. Compare your judge with those labels and report a baseline.
- Trace each run and report its success rate, p95 time per asset and cost per accepted asset. Set a service level objective (SLO) and check whether your run meets it.
- Document how to call the model APIs and connect to object storage.
- Publish the source code under the MIT licence.


## Research requirements

Use media generation to answer a focused question. For example, can you reduce the cost of making a product video while keeping the product recognisable?

- State the question and your hypothesis. Explain what you would change based on the result.
- Pick a baseline and one change to test. Run both on the same inputs and explain any differences you could not control.
- Generate at least one type of media on Nebius Serverless AI. Explain why your sample is large and varied enough to test the hypothesis. Include sample outputs from both runs.
- Define how you judge quality before comparing the runs. Report quality and at least one measure of cost, latency or GPU memory.
- Publish your code, input data or a reproducible sample, run instructions and results. Explain what you learned, what remains uncertain and what you would do next.

Research does not require the Standard agent architecture, two GPU models, or the Standard batch size. Use those elements if they help answer your question. An experiment can earn full points even when the change makes no improvement.

## Peer review

Choose a submission attempt for your track and submit your public GitHub repository and the commit you want reviewed. State your track in your repository README and point reviewers to the run instructions and evidence.

After the submission deadline, the platform assigns you three other projects to review. Open each submitted commit, use the [project evaluation criteria](#project-evaluation-criteria) for its track, and write feedback that explains your scores. Other participants review your project in the same way. Complete your reviews by the deadline for the attempt you chose.

Complete your assigned reviews and earn the minimum total project score to pass. Each attempt uses the evaluation criteria for its track.

## Submission dates

| Track | Attempt | Submit by | Review three projects by |
| --- | --- | --- | --- |
| Standard | [Capstone Project (Attempt 0)](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/capstone0) | 7 Jan 2027 | 12 Jan 2027 |
| Standard | [Capstone Project (Attempt 1)](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/project-attempt-1) | 15 Jan 2027 | 22 Jan 2027 |
| Standard | [Capstone Project (Attempt 2)](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/project-attempt-2) | 29 Jan 2027 | 5 Feb 2027 |
| Research | [Research Project (Attempt 0)](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/research-attempt-0) ([evaluation criteria](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/research-attempt-0/criteria)) | 7 Jan 2027 | 12 Jan 2027 |
| Research | [Research Project (Attempt 1)](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/research-attempt-1) ([evaluation criteria](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/research-attempt-1/criteria)) | 15 Jan 2027 | 22 Jan 2027 |
| Research | [Research Project (Attempt 2)](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/research-attempt-2) ([evaluation criteria](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project/research-attempt-2/criteria)) | 29 Jan 2027 | 5 Feb 2027 |

All deadlines are at 23:59:59 UTC.

## Project evaluation criteria

Focus on the criteria that best fit your project. What counts is the total score for your track. We will set the minimum score for a certificate after reviewing how scores are distributed across peer-reviewed projects. We expect well-executed projects with an interesting problem or research question to meet that threshold.

- [Standard evaluation criteria](#standard-evaluation-criteria)
- [Research evaluation criteria](#research-evaluation-criteria)

### Standard evaluation criteria

Reviewers score 11 criteria from 0 to 2, up to 22 points. You should use at least 2 our of 3 media types.

#### Problem description

* 0: Problem is not described
* 1: Problem is described but shortly or not clearly
* 2: Problem is well described and it's clear what the problem the project solves

#### End-to-End System on Nebius Serverless AI

* 0: There is no working end-to-end system that takes records in and produces media out on Nebius Serverless AI.
* 1: A working pipeline runs on Nebius Serverless AI, but the batch is incomplete (fewer records than required, or only part of the path works).
* 2: A production multimodal system runs on Nebius Serverless AI: records in, media out, and a batch of 100 image and audio records, or 10 video records.

#### Agent

* 0: There is no agent, or only a single blocking script with no tools.
* 1: There is an agent, but it has fewer than two tools, or it does not orchestrate GPU work.
* 2: An agent with at least two tools orchestrates long-running GPU jobs, with job IDs and persisted state, not only blocking calls.

#### Image generation

* 0: The project uses no GPU image model.
* 1: The project uses a GPU image model, but the run has no generated images in object storage.
* 2: The project uses a GPU image model to generate images for the run and saves them in object storage.

#### Audio generation

* 0: The project uses no GPU audio model.
* 1: The project uses a GPU audio model, but the run has no generated audio in object storage.
* 2: The project uses a GPU audio model to generate audio for the run and saves it in object storage.

#### Video generation

* 0: The project uses no GPU video model.
* 1: The project uses a GPU video model, but the run has no generated videos in object storage.
* 2: The project uses a GPU video model to generate videos for the run and saves them in object storage.

#### Cost

* 0: There is no cost report.
* 1: A cost figure is present, but it has no per-asset or per-request breakdown.
* 2: A cost report explains the cost per asset or per request.

#### Reliability

* 0: Failures and interruptions are not handled.
* 1: There is some retry or error handling, but a killed run cannot resume without redoing finished work.
* 2: A killed run resumes without redoing finished work.

#### Observability

* 0: There are no traces, metrics or logs.
* 1: Some logs or metrics exist, but there is no per-request trace.
* 2: Each request has a trace that answers why this cost and why this long, plus metrics, logs and a dashboard.

#### Reproducibility

* 0: The run cannot be repeated from the repository.
* 1: The code is public, but versions, prompts or inputs are not pinned enough to replay the run.
* 2: The public MIT repository includes pinned versions, inputs, and instructions to reproduce the run, including how to configure the model API and object storage.

<a name="presentation-and-learning-in-public"></a>

#### Sharing your project

* 0: The participant has not published a post or write-up about the project.
* 1: The participant published a post about the project on social media.
* 2: The participant published a detailed blog post about the project and shared a link to it on social media.

If you share your project publicly, include the links in your submission. Tell readers what you made, how you built or tested it and what you learned. Show sample outputs and link to your repository.

### Research evaluation criteria

This is our first time running the Research track. The evaluation criteria are a draft. Share what you want to test, how you would measure it, and which criteria are unclear or hard to apply in [#course-ai-mediagen](https://app.slack.com/client/T01ATQK62F8/C0CEG1BUDKL). We will use your feedback to adjust the criteria to fit the kinds of experiments you want to run.

Reviewers award 0, 2 or 4 points for each of the five experiment criteria. Running the experiment on Nebius Serverless AI and sharing your project are each worth up to 2 points. The maximum is 24 points.

#### Question and hypothesis

* 0: The submission does not state a research question or a hypothesis.
* 2: The submission gives a question or hypothesis, but it is unclear how to test it or what decision it informs.
* 4: The submission states a testable hypothesis and explains the practical decision its results inform.

#### Baseline and comparison

* 0: The submission provides no baseline or comparison.
* 2: The submission compares two runs, but differences in inputs or settings make the tested change hard to isolate.
* 4: Both runs use the same inputs. The submission isolates the tested change and explains any confounding differences.

#### Executed experiment

* 0: The submission provides no evidence of a media generation experiment.
* 2: The submission shows an experiment, but it lacks example outputs from one run or an explanation of how the sample was chosen.
* 4: The submission shows both runs and example media outputs from each, and explains how the sample was chosen.

#### Measurements

* 0: The submission reports no measurements for the comparison.
* 2: The submission reports some measurements, but omits quality or a resource measure, or gives no comparable results for both runs.
* 4: The submission reports quality and at least one measure of cost, latency or GPU memory, and shows the results for each run.

#### Reproducibility and conclusions

* 0: The submission provides neither reproducible experiment material nor conclusions based on results.
* 2: The repository or conclusions are incomplete. A reviewer is missing inputs, settings, instructions or an explanation of the experiment's limits.
* 4: The public repository includes the inputs or a reproducible sample, pinned settings and run instructions. The conclusions follow from the evidence and explain its limits.

#### Running the experiment on Nebius Serverless AI

* 0: The submission does not show a media generation run on Nebius Serverless AI.
* 2: The submission shows a run that generated media for the experiment on Nebius Serverless AI and identifies the Job or Endpoint used.

#### Sharing your project

* 0: The participant has not published a post or write-up about the project.
* 1: The participant published a post about the project on social media.
* 2: The participant published a detailed blog post about the project and shared a link to it on social media.
