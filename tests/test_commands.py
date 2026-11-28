"""Tests for `flask claim-data`: giving data from before accounts to an account (step 5.1)."""

from bybe.extensions import db
from bybe.models import StudyModule, TeachingSession

CONTENT = "A stack is a collection where the last item added is the first one removed."


def test_claim_data_gives_ownerless_modules_and_sessions_to_the_account(app, client):
    other = StudyModule(user_id=client.user.id, title="Already mine", content=CONTENT)
    old_module = StudyModule(title="Saved before accounts", content=CONTENT)
    old_session = TeachingSession()
    db.session.add_all([other, old_module, old_session])
    db.session.commit()

    result = app.test_cli_runner().invoke(args=["claim-data", "TESTER"])

    assert result.exit_code == 0
    assert 'Gave 1 modules and 1 teaching sessions to "tester".' in result.output
    assert old_module.user_id == old_session.user_id == client.user.id
    titles = [m["title"] for m in client.get("/api/modules").get_json()["modules"]]
    assert titles == ["Already mine", "Saved before accounts"]


def test_claim_data_never_moves_another_students_data(app, signed_in_client):
    signed_in_client("ana")
    bea = signed_in_client("bea")
    beas = StudyModule(user_id=bea.user.id, title="Bea's", content=CONTENT)
    db.session.add(beas)
    db.session.commit()

    app.test_cli_runner().invoke(args=["claim-data", "ana"])

    assert beas.user_id == bea.user.id


def test_claim_data_needs_an_existing_account(app):
    result = app.test_cli_runner().invoke(args=["claim-data", "nobody"])

    assert result.exit_code != 0
    assert 'No account named "nobody". Sign up first.' in result.output
