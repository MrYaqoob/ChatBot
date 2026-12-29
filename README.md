# ChatBot: a support assistant that answers from your documents

Ask a question in the terminal and get an answer based on a store's product list and policies, along with the passages the answer was based on. It uses retrieval-augmented generation (RAG): it looks up the relevant passages first, then asks a language model to answer from those passages only.

## Why it matters

A language model on its own will happily make up a price or a return policy. This project is a small, readable example of three ways to reduce that:

- The model is told to answer only from the passages it is given, and to cite them.
- You see the passages, so you can check the answer.
- If nothing in the documents matches the question, the model is not called at all.

It runs on your own computer with a local model, so no API key is needed.

## Install

You need Python 3.10 or newer.

```
git clone https://github.com/MrYaqoob/ChatBot
cd ChatBot
pip install -r requirements.txt
```

The first run downloads a small embedding model (about 80 MB).

## Run

Try the search on its own first. It needs no language model:

```
python main.py "What is your return policy?" --backend none
```

**With a local model.** Install [Ollama](https://ollama.com), then:

```
ollama pull llama3.2
python main.py
```

**With Cohere.** Set your key as an environment variable, never in the code:

```
export COHERE_API_KEY=your-key
python main.py --backend cohere
```

On Windows, use `set COHERE_API_KEY=your-key` in Command Prompt.

Add a question in quotes to ask once, or leave it out to chat. Type `exit` to quit.

| Setting | Default | What it changes |
| --- | --- | --- |
| `OLLAMA_MODEL` | `llama3.2` | Local model to use |
| `OLLAMA_HOST` | `http://localhost:11434` | Where Ollama is running |
| `COHERE_MODEL` | `command-r7b-12-2024` | Cohere model to use |

## Use your own documents

Edit `products.txt` and `policies.txt`. Separate entries with a blank line. The files are loaded again each time you start the program.

## How it works

1. `retriever.py` splits the text files into passages and stores them in ChromaDB.
2. For each question it takes the two closest passages from each file and drops any that are too far from the question.
3. `agent.py` numbers the passages and sends them to the model with the question.
4. `main.py` prints the answer and the passages.

## Limits

- The distance cut-off was chosen on a small set of example questions. Check it again if you change the documents.
- Questions that compare everything, such as "what is the cheapest phone?", can miss items, because the model only sees a few passages.
- The model can still make mistakes or cite the wrong passage. Check the passages shown.
- Each question is answered on its own. Earlier messages are not remembered.

`Cx Questions(Answers).txt` holds example questions from the original project. Some of its answers, such as the shipping prices, do not match `policies.txt`, so the program does not use it.

## Tests

```
pip install -r requirements-dev.txt
pytest
```

The tests check the search on real questions, and use a stand-in for the language model.

## License

MIT
