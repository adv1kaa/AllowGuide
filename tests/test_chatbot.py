"""Chatbot rules, tested with fake models (no internet or API key needed)."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from rag.chatbot import Chatbot, ChatError, Reply


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply

    def invoke(self, prompt):
        self.prompt = prompt
        return self.reply


def make_bot(tmp_path, reply, with_document=True):
    docs = tmp_path / "docs"
    docs.mkdir()
    if with_document:
        (docs / "faq.txt").write_text("Test passage about donating.", encoding="utf-8")
    llm = FakeLLM(reply)
    bot = Chatbot(docs, tmp_path / "store",
                  models=lambda: (DeterministicFakeEmbedding(size=32), llm))
    return bot, llm


def test_answer_cites_the_file(tmp_path):
    bot, llm = make_bot(tmp_path, Reply(answer="Yes.", answered=True, sources=[1]))
    result = bot.ask("Can I donate?")
    assert result["sources"][0]["file"] == "faq.txt"
    assert "Test passage about donating." in llm.prompt


def test_answer_without_a_real_source_is_marked_general(tmp_path):
    bot, _ = make_bot(tmp_path, Reply(answer="Made up.", answered=True, sources=[99]))
    result = bot.ask("Anything?")
    assert result["answered"] is False
    assert result["sources"] == []


def test_general_answer_is_kept_but_has_no_sources(tmp_path):
    bot, _ = make_bot(tmp_path, Reply(answer="Usually yes.", answered=False, sources=[1]))
    result = bot.ask("Tattoos?")
    assert result["answer"] == "Usually yes."
    assert result["sources"] == []


def test_no_documents(tmp_path):
    bot, _ = make_bot(tmp_path, None, with_document=False)
    with pytest.raises(ChatError, match="rag/docs"):
        bot.ask("Hello")


def test_general_knowledge_lead_in_is_removed(tmp_path):
    reply = Reply(answer="According to general knowledge, a tattoo is fine.", answered=False)
    bot, _ = make_bot(tmp_path, reply)
    assert bot.ask("Tattoo?")["answer"] == "A tattoo is fine."
