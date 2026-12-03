from uniassist.bot import NO_ANSWER


def test_id_route(bot):
    ans = bot.ask("who is the advisor for 0012520050?")
    assert ans.route == "id_lookup" and "Farhan Ahmed" in ans.text


def test_id_second_range_and_block_format(bot):
    assert "Gulshan Ara" in bot.ask("0012510030").text
    assert "Ishrat Jahan" in bot.ask("021162030").text


def test_unknown_id_without_other_context_has_no_answer(bot):
    ans = bot.ask("0999999999")
    assert ans.route == "no_answer" and ans.text == NO_ANSWER


def test_extractive_answer_contains_fact(bot):
    ans = bot.ask("What is the tuition fee per credit?")
    assert ans.route == "extractive" and "4,500" in ans.text and ans.sources


def test_gibberish_has_no_answer(bot):
    assert bot.ask("zzzzqqqq").route == "no_answer"


def test_empty_question(bot):
    assert bot.ask("   ").route == "no_answer"


def test_llm_route_gets_context(bot):
    seen = {}

    class FakeLLM:
        def generate(self, prompt, max_new_tokens, temperature):
            seen["prompt"] = prompt
            return "Tk. 4,500 per credit."

    bot.llm = FakeLLM()
    ans = bot.ask("What is the tuition fee per credit?")
    assert ans.route == "llm" and ans.text == "Tk. 4,500 per credit."
    assert "4,500" in seen["prompt"] and "ONLY" in seen["prompt"]


def test_llm_failure_falls_back_to_extractive(bot):
    class BrokenLLM:
        def generate(self, *a, **k):
            raise RuntimeError("ollama died")

    bot.llm = BrokenLLM()
    assert bot.ask("What is the tuition fee per credit?").route == "extractive"
