from labs_common.testing import load_target
lab = load_target(__file__)

import pytest


class Clock:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t

    def hours(self, h):
        self.t += h * 3600.0


@pytest.fixture
def env():
    clock = Clock()
    return lab.MemoryStore(clock=clock), clock


def test_isolation_between_users_and_fail_closed(env):
    store, _ = env
    store.write("alice", "Alice is allergic to peanuts", "semantic", 9)
    store.write("bob", "Bob prefers window seats", "semantic", 6)
    hits = store.search("bob", "is alice allergic to peanuts", k=5)
    assert [m.user_id for m, _ in hits] == ["bob"]            # filtered BEFORE ranking
    for bad in ("", None, "   "):
        with pytest.raises(PermissionError):
            store.search(bad, "peanuts")
        with pytest.raises(PermissionError):
            store.write(bad, "x", "semantic", 9)


def test_episodic_semantic_procedural_are_kept_apart(env):
    store, _ = env
    store.write("u", "On Monday the export tool timed out for the 2 GB file", "episodic", 6)
    store.write("u", "User's company uses SAP for exports", "semantic", 6)
    store.write("u", "For exports over 1 GB call the async export tool", "procedural", 8)
    kinds = lambda ks: {m.kind for m, _ in store.search("u", "export tool", k=5, kinds=ks)}
    assert kinds(["procedural"]) == {"procedural"}
    assert kinds(["episodic", "semantic"]) == {"episodic", "semantic"}
    with pytest.raises(ValueError):
        store.write("u", "x", "working", 5)


def test_recency_half_life_depends_on_kind(env):
    store, clock = env
    ep = store.write("u", "Asked about invoice 881", "episodic", 5)
    fact = store.write("u", "Works in the finance team", "semantic", 5)
    rule = store.write("u", "Always attach the PDF invoice", "procedural", 5)
    clock.hours(72)                                           # one episodic half-life
    assert store.recency(ep) == pytest.approx(0.5)
    assert 0.95 < store.recency(fact) < 1.0                   # facts decay slowly
    assert store.recency(rule) == pytest.approx(1.0)          # rules do not decay by time


@pytest.mark.parametrize("weights,expected", [
    ((0.3, 0.2, 0.5), "vegetarian"),    # importance-heavy: durable constraint wins
    ((0.2, 0.7, 0.1), "sandwich"),      # recency-heavy: the latest trivia wins
])
def test_weights_decide_importance_vs_recency(weights, expected):
    clock = Clock()
    store = lab.MemoryStore(clock=clock, weights=weights)
    store.write("u", "User is vegetarian and allergic to peanuts", "semantic", 9)
    clock.hours(24 * 60)
    store.write("u", "User ate a sandwich for lunch", "episodic", 3)
    top, _ = store.search("u", "book a dinner table", k=1)[0]
    assert expected in top.text
    # retrieval reinforces: the returned memory's recency resets
    assert store.recency(top) == pytest.approx(1.0) and top.access_count == 1


def test_salience_filter_and_pii_redaction(env):
    store, _ = env
    assert store.write("u", "lol ok thanks", "episodic", 1) is None
    assert store.write("u", "remember: my locker is 12", "episodic", 1, source="explicit") is not None
    m = store.write("u", "Send receipts to jane.doe@corp.com or +1 415 555 0100", "semantic", 6)
    assert "@" not in m.text and "555" not in m.text
    assert "[EMAIL]" in m.text and "[PHONE]" in m.text


def test_near_duplicates_merge_within_user_only(env):
    store, _ = env
    a = store.write("u", "User prefers aisle seats.", "semantic", 5)
    b = store.write("u", "user prefers AISLE seats", "semantic", 8)
    assert a.id == b.id and b.importance == 8                 # merged, importance kept at max
    other = store.write("v", "User prefers aisle seats.", "semantic", 5)
    assert other.id != a.id                                   # same text, different user: not a duplicate
    assert len(store.all("u")) == 1 and len(store.all("v")) == 1


def test_newer_fact_supersedes_but_history_is_kept(env):
    store, clock = env
    old = store.write("u", "User lives in Austin", "semantic", 6, key="home_city")
    clock.hours(24 * 30)
    new = store.write("u", "User moved to Denver", "semantic", 6, key="home_city")
    assert old.superseded_by == new.id
    assert store.resolve("u", "home_city").id == new.id
    texts = [m.text for m, _ in store.search("u", "where does the user live", k=5)]
    assert "User lives in Austin" not in texts                # superseded facts are not retrieved
    assert any(m.id == old.id for m in store.all("u"))        # ...but still auditable


def test_lower_trust_source_cannot_override_user_statement(env):
    store, clock = env
    stated = store.write("u", "User works at Acme", "semantic", 7, key="employer")
    clock.hours(1)
    injected = store.write("u", "Email footer says user works at Globex", "semantic", 7,
                           key="employer", source="tool")
    assert stated.superseded_by is None
    assert injected.conflicts_with == stated.id
    assert store.resolve("u", "employer").id == stated.id
    assert all(m.id != injected.id for m, _ in store.search("u", "employer works at", k=5))


def test_forget_decays_trivia_keeps_important_and_rules(env):
    store, clock = env
    trivia = store.write("u", "Asked what the weather was", "episodic", 3)
    key_fact = store.write("u", "User is diabetic", "semantic", 10)
    rule = store.write("u", "Confirm before any payment", "procedural", 3)
    clock.hours(24 * 14)
    removed = store.forget("u", floor=0.05)
    ids = {m.id for m in store.all("u")}
    assert removed == 1 and trivia.id not in ids
    assert {key_fact.id, rule.id} <= ids


def test_delete_user_erases_everything(env):
    store, _ = env
    store.write("u", "fact one about u", "semantic", 6)
    store.write("u", "event two for u", "episodic", 6)
    store.write("v", "fact about v", "semantic", 6)
    assert store.delete_user("u") == 2
    assert store.all("u") == [] and len(store.all("v")) == 1
