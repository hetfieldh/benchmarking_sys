# app/utils/db_utils.py

import mysql.connector
from flask import current_app
from sqlalchemy import create_engine


def get_db_connection():
    """Cria e retorna uma conexão com o banco de dados MySQL."""
    try:
        conn = mysql.connector.connect(
            host=current_app.config["MYSQL_HOST"],
            user=current_app.config["MYSQL_USER"],
            password=current_app.config["MYSQL_PASSWORD"],
            database=current_app.config["MYSQL_DB"],
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Erro ao conectar ao MySQL: {err}")
        return None


def get_db_engine():
    """Cria e retorna uma engine do SQLAlchemy para uso com Pandas."""
    try:
        db_uri = (
            f"mysql+mysqlconnector://{current_app.config['MYSQL_USER']}:{current_app.config['MYSQL_PASSWORD']}"
            f"@{current_app.config['MYSQL_HOST']}/{current_app.config['MYSQL_DB']}"
        )
        engine = create_engine(db_uri)
        return engine
    except Exception as e:
        print(f"Erro ao criar a engine do banco de dados: {e}")
        return None
