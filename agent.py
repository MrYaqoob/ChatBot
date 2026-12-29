"""Answer a question from the retrieved passages."""

import json
import os
import urllib.error
import urllib.request

from retriever import retrieve

NO_ANSWER = "I could not find that in the store's information."

SYSTEM_PROMPT = f"""You are a customer support assistant.
Answer only from the numbered passages you are given.
Put the number of the passage you used after each fact, like [1].
If the passages do not contain the answer, reply exactly: {NO_ANSWER}"""


class BackendError(RuntimeError):
    """The language model could not be reached or is not set up."""


def ask_ollama(messages):
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    if "://" not in host:
        host = f"http://{host}"
    model = os.environ.get("OLLAMA_MODEL", "llama3.2")
    request = urllib.request.Request(
        f"{host.rstrip('/')}/api/chat",
        data=json.dumps(
            {
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0},
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["message"]["content"].strip()
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")
        raise BackendError(
            f"Ollama refused the request ({error.code}): {detail}\n"
            f"If the model is missing, run: ollama pull {model}"
        ) from error
    except OSError as error:
        raise BackendError(
            f"Could not reach Ollama at {host}. Start it, or use --backend cohere."
        ) from error


def ask_cohere(messages):
    api_key = os.environ.get("COHERE_API_KEY")
    if not api_key:
        raise BackendError("Set the COHERE_API_KEY environment variable first.")
    import cohere

    try:
        response = cohere.ClientV2(api_key).chat(
            model=os.environ.get("COHERE_MODEL", "command-r7b-12-2024"),
            messages=messages,
            temperature=0,
        )
    except cohere.core.ApiError as error:
        raise BackendError(f"Cohere refused the request: {error.body}") from error
    return "".join(
        part.text for part in response.message.content if part.type == "text"
    ).strip()


BACKENDS = {"ollama": ask_ollama, "cohere": ask_cohere}


def build_messages(question, passages):
    context = "\n\n".join(f"[{i}] {p.text}" for i, p in enumerate(passages, 1))
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {question}"},
    ]


def answer(question, collection, ask):
    """Return (answer, passages). The model is not called when nothing matches."""
    passages = retrieve(collection, question)
    if not passages:
        return NO_ANSWER, []
    return ask(build_messages(question, passages)), passages
