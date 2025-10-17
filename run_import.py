# run_import.py

from app import create_app
from app.services.import_service import run_full_import

# Cria uma instância da aplicação para ter acesso ao contexto,
# principalmente às configurações do config.py
app = create_app()

# O 'app_context' garante que as configurações da aplicação (como as do DB)
# estejam disponíveis para o serviço de importação.
with app.app_context():
    run_full_import()
