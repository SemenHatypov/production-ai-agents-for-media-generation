Build a project that generates media on Nebius Serverless AI. Choose Standard to build a working system using the course modules, or Research to answer a question through an experiment.

Explore the [project ideas](https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/main/projects/ideas.md). The [proposal template](https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/main/projects/proposal-template.md) is optional. You submit your finished project on the course platform.

## Standard requirements

- A multimodal agent with at least two tools and two GPU media models.
- Asynchronous GPU jobs with IDs and saved state. Show that an interrupted run resumes without repeating finished work.
- A batch of 100 input records for images and audio or 10 for video. Store the generated media in object storage.
- An evaluation against human-labelled examples. Compare your judge's verdicts with those labels and report a quality baseline.
- A trace per input and a report on success rate, p95 time per asset, and cost per accepted asset. Set a service level objective (SLO) and check whether the run meets it.
- Public source code under the MIT licence. Show how to configure the model API and the object store. The course examples use an OpenAI-compatible API for LLM calls and an S3-compatible API for object storage.

An input record is one item you process, such as a product that needs an ad. A record could include a product ID, its name, a photo URL and a brief. Put the inputs in a CSV or JSONL file with a unique ID per item. Include a sample that reviewers can run.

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

After the submission deadline, the platform assigns you three other projects to review. Open each submitted commit, use the [Standard evaluation criteria](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project-criteria) or the [Research evaluation criteria](#research-evaluation-criteria) for its track, and write feedback that explains your scores. Other participants review your project in the same way. Complete your reviews by the deadline for the attempt you chose.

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

See the [Standard evaluation criteria](https://datatalks.club/courses/production-ai-agents-generative-media/2026/project-criteria) or the [Research evaluation criteria](#research-evaluation-criteria). Both tracks use the same [Sharing your project criterion](#sharing-your-project).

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

<a name="presentation-and-learning-in-public"></a>

#### Sharing your project

* 0: The participant has not published a post or write-up about the project.
* 1: The participant published a post about the project on social media.
* 2: The participant published a detailed blog post about the project and shared a link to it on social media.

If you share your project publicly, include the links in your submission. Tell readers what you made, how you built or tested it and what you learned. Show sample outputs and link to your repository.
