from flask import Flask

from bybe.config import DevelopmentConfig
from bybe.extensions import db, migrate
from bybe.routes.health import bp as health_bp
from bybe.routes.modules import bp as modules_bp
from bybe.routes.sessions import bp as sessions_bp
from bybe import models  # registers the database models with SQLAlchemy
from bybe.importing.module_importer import create_module_importer
from bybe.lessons.teaching import create_lesson_services


def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and fill it in.")

    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")

    db.init_app(app)
    migrate.init_app(app, db)
    # Built once, so the splitting cache is shared by every request (DEC-024)
    app.extensions["module_importer"] = create_module_importer(app.config)
    # Lino's listener, question writer, and grader, built once (DEC-028)
    app.extensions["lesson_services"] = create_lesson_services(app.config)

    app.register_blueprint(health_bp)
    app.register_blueprint(modules_bp)
    app.register_blueprint(sessions_bp)

    return app
