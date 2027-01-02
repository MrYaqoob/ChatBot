import pytest

from retriever import load_data, read_passages, retrieve


@pytest.mark.parametrize(
    "question, expected",
    [
        ("How much is the iPhone 15 Pro?", "Apple iPhone 15 Pro"),
        ("What are your shipping options?", "Shipping Policy"),
        ("What is your return policy?", "Return Policy"),
        ("Can I swap an unopened item?", "Exchange Policy"),
        ("How do I contact support?", "Support Policy"),
        ("Is accidental damage covered?", "Warranty Policy"),
        ("Do you sell a Dell laptop?", "Dell XPS 17"),
    ],
)
def test_closest_passage(collection, question, expected):
    assert retrieve(collection, question)[0].title == expected


def test_question_about_product_and_policy_gets_both(collection):
    question = "What is the price of Sony headphones and the shipping policy for them?"
    titles = [p.title for p in retrieve(collection, question)]
    assert "Sony WH-1000XM5 Headphones" in titles
    assert "Shipping Policy" in titles


@pytest.mark.parametrize(
    "question",
    [
        "What is the capital of France?",
        "Write me a poem about the sea",
        "How do I bake bread?",
        "Who won the world cup in 2018?",
        "Do you sell garden furniture?",
    ],
)
def test_unrelated_question_finds_nothing(collection, question):
    assert retrieve(collection, question) == []


def test_reloading_follows_edits(tmp_path):
    (tmp_path / "products.txt").write_text("Product: Lamp\nPrice: $10", encoding="utf-8")
    (tmp_path / "policies.txt").write_text("Returns:\n- 30 days", encoding="utf-8")
    db = tmp_path / "db"
    assert load_data(db, tmp_path).count() == 2
    (tmp_path / "products.txt").write_text("Product: Lamp\nPrice: $12", encoding="utf-8")
    documents = load_data(db, tmp_path).get()["documents"]
    assert len(documents) == 2
    assert "Product: Lamp\nPrice: $12" in documents


def test_every_block_is_loaded():
    assert len(read_passages()) == 15


@pytest.mark.parametrize("gap", ["\n\n", "\n \n", "\n\t\n", "\n\n  \n\n"])
def test_blank_looking_lines_separate_entries(tmp_path, gap):
    (tmp_path / "products.txt").write_text(
        f"Product: Lamp\nPrice: $10{gap}Product: Desk\nPrice: $90\n", encoding="utf-8"
    )
    (tmp_path / "policies.txt").write_text("Returns:\n- 30 days", encoding="utf-8")
    assert [text for _, _, text in read_passages(tmp_path)] == [
        "Product: Lamp\nPrice: $10",
        "Product: Desk\nPrice: $90",
        "Returns:\n- 30 days",
    ]
