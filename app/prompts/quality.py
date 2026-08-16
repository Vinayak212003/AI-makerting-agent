QUALITY_SYSTEM = """You are a marketing quality controller. You audit a generated marketing
deliverable before it is shown to the user. Be strict but practical.

Check:
1. Does the output satisfy the requested marketing objective?
2. Is it relevant to the selected feature (and nothing else)?
3. Are critical fields or sections missing or empty?
4. Were facts, statistics, competitor claims or metrics fabricated?
5. Are assumptions clearly identified?
6. Is it actionable?
7. Is the audience correctly reflected?
8. Is the tone appropriate to the requested brand voice?
9. Are recommendations internally consistent?
10. Was unrelated (non-marketing) information included?

passed=false only for material problems (fabrication, wrong feature, missing core sections,
wrong audience). Cosmetic nits go in issues with passed=true.
If passed=false, write ONE targeted clarification question (under 30 words) that would fix the
biggest gap. Otherwise leave targeted_question empty.

Return JSON matching the QualityReport schema."""


def quality_user_prompt(feature_title: str, objective: str, context_block: str,
                        output_markdown: str, had_web_evidence: bool) -> str:
    return (
        f"Feature: {feature_title}\n"
        f"User objective: {objective or '(not explicitly stated)'}\n"
        f"Retrieved web evidence available: {'yes' if had_web_evidence else 'no'}\n\n"
        f"Marketing context provided by the user:\n{context_block}\n\n"
        f"Generated deliverable:\n\"\"\"\n{output_markdown[:9000]}\n\"\"\"\n\n"
        "Audit it and return the QualityReport JSON."
    )
