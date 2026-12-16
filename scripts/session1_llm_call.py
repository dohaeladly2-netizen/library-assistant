"""Session 1: the very first LLM call from Python, using the openai client.

The API key is read from the environment / .env file (never hard-coded).
Run it with:  uv run python scripts/session1_llm_call.py
Without a key it explains what is missing instead of crashing.
"""

import os
from pathlib import Path


def load_dotenv() -> None:
    """Tiny .env loader so this first script needs no extra dependency."""
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def main() -> None:
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        print("No OPENAI_API_KEY found. Copy .env.example to .env and add your key.")
        print("The main app still runs offline with its mock provider (see README).")
        return

    from openai import OpenAI

    client = OpenAI(api_key=api_key, timeout=30.0)
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {
                "role": "user",
                "content": "What are the opening hours of our university library?",
            }
        ],
    )
    print(response.choices[0].message.content)
    print("\nNotice: the model cannot know our library's real hours.")
    print("That failure is attempt 1 in docs/session1-attempts.md.")


if __name__ == "__main__":
    main()
