import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf import CSRFProtect
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
csrf = CSRFProtect()
migrate = Migrate()

def create_app():
    from pkg import config

    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static"
    )
    app.config.from_object(config.TestingConfig)
    app.config.from_pyfile('config.py', silent=True)

    csrf.init_app(app)
    migrate.init_app(app, db)
    db.init_app(app)

    with app.app_context():
        from pkg import models

    return app

app = create_app()

from pkg import email_utilities
