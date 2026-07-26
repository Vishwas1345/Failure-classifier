import os
import re

# Requires Ollama running locally with `ollama run qwen3:8b` pulled and available.

def generate_explanation(
    test_name: str,
    error_message: str,
    stack_trace_snippet: str,
    retry_count: int,
    duration_ms: int,
    predicted_label: str,
    confidence: float,
    context_text: str
) -> str:
    """
    Calls Ollama's local OpenAI-compatible endpoint to generate a plain-English
    root-cause diagnostic explanation.
    """
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    model_name = os.getenv("OLLAMA_MODEL", "qwen3:8b")
    
    # Secure prompt with XML wrapping to prevent injection
    system_prompt = (
        "You are an expert QA and CI/CD triage system assistant. Your job is to analyze "
        "automated test failure logs and explain the probable root cause using provided reference logs/documentation."
    )
    
    user_message = f"""
Here is the failing test log details:
<test_name>{test_name}</test_name>
<error_message>{error_message}</error_message>
<stack_trace_snippet>{stack_trace_snippet}</stack_trace_snippet>
<retry_count>{retry_count}</retry_count>
<duration_ms>{duration_ms}</duration_ms>

Here is the relevant codebase documentation and resolved incident context retrieved from the RAG store:
<context>
{context_text}
</context>

The ML classifier was uncertain about this failure (predicted: '{predicted_label}' with confidence: {confidence:.2f}).
Please write a clear and concise root-cause diagnostic explanation:
1. Explain the probable root cause of the error.
2. Outline why this failure is classified under '{predicted_label}' or if it belongs to another category.
3. Suggest 2-3 specific, actionable steps the developer can take to fix this failure.

Respond in clean, professional Markdown. Be concise.
"""

    try:
        from openai import OpenAI
        
        # Configure client pointing to Ollama's compatible API
        # Using a dummy API key as Ollama does not require authorization
        client = OpenAI(
            base_url=ollama_base_url,
            api_key="ollama"
        )
        
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_tokens=1000,
            temperature=0.2
        )
        
        return response.choices[0].message.content
        
    except ImportError:
        return (
            "### Python 'openai' package not installed\n\n"
            "Please install the updated dependencies by running:\n"
            "```bash\npip install -r requirements.txt\n```"
        )
    except Exception as e:
        # Check for connection refused/Ollama offline
        err_msg = str(e)
        if any(term in err_msg.lower() for term in ["connection", "connect", "refused", "11434", "endpoint"]):
            return (
                "### Ollama Connection Error\n\n"
                f"Could not connect to Ollama server at `{ollama_base_url}`.\n\n"
                "**To resolve this issue, please ensure that**:\n"
                "1. Ollama is installed and running on your local machine.\n"
                f"2. You have pulled the required model: `ollama pull {model_name}`\n"
                f"3. You have started the model: `ollama run {model_name}`"
            )
        return f"Error calling Ollama local endpoint: {err_msg}"
