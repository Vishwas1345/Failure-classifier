import os
import re

# Requires Ollama running locally with the configured model pulled and available.

VALID_LABELS = {"flaky", "real_bug", "environment"}

def generate_explanation(
    test_name: str,
    error_message: str,
    stack_trace_snippet: str,
    retry_count: int,
    duration_ms: int,
    predicted_label: str,
    confidence: float,
    context_text: str
) -> dict:
    """
    Calls Ollama's local OpenAI-compatible endpoint to generate a plain-English
    root-cause diagnostic explanation and a final label classification.

    Returns a dict with keys:
      - 'explanation': str  (Markdown formatted root-cause analysis)
      - 'label': str        (one of: flaky, real_bug, environment)
    """
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    model_name = os.getenv("OLLAMA_MODEL", "qwen3:4b")

    system_prompt = (
        "You are an expert QA and CI/CD triage system assistant. Your job is to analyze "
        "automated test failure logs and explain the probable root cause using provided "
        "reference logs/documentation. You must always end your response with a label line."
    )

    user_message = f"""Here is the failing test log details:
<test_name>{test_name}</test_name>
<error_message>{error_message}</error_message>
<stack_trace_snippet>{stack_trace_snippet}</stack_trace_snippet>
<retry_count>{retry_count}</retry_count>
<duration_ms>{duration_ms}</duration_ms>

Here is the relevant documentation and resolved incident context from the RAG store:
<context>
{context_text}
</context>

The ML classifier was uncertain about this failure (predicted: '{predicted_label}' with confidence: {confidence:.2f}).

Your task:
1. Explain the probable root cause of this failure.
2. Decide the correct category for this failure. Choose EXACTLY ONE from: flaky, real_bug, environment.
3. Suggest 2-3 specific, actionable fix steps for the developer.

Respond in clean, professional Markdown.

At the very end of your response, on its own line, output exactly:
LABEL: <your_chosen_label>

where <your_chosen_label> is one of: flaky, real_bug, environment
"""

    try:
        from openai import OpenAI

        client = OpenAI(
            base_url=ollama_base_url,
            api_key="ollama"  # Ollama does not require a real API key
        )

        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_tokens=3000,
            temperature=0.2,
            extra_body={"think": False}  # Disable qwen3 chain-of-thought thinking mode
        )

        raw = response.choices[0].message.content or ""

        # Strip any residual <think>...</think> blocks just in case
        content = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

        # Extract the LABEL line from the end of the response
        label_match = re.search(r"LABEL:\s*(flaky|real_bug|environment)", content, re.IGNORECASE)
        if label_match:
            llm_label = label_match.group(1).lower()
            # Remove the LABEL line from the explanation text
            explanation = content[:label_match.start()].strip()
        else:
            # Fallback: keep ML label if LLM didn't follow format
            llm_label = predicted_label
            explanation = content

        if not explanation:
            explanation = "The LLM did not return an explanation. Please retry."

        return {"explanation": explanation, "label": llm_label}

    except ImportError:
        return {
            "explanation": (
                "### Python 'openai' package not installed\n\n"
                "Please run: `pip install -r requirements.txt`"
            ),
            "label": predicted_label
        }
    except Exception as e:
        err_msg = str(e)
        if any(term in err_msg.lower() for term in ["connection", "connect", "refused", "11434", "endpoint"]):
            return {
                "explanation": (
                    "### Ollama Connection Error\n\n"
                    f"Could not connect to Ollama at `{ollama_base_url}`.\n\n"
                    "**To resolve:**\n"
                    "1. Ensure Ollama is installed and running.\n"
                    f"2. Pull the model: `ollama pull {model_name}`"
                ),
                "label": predicted_label
            }
        return {
            "explanation": f"### LLM Error\n\n`{err_msg}`",
            "label": predicted_label
        }
