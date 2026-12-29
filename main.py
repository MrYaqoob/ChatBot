"""Command line for the customer support assistant."""

import argparse
import sys

from agent import BACKENDS, BackendError, answer
from retriever import load_data, retrieve


def format_sources(passages):
    return "\n".join(
        f"  [{i}] {p.title} ({p.source})" for i, p in enumerate(passages, 1)
    )


def respond(question, collection, backend):
    if backend == "none":
        passages = retrieve(collection, question)
        return "\n\n".join(p.text for p in passages) or "No matching passages."
    text, passages = answer(question, collection, BACKENDS[backend])
    if not passages:
        return text
    return f"{text}\n\nPassages given to the model:\n{format_sources(passages)}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", help="ask once instead of chatting")
    parser.add_argument(
        "--backend",
        choices=[*BACKENDS, "none"],
        default="ollama",
        help="ollama runs locally, cohere needs an API key, none only shows passages",
    )
    args = parser.parse_args(argv)
    collection = load_data()

    if args.question:
        try:
            print(respond(args.question, collection, args.backend))
        except BackendError as error:
            sys.exit(str(error))
        return

    print("Ask about products or policies. Type 'exit' to quit.")
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if question.lower() == "exit":
            return
        if question:
            try:
                print(respond(question, collection, args.backend))
            except BackendError as error:
                print(error)


if __name__ == "__main__":
    main()
