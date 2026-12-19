import pytest


@pytest.fixture
def fine(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=25)
    lib.give_back(loan["id"])
    return lib.api.get(f"/members/{m}/fines", member=m).data["items"][0]


def test_pay_part_of_a_fine(lib, fine):
    paid = lib.api.post(f"/fines/{fine['id']}/pay", {"amount_cents": 60}, staff="s1").data
    assert (paid["amount_cents"], paid["paid_cents"]) == (100, 60)
    assert lib.balance(fine["member_id"]) == 40


@pytest.mark.parametrize("amount, status", [(0, 400), (-5, 400), ("60", 400), (None, 400), (101, 409)])
def test_bad_payments(lib, fine, amount, status):
    assert lib.api.post(f"/fines/{fine['id']}/pay", {"amount_cents": amount}, staff="s1").status == status


def test_only_staff_take_payments(lib, fine):
    assert lib.api.post(f"/fines/{fine['id']}/pay", {"amount_cents": 5}, member=fine["member_id"]).status == 403
