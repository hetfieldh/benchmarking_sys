# app/__init__.py

from flask import Flask


def create_app():
    """Cria e configura uma instância da aplicação Flask."""
    app = Flask(__name__)

    # Carrega as configurações do arquivo config.py
    app.config.from_pyfile("../config.py")

    # Registra as rotas (Blueprints)
    from .routes.main_routes import main_bp

    app.register_blueprint(main_bp)

    return app
