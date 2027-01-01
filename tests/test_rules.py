import pytest

from backend.models import Candidate, Reference, Source
from backend.privacy.masking import mask
from backend.rules import pipeline
from backend.rules.judge import judge
from backend.rules.matching import find_all
from tests.conftest import get

BAKERY = "Need a modern website for my bakery. Menu page and a contact form. Launch before 15 March. Keep it simple, maybe add a blog. We don't need login."


def test_bakery_example(read):
    a = read(BAKERY)
    assert {i.concept for i in a.items if i.status == "confirmed" and not i.excluded} >= {"website", "menu_page", "contact_form"}
    assert get(a, "login").excluded and get(a, "login").evidence[0].quote == "We don't need login"
    assert get(a, "blog").status == "unclear" and get(a, "blog").evidence[0].quote == "maybe add a blog"
    assert get(a, key="deadline").status == "confirmed"
    assert get(a, key="content_owner").status == "missing"
    assert a.title == "Website for bakery"


def test_every_quote_is_really_in_the_message(read):
    for text in (BAKERY, "Build a modern website quickly", "bhai ek website chahiye, login nahi chahiye"):
        a = read(text)
        assert pipeline.evidence_is_real(a)
        assert all(i.evidence for i in a.items if i.status != "missing")
        assert not any(i.evidence for i in a.items if i.status == "missing")


def test_made_up_quote_is_rejected():
    s = Source(id="s1", type="text", content="I need a website for my cafe.")
    assert judge(Candidate(label="Online shop", quote="online shop with payments"), s, set()) is None


def test_part_of_a_word_is_not_a_quote():
    assert find_all("We are happy with WhatsApp", "app") == []


def test_quote_ignores_case_spaces_and_curly_quotes():
    text = "We  don\u2019t\nneed LOGIN"
    (start, end), = find_all(text, "we don't need login")
    assert text[start:end] == text


def test_real_quote_with_a_wrong_label_is_not_confirmed():
    s = Source(id="s1", type="text", content="I need a website for my cafe.")
    assert judge(Candidate(label="Online shop", quote="a website for my cafe"), s, set()).status == "unclear"


def test_ai_cannot_hide_the_word_maybe():
    s = Source(id="s1", type="text", content="We need a gallery and maybe a blog.")
    assert judge(Candidate(label="Blog", quote="a blog"), s, set()).status == "unclear"
    assert judge(Candidate(label="Gallery", quote="a gallery"), s, set()).status == "confirmed"


def test_numbers_the_client_never_wrote_are_removed():
    s = Source(id="s1", type="text", content="We need some product pages.")
    assert "10" not in judge(Candidate(label="10 product pages", quote="product pages"), s, set()).label


@pytest.mark.parametrize("text,status,excluded", [
    ("We need a blog.", "confirmed", False),
    ("Can you add a blog?", "confirmed", False),
    ("Don't forget the blog.", "confirmed", False),
    ("We need a gallery, a blog and a map.", "confirmed", False),
    ("We don't need a blog.", "confirmed", True),
    ("A blog is not needed.", "confirmed", True),
    ("No login, gallery or blog.", "confirmed", True),
    ("Website without a blog please.", "confirmed", True),
    ("blog nahi chahiye", "confirmed", True),
    ("Maybe a blog.", "unclear", False),
    ("Add a blog if possible.", "unclear", False),
    ("We can add a blog later.", "unclear", False),
    ("Not sure about the blog.", "unclear", False),
    ("Do we need a blog?", "unclear", False),
    ("shayad blog bhi", "unclear", False),
    ("We don't have a blog.", "unclear", False),
])
def test_meaning(read, text, status, excluded):
    item = get(read(text), "blog")
    assert (item.status, item.excluded) == (status, excluded)


def test_no_later_than_is_a_date_not_a_refusal(read):
    d = get(read("Website ready no later than 20 January."), key="deadline")
    assert d.status == "confirmed" and not d.excluded


@pytest.mark.parametrize("text,status", [("by 15 March", "confirmed"), ("on 12/03/2027", "confirmed"), ("within 2 weeks", "confirmed"),
                                         ("by next Friday", "unclear"), ("by the end of March", "unclear"), ("ASAP", "unclear")])
def test_dates(read, text, status):
    assert get(read(f"I need a website {text}."), key="deadline").status == status


def test_around_five_pages_is_unclear(read):
    assert get(read("A website with around 5 pages."), "page_count").status == "unclear"
    assert get(read("A website with 5 pages."), "page_count").status == "confirmed"


def test_vague_request_confirms_almost_nothing(read):
    a = read("Build a modern website quickly")
    assert [i.concept for i in a.items if i.status == "confirmed"] == ["website"]
    assert {i.key for i in a.items if i.status == "missing"} >= {"pages", "features", "content_owner", "done"}


def test_questions_are_ranked_and_explained(read):
    q = read(BAKERY).questions
    assert [x.priority for x in q] == sorted((x.priority for x in q), reverse=True)
    assert all(x.reason and x.question.strip() for x in q)
    assert sum("\u201cmodern\u201d" in x.question for x in q) == 1


@pytest.mark.parametrize("text,title", [
    ("One page website with online payments and booking.", "One page, but bigger features"),
    ("Finish by 10 April. The deadline is 12 April.", "Two different dates"),
    ("We need login on the site. Actually we don't need login.", "Login: wanted and not wanted"),
    ("Simple website with login and online payments.", "large features"),
    ("Website with a customer dashboard. No login.", "No login, but a personal dashboard"),
])
def test_contradictions(read, text, title):
    a = read(text)
    assert any(title in c.title for c in a.contradictions)
    assert a.questions[0].priority == 110


def test_same_date_twice_is_not_a_clash(read):
    assert not read("Launch by 15 March. Again, 15th March is the date.").contradictions


def test_project_type_changes_the_checklist(read):
    assert get(read("I need a logo for my cafe."), key="usage").status == "missing"
    assert get(read("Android app for my gym."), key="platform").status == "confirmed"


def test_removed_gap_does_not_come_back(read):
    a = read("I need a website.")
    a.dismissed.append("budget")
    assert get(pipeline.finalise(a), key="budget") is None


def test_masking():
    text, hidden = mask("Call +91 98765 43210 or mail me@shop.co.in before 15/03/2027. Budget 25000. On 2027-03-15 10:00.")
    assert text == "Call [phone] or mail [email] before 15/03/2027. Budget 25000. On 2027-03-15 10:00." and hidden == 2


def refs(note, moves=False, relevant=True):
    return pipeline.analyse([Source(id="s1", type="text", content="Website for my shop")],
                            [Reference(name="hero.png", note=note, moves=moves, relevant=relevant)])


def test_still_image_cannot_confirm_animation():
    item = next(i for i in refs("I want this animation").items if i.category == "reference")
    assert item.status == "unclear" and item.code == "ref_motion"
    assert any("screen recording" in q.question for q in refs("I want this animation").questions)
    assert next(i for i in refs("I want this animation", moves=True).items if i.category == "reference").code == "ref_image"


def test_unrelated_image_is_left_out():
    assert not any(i.category == "reference" for i in refs("photo", relevant=False).items)


def answer(a, words, reply):
    n = next(i for i, q in enumerate(a.questions, 1) if words in q.question)
    return pipeline.merge_reply(a, f"{n}. {reply}")


def test_reply_confirms_a_missing_point(read):
    a, changes = answer(read(BAKERY), "text and photos", "I will send everything on 10 January")
    item = get(a, key="content_owner")
    assert item.status == "confirmed" and item.evidence[-1].source_id == "r1"
    assert changes[0]["before"] == "missing" and pipeline.evidence_is_real(a)


def test_vague_reply_does_not_confirm(read):
    a, _ = answer(read("Build a website quickly"), "exact date", "soon")
    assert get(a, key="deadline").status == "unclear"


def test_yes_and_no_to_an_unclear_feature(read):
    yes, _ = answer(read(BAKERY), "blog", "Yes please")
    no, _ = answer(read(BAKERY), "blog", "No")
    assert (get(yes, "blog").status, get(yes, "blog").excluded) == ("confirmed", False)
    assert (get(no, "blog").status, get(no, "blog").excluded) == ("confirmed", True)


def test_reply_without_numbers(read):
    a, _ = pipeline.merge_reply(read("Build a modern website"), "We need 5 pages. Budget is 30k. Finish by 20 February.")
    assert all(get(a, key=k).status == "confirmed" for k in ("pages", "budget", "deadline"))


def test_new_date_in_reply_is_shown_as_a_clash(read):
    a, _ = pipeline.merge_reply(read(BAKERY), "Please finish by 20 March.")
    assert any("dates" in c.title for c in a.contradictions)


def test_clashing_points_are_not_confirmed_until_the_client_chooses(read):
    a = read("Website please. Finish by 10 April. The deadline is 12 April.")
    dates = [i for i in a.items if i.category == "date"]
    assert [i.status for i in dates] == ["unclear", "unclear"]
    b = a.model_copy(deep=True)
    b.items.remove(next(i for i in b.items if i.category == "date"))
    assert get(pipeline.finalise(b), key="deadline").status == "confirmed"
    for reply in ("1. 12 April", "The final date is 12 April"):
        c, _ = pipeline.merge_reply(a.model_copy(deep=True), reply)
        found = [i for i in c.items if i.category == "date"]
        assert len(found) == 1 and found[0].status == "confirmed" and "12 April" in found[0].value


def test_points_follow_the_order_of_the_message(read):
    starts = [i.evidence[0].start for i in read(BAKERY).items if i.status == "confirmed"]
    assert starts == sorted(starts)


def test_named_colours_do_not_also_leave_colours_unclear(read):
    a = read("I need a logo for my cafe. Colours should be green and cream.")
    assert [i.status for i in a.items if i.label == "Colours"] == ["confirmed"]


def test_a_college_fest_is_an_event(read):
    assert read("Plan a college fest for around 300 people on 14 February 2027.").project_type == "event"


def test_mobile_application_is_an_app(read):
    a = read("I need a basic mobile application.")
    assert a.project_type == "app" and "Features" in [i.label for i in a.items if i.status == "missing"]
