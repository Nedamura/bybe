"""Command-line tools, run with `flask <command>` (DEC-029)."""

import click
from flask.cli import with_appcontext

from bybe.accounts import find_user
from bybe.extensions import db
from bybe.models import StudyModule, TeachingSession


@click.command("claim-data")
@click.argument("username")
@with_appcontext
def claim_data(username):
    """Give every module and teaching session without an owner to USERNAME's account.

    For data saved before accounts existed. Nothing that already has an owner is changed.
    """
    user = find_user(username)
    if user is None:
        raise click.ClickException(f'No account named "{username}". Sign up first.')

    counts = {}
    for model, label in ((StudyModule, "modules"), (TeachingSession, "teaching sessions")):
        ownerless = db.session.scalars(db.select(model).where(model.user_id.is_(None))).all()
        for item in ownerless:
            item.user_id = user.id
        counts[label] = len(ownerless)
    db.session.commit()

    click.echo(
        f"Gave {counts['modules']} modules and {counts['teaching sessions']} teaching sessions "
        f'to "{user.username}".'
    )
