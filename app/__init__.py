import secrets

from flask import Flask, abort, g, request, session
from flask_bcrypt import Bcrypt
from flask_sqlalchemy import SQLAlchemy

from .config import Config, TestConfig

db = SQLAlchemy()
bcrypt = Bcrypt()


def create_app(testing=False):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(TestConfig if testing else Config)

    db.init_app(app)
    bcrypt.init_app(app)

    from .auth import auth_bp
    from .routes import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.before_request
    def load_user_and_check_csrf():
        # Load the logged-in user (if any) for this request.
        from .models import User

        user_id = session.get("user_id")
        g.user = db.session.get(User, user_id) if user_id else None

        # Minimal CSRF protection for all form POSTs.
        if app.config["CSRF_ENABLED"] and request.method == "POST":
            token = session.get("_csrf_token")
            if not token or token != request.form.get("csrf_token"):
                abort(400, "Invalid or missing CSRF token.")

    @app.context_processor
    def inject_helpers():
        def csrf_token():
            if "_csrf_token" not in session:
                session["_csrf_token"] = secrets.token_hex(16)
            return session["_csrf_token"]

        return {"csrf_token": csrf_token, "current_user": g.get("user")}

    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(400)
    def handle_error(error):
        from flask import render_template

        return render_template("error.html", error=error), error.code

    return app
