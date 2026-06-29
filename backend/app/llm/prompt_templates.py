"""
Prompt templates for AI-generated code explanations.

All LLM prompts are defined here. Provider implementations import
build_explanation_prompt() and pass its output directly to the LLM.

Design rules:
  - Prompts must produce structured, educational output.
  - Prompts must be language-aware.
  - Output must render cleanly as plain text in the frontend.
  - Keep total prompt token count reasonable: code + trace summary < 2000 tokens.
"""

from __future__ import annotations

import json


# ── Trace summarization ────────────────────────────────────────────────────────

def _summarize_trace(trace: list[dict], max_steps: int = 15) -> str:
    """
    Convert an execution trace to a compact human-readable summary.

    We do not send the full trace to the LLM — it would be too long
    and most of the information is redundant. Instead, extract:
      - First N steps
      - Final variable state
      - All captured output lines
    """
    if not trace:
        return "No execution steps recorded."

    lines = []

    # Show first max_steps steps
    for i, step in enumerate(trace[:max_steps]):
        line_num = step.get("line", "?")
        code_line = step.get("code", "").strip()
        explanation = step.get("explanation", "")
        output = step.get("output")
        entry = f"  Step {i + 1} (line {line_num}): {code_line}"
        if explanation:
            entry += f"\n    → {explanation}"
        if output:
            entry += f"\n    Output: {output}"
        lines.append(entry)

    if len(trace) > max_steps:
        lines.append(f"  ... ({len(trace) - max_steps} more steps)")

    # Final variable state
    last_step = trace[-1]
    final_vars = last_step.get("variables", {})
    if final_vars:
        var_summary = ", ".join(f"{k}={v!r}" for k, v in list(final_vars.items())[:8])
        if len(final_vars) > 8:
            var_summary += f" ... ({len(final_vars) - 8} more)"
        lines.append(f"\n  Final state: {{{var_summary}}}")

    # All output
    all_output = [
        step.get("output")
        for step in trace
        if step.get("output")
    ]
    if all_output:
        lines.append(f"\n  Program output:\n    " + "\n    ".join(all_output))

    return "\n".join(lines)


# ── Main prompt builder ────────────────────────────────────────────────────────

def build_explanation_prompt(
    code: str,
    trace: list[dict],
    complexity: str,
    language: str,
) -> str:
    """
    Build the full prompt string to send to the LLM.

    This is called by every provider. Changing this function changes
    what all providers receive.
    """
    step_count = len(trace)
    trace_summary = _summarize_trace(trace)
    language_label = language.capitalize() if language else "Python"

    prompt = f"""You are an expert computer science tutor explaining code to a student who is learning to program.

The student has just visualized the following {language_label} code step-by-step:

--- CODE ---
```{language}
{code}
```

--- EXECUTION SUMMARY ---
Total steps: {step_count}
Estimated time complexity: {complexity}

{trace_summary}

--- YOUR TASK ---
Provide a clear, structured explanation with these four sections:

1. WHAT IT DOES
   One to three plain-English sentences describing what this code accomplishes overall.
   Avoid restating the variable names verbatim — explain the purpose.
2. HOW IT WORKS (Step by Step)
   Walk through the key algorithmic steps. Focus on the logic, not every single
   variable assignment. Use bullet points.
3. COMPLEXITY EXPLAINED
   Explain why the complexity is {complexity} in simple terms a beginner can understand.
   Use a concrete analogy if it helps.
4. WATCH OUT FOR
   One specific edge case, potential bug, or common mistake related to this code.
   If the code looks correct, mention one thing a beginner might misunderstand.

Rules:
- Write beautifully formatted Markdown. Use `###` for the headers of the 4 sections above.
- Use `**bold**` text to highlight key concepts or variable names.
- Keep each section concise. The whole response should be 200-350 words.
- Do not repeat the source code back verbatim.
- Do not start with "Great question!" or similar filler phrases.
- Respond ONLY with the four sections above. No preamble.
    """
    return prompt.strip()


def build_step_explanations_prompt(
    code: str,
    trace: list[dict],
    language: str,
) -> str:
    """
    Build a prompt that asks the model to explain every execution step.

    The model must return valid JSON only:
        {
          "step_explanations": [
            {"step_index": 0, "ai_explanation": "..."},
            ...
          ]
        }
    """
    lines = []
    for idx, step in enumerate(trace):
        lines.append(
            f"Step {idx}:\n"
            f"  line: {step.get('line', '?')}\n"
            f"  code: {step.get('code', '').strip()}\n"
            f"  rule_explanation: {step.get('explanation', '')}\n"
            f"  output: {step.get('output')!r}\n"
            f"  variables: {json.dumps(step.get('variables', {}), ensure_ascii=False)}"
        )

    steps_block = "\n\n".join(lines) if lines else "No execution steps recorded."
    language_label = language.capitalize() if language else "Python"

    prompt = f"""You are an expert programming tutor.

Explain every execution step in the following {language_label} program.

--- CODE ---
```{language}
{code}
```

--- STEPS ---
{steps_block}

--- OUTPUT REQUIREMENTS ---
Return valid JSON only. No markdown, no prose outside JSON.

Use exactly this shape:
{{
  "step_explanations": [
    {{"step_index": 0, "ai_explanation": "..." }}
  ]
}}

Rules:
- Provide one explanation for every step listed above.
- Keep each explanation to one concise sentence.
- Focus on why the step matters, not just what the code says.
- Do not repeat the rule-based explanation verbatim.
- Preserve the order of the steps.
"""
    return prompt.strip()


def build_concept_detection_prompt(code: str, language: str, valid_slugs: list[str]) -> str:
    slugs_str = ", ".join(valid_slugs) if valid_slugs else "none available"
    language_label = language.capitalize()
    return f"""You are a programming education assistant analyzing {language_label} code.

Source code:
```{language}
{code}
```

Identify 3 to 8 distinct programming concepts demonstrated in this code.
Cross-reference each with these curriculum topic slugs where possible: {slugs_str}

Return ONLY a valid JSON object. No markdown fences. No preamble.

{{
  "explanation": "2-3 sentence plain English summary of what this code does",
  "concepts": [
    {{
      "name": "Concept Name",
      "description": "2-3 beginner-friendly sentences explaining this concept",
      "syntax_example": "minimal {language} code showing this concept (5 lines max)",
      "topic_slug": "exact matching slug from list above or null"
    }}
  ]
}}""".strip()


def build_concept_detail_prompt(concept_name: str, language: str, valid_slugs: list[str]) -> str:
    slugs_str = ", ".join(valid_slugs) if valid_slugs else "none available"
    language_label = language.capitalize()
    return f"""You are a programming education assistant.

Explain the concept "{concept_name}" in {language_label} for a beginner.

Return ONLY a valid JSON object. No markdown fences. No preamble.

{{
  "name": "official concept name",
  "description": "3-4 plain English sentences explaining what this concept is and why it matters",
  "syntax_example": "{language} syntax pattern (under 8 lines)",
  "code_example": "complete working {language} example (under 20 lines)",
  "topic_slug": "exact matching slug or null"
}}

Valid topic slugs for {language_label}: {slugs_str}""".strip()

