"""Live crossings use the same three-scene contract as the published editions."""

from .collision import Evidence, generate, validate, edit


def discover(first, second, question):
    evidence = Evidence.of(first, second)
    reply = generate(first, second, question, 2)
    items, _ = validate(evidence, reply.text, reply.usage.prompt_tokens, 2)
    if not items:
        return None
    items, review = edit(evidence, items[:1], question)
    if not items:
        return None
    lead = items[0]
    lead["review_tokens"] = review.usage.prompt_tokens
    return dict(
        status="ready",
        items=items,
        idea=lead["idea"],
        sources=lead["sources"],
        tokens=lead["tokens"],
        discovery=dict(
            hinge=lead["question"], challenge=lead["challenge"], next=lead["next"]
        ),
    )
