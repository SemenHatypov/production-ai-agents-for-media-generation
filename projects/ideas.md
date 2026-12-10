# Capstone ideas and problem-discovery prompts

Start with a task someone already does. Find out what media they need, what they start from and how they judge the result. For either track, run your project on Nebius Serverless AI and generate media. See the [capstone tracks and rubric](README.md).

## Standard project ideas

Give your agent one record and check the plan, GPU tool calls and outputs before you run a batch.

- Product ad studio. Use a shop owner's product photo and brief to generate a keyframe and a short video. Check that the product stays recognisable from frame to frame.
- Podcast production assistant. Use a producer's episode notes and approved quotes to generate cover art and a spoken teaser. Check that the teaser's claims match the notes.
- Video localisation. Use a trainer's lesson clip, transcript and target language to generate dubbed audio and a localised video intro. Check names, timing and pronunciation.
- Illustrated storybooks. Use an educator's story brief and target reading level to generate illustrations, narration and a short animated scene. Check that the main character looks consistent across the still and animated scenes.

## Research project ideas

Take a generation task and test one change against a baseline. Use the same input records for both runs so you can compare the results.

- Compare image models for product ads. Generate keyframes with a smaller and a larger model on the same briefs and hardware. Measure cost and latency per accepted keyframe, and track how often products stay recognisable.
- Generate the same storybook scenes with and without a trained style adapter (LoRA). Ask reviewers how often they recognise the same character across scenes and whether the images match the prompt.
- Check whether reviewing keyframes before animation saves GPU time. Generate clips from the same briefs with and without a keyframe quality check. Compare the cost per accepted clip, the acceptance rate and the number of GPU video jobs.

## Prompts to use with an AI assistant

Find a task to automate.

> Interview me one question at a time about work I know well. Ask who does the task, how often it happens, what inputs I can use and what image, audio or video they need. Then propose three problems. For each, name the audience, give an example input record and describe one output they would use. Mark assumptions I should check with someone who does the work.

Plan a Standard project.

> Help me turn [problem] into a Standard capstone. Suggest two GPU media models I could run on Nebius Serverless AI. Walk through one record from input to saved assets and tell me what the agent would check before accepting them. Identify where to save job state so I can resume a batch, and what I should measure as I scale up. Give me the smallest run I can try first.

Design a Research experiment.

> Help me turn [problem] into a Research capstone that generates media on Nebius Serverless AI. Suggest one hypothesis, a baseline, one change to test and a set of inputs to reuse in both runs. Propose a quality check and a cost or latency measure. Say what results would support the hypothesis and what could make the comparison misleading.

Save your audience, a sample input and a quality check in the [capstone proposal template](proposal-template.md). Bring your idea and any open questions to the [16 December Live Q&A](https://datatalks.club/events/475/production-ai-agents-live-qa-16-december-2026) at 17:00 CET.
