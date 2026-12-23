"""Small offline guard for a retrieved numeric claim (synthetic example).

Run: python3 examples/citation_conflict_guard.py
Test: python3 examples/citation_conflict_guard.py --test

Upstream retrieval/extraction supplies reviewed, structured facts. Amounts are
integer dollars (no rounding); currency, period and scope must match exactly.
This does not extract PDFs, authenticate sources, or declare a claim true.
"""
from dataclasses import dataclass
import json
import sys
import unittest


@dataclass(frozen=True, order=True)
class Claim:
    metric: str
    period: str
    scope: str
    currency: str


@dataclass(frozen=True, order=True)
class Page:
    document: str
    number: int

    def __post_init__(self):
        if not self.document.strip() or type(self.number) is not int or self.number < 1:
            raise ValueError("A document ID and a positive 1-based page are required")


@dataclass(frozen=True)
class Fact:
    page: Page
    claim: Claim
    dollars: int

    def __post_init__(self):
        if type(self.dollars) is not int:
            raise ValueError("Amounts must be integer dollars")


def review(claim, cited_pages, retrieved_pages, facts):
    """Return a decision, a publishable amount (or None), and evidence pages.

    The caller must pass the full candidate window for this claim, not just
    its selected citations. Disagreement anywhere in that window is a veto.
    """
    cited = set(cited_pages)
    retrieved = set(retrieved_pages)
    matching = {fact for fact in facts if fact.claim == claim and fact.page in retrieved}
    known_pages = {fact.page for fact in matching}

    if not cited or not cited <= known_pages:
        return "unsupported_citation", None, ()
    amounts = {fact.dollars for fact in matching}
    if len(amounts) > 1:
        return "conflicting_sources", None, tuple(sorted(known_pages))
    return "supported", next(iter(amounts)), tuple(sorted(cited))


TARGET = Claim("net revenue", "FY2025", "consolidated", "USD")
A = Page("fictional-annual-summary", 7)
B = Page("fictional-investor-brief", 4)
C = Page("fictional-investor-brief", 5)
FACT_A = Fact(A, TARGET, 120_000_000)
FACT_B = Fact(B, TARGET, 102_000_000)


class GuardTests(unittest.TestCase):
    def test_single_support(self):
        self.assertEqual(review(TARGET, [A], [A], [FACT_A]), ("supported", 120_000_000, (A,)))

    def test_uncited_retrieved_conflict_vetoes_amount(self):
        expected = ("conflicting_sources", None, (A, B))
        self.assertEqual(review(TARGET, [A], [A, B], [FACT_A, FACT_B]), expected)
        self.assertEqual(review(TARGET, [A], [B, A], [FACT_B, FACT_A, FACT_B]), expected)

    def test_agreement_is_not_conflict(self):
        duplicate = Fact(B, TARGET, FACT_A.dollars)
        self.assertEqual(review(TARGET, [B, A, A], [A, B], [FACT_A, duplicate]),
                         ("supported", 120_000_000, (A, B)))

    def test_wrong_page_is_not_a_citation(self):
        self.assertEqual(review(TARGET, [A, C], [A, B, C], [FACT_A, FACT_B]),
                         ("unsupported_citation", None, ()))

    def test_uncited_or_unretrieved_evidence_is_not_enough(self):
        self.assertEqual(review(TARGET, [], [A], [FACT_A]), ("unsupported_citation", None, ()))
        self.assertEqual(review(TARGET, [A], [B], [FACT_A]), ("unsupported_citation", None, ()))

    def test_other_period_currency_scope_and_metric_are_not_conflicts(self):
        for other in [Claim("net revenue", "FY2024", "consolidated", "USD"),
                      Claim("net revenue", "FY2025", "consolidated", "CAD"),
                      Claim("net revenue", "FY2025", "segment A", "USD"),
                      Claim("gross revenue", "FY2025", "consolidated", "USD")]:
            with self.subTest(other=other):
                fact = Fact(B, other, 42)
                self.assertEqual(review(TARGET, [A], [A, B], [FACT_A, fact]),
                                 ("supported", 120_000_000, (A,)))

    def test_conflict_on_same_page(self):
        self.assertEqual(review(TARGET, [A], [A], [FACT_A, Fact(A, TARGET, 1)]),
                         ("conflicting_sources", None, (A,)))

    def test_invalid_page_and_amounts(self):
        for page in [0, True, -1]:
            with self.assertRaises(ValueError):
                Page("fixture", page)
        for amount in [1.5, True, "120"]:
            with self.assertRaises(ValueError):
                Fact(A, TARGET, amount)


def demo():
    for pages, facts in [([A], [FACT_A]), ([A, B], [FACT_A, FACT_B])]:
        decision, value, sources = review(TARGET, [A], pages, facts)
        print(json.dumps({"status": decision, "amount_usd": value,
                          "pages": [f"{p.document}#page={p.number}" for p in sources]}))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=sys.argv[:1], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("Usage: citation_conflict_guard.py [--test]")
