# run.py

from app import create_app

app = create_app()

if __name__ == "__main__":
    # O modo debug reinicia o servidor automaticamente após cada alteração no código.
    # Nunca use debug=True em um ambiente de produção.
    app.run(debug=True)
