from flask import Flask

from bybe.config import DevelopmentConfig
from bybe.extensions import db, migrate
from bybe.routes.health import bp as health_bp
from bybe.routes.modules import bp as modules_bp
from bybe import models # registers the database models with SQLAlchemy

def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config["SECRET_KEY"]:
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env and fill it in."
        )

    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and fill it in."
        )

    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(health_bp)
    app.register_blueprint(modules_bp)

    return app