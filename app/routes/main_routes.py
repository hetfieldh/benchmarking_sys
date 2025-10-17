# app/routes/main_routes.py

# 1. Adicione estas importações no topo do arquivo
import threading

import pandas as pd
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

# -----------------------------------------------------
from app.services.calculation_service import get_display_data, get_empresas
from app.services.import_service import (
    run_full_import,  # 2. Importe a função de importação
)

main_bp = Blueprint("main_bp", __name__)


# 3. Crie esta função auxiliar para rodar a importação com o contexto da aplicação
def run_import_in_background(app):
    """
    Função wrapper para ser executada em uma thread. Garante que a importação
    tenha acesso às configurações da aplicação (ex: config.py).
    """
    with app.app_context():
        run_full_import()


@main_bp.route("/", methods=["GET", "POST"])
def index():
    empresas = get_empresas()
    selected_periodo = request.form.get("tipo_periodo", "Trimestral")

    # Inicia com valores padrão vazios/nulos
    dados_tabela = pd.DataFrame()
    selected_cvm = None

    # Apenas tenta obter dados se a lista de empresas não estiver vazia
    if empresas:
        # Acessando com a chave correta em minúsculas ('cd_cvm')
        default_cvm = empresas[0]["cd_cvm"]
        selected_cvm = request.form.get("empresa_cvm", default_cvm)
        dados_tabela = get_display_data(selected_cvm, selected_periodo)

    # Renderiza o template com as variáveis
    return render_template(
        "index.html",
        empresas=empresas,
        dados_tabela=dados_tabela,
        selected_cvm=selected_cvm,
        selected_periodo=selected_periodo,
    )


# 4. Adicione esta nova rota para a importação
@main_bp.route("/importar-dados", methods=["POST"])
def importar_dados():
    """
    Inicia o processo de importação em uma thread de segundo plano.
    """
    # Cria uma cópia da app atual para passar para a thread
    app = current_app._get_current_object()

    # Cria e inicia a thread
    thread = threading.Thread(target=run_import_in_background, args=[app])
    thread.daemon = (
        True  # Permite que a aplicação finalize mesmo que a thread esteja rodando
    )
    thread.start()

    # Envia uma mensagem para o usuário
    flash(
        "A importação de dados foi iniciada em segundo plano. O processo pode levar vários minutos e o progresso será exibido no terminal do servidor.",
        "info",
    )

    # Redireciona o usuário de volta para a página inicial
    return redirect(url_for("main_bp.index"))
