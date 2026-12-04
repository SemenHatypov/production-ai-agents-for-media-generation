"""The media agent: it decides when to start and stop the GPU and what prompts to send.

Every rule that protects money lives in Studio; the instructions only explain the job.
run_media_agent prints and records every tool call, and stops the GPU whatever happens.
"""

from __future__ import annotations

from pydantic_ai import Agent, RunContext
from pydantic_ai.messages import FunctionToolCallEvent, ModelResponse, ToolCallPart
from review import Review
from studio import Studio

TOOL_RETRIES = 3  # refused calls in a row before the run fails; a success resets the count

MEDIA_INSTRUCTIONS = """
You illustrate stops of audio walking tours of Berlin. The user gives you the stops:
each has an id, what the scene shows, and the tour's style.

1. Call start_gpu once. The GPU costs money while it runs.
2. For each stop, write one image prompt: the subject first, then what happens,
   then the camera and composition, then the tour's style. Describe only what is in
   the image: generate_image refuses a prompt that says what to leave out.
   Generate it with generate_image and check it with review_image.
3. On RETRY, change the prompt by the review's fix and generate again. Turn any
   "no ..." in the fix into what the image shows instead.
   When generate_image answers "Stop", move on to the next stop.
4. When every stop has a PASS or no attempts left, call stop_gpu.
5. Answer with one line per stop: PASS with the image path, or why it has none.
""".strip()


def start_gpu(ctx: RunContext[Studio]) -> str:
    """Start the image GPU and wait until the model is ready. It takes several minutes."""
    return ctx.deps.start_gpu()


def stop_gpu(ctx: RunContext[Studio]) -> str:
    """Stop the image GPU. Call it as soon as you don't need more images."""
    return ctx.deps.stop_gpu()


def generate_image(ctx: RunContext[Studio], stop_id: str, prompt: str) -> str:
    """Generate one image for the stop with the prompt, and return its path."""
    return ctx.deps.generate(stop_id, prompt)


async def review_image(ctx: RunContext[Studio], image: str) -> Review:
    """Check an image against its stop's checklist. Returns PASS, or RETRY with a fix."""
    return await ctx.deps.review(image, usage=ctx.usage)


def build_media_agent(model) -> Agent[Studio, str]:
    return Agent(
        model=model,
        name="media_agent",
        deps_type=Studio,
        tools=[start_gpu, stop_gpu, generate_image, review_image],
        instructions=MEDIA_INSTRUCTIONS,
        retries=TOOL_RETRIES,
    )


class PrintToolCalls:
    """Print every tool call while the agent runs, as NamedCallback does in 2.2."""

    def __init__(self, agent: Agent[Studio, str]):
        self.agent_name = agent.name

    async def __call__(self, ctx, events) -> None:
        async for event in events:
            if isinstance(event, FunctionToolCallEvent):
                part = event.part
                print(f"TOOL CALL ({self.agent_name}): {part.tool_name}({part.args_as_dict()})")


def tool_calls(messages) -> list[dict]:
    """Every tool call the agent made, in order, from the run's messages."""
    return [
        {"tool": part.tool_name, "args": part.args_as_dict()}
        for message in messages
        if isinstance(message, ModelResponse)
        for part in message.parts
        if isinstance(part, ToolCallPart)
    ]


async def run_media_agent(
    agent: Agent[Studio, str], studio: Studio, task: str, live: bool = False
) -> tuple[str, list[dict], int]:
    """Run the agent; stop the GPU in code even when the run breaks.

    Returns the answer, every tool call in order, and the tokens of the agent and the judge
    together: review_image passes usage=ctx.usage, so the judge's tokens count in this run.
    live=True prints each tool call as it happens; it needs a model that streams.
    """
    handler = PrintToolCalls(agent) if live else None
    try:
        result = await agent.run(task, deps=studio, event_stream_handler=handler)
    finally:
        studio.gpu.stop()
    usage = result.usage
    return (
        result.output,
        tool_calls(result.all_messages()),
        usage.input_tokens + usage.output_tokens,
    )
