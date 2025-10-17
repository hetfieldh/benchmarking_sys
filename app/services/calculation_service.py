# app/services/calculation_service.py

import re

import pandas as pd

from app.utils.db_utils import get_db_engine
from app.utils.period_utils import get_last_12m_periods, get_previous_period


def get_empresas():
    """Busca a lista de empresas distintas do banco de dados."""
    engine = get_db_engine()
    if not engine:
        return [{"cd_cvm": "ERRO", "denom_cia": "Não foi possível conectar ao DB"}]

    try:
        query = (
            "SELECT DISTINCT CD_CVM, DENOM_CIA FROM demonstrativos ORDER BY DENOM_CIA;"
        )
        df_empresas = pd.read_sql(query, engine)

        # Se o dataframe estiver vazio, retorna lista vazia
        if df_empresas.empty:
            return []

        # Padroniza os nomes das colunas para minúsculas antes de retornar
        df_empresas.columns = df_empresas.columns.str.lower()

        return df_empresas.to_dict("records")

    except Exception as e:
        print(f"Erro ao buscar empresas: {e}")
        return [
            {"cd_cvm": "ERRO", "denom_cia": "Tabela 'demonstrativos' vazia ou com erro"}
        ]


def get_display_data(empresa_cvm, tipo_periodo):
    """
    Busca dados do DB, aplica as fórmulas do plano de contas e retorna um DataFrame
    pronto para exibição.
    """
    engine = get_db_engine()
    if not engine:
        return pd.DataFrame()

    # 1. Buscar plano de contas e dados brutos da empresa
    try:
        plano_contas_df = pd.read_sql(
            "SELECT * FROM plano_contas ORDER BY ordem;", engine
        )

        # O campo CD_BENCH é o que realmente liga os dados ao plano de contas
        query_dados = f"SELECT CD_BENCH, PERIODO, VL_CONTA FROM demonstrativos WHERE CD_CVM = '{empresa_cvm}' AND CD_BENCH IS NOT NULL;"
        dados_brutos_df = pd.read_sql(query_dados, engine)

        if dados_brutos_df.empty:
            return pd.DataFrame()

    except Exception as e:
        print(f"Erro ao ler dados do banco: {e}")
        return pd.DataFrame()

    # 2. Agrupar valores (caso haja múltiplas contas mapeadas para o mesmo CD_BENCH)
    dados_agrupados_df = (
        dados_brutos_df.groupby(["CD_BENCH", "PERIODO"])["VL_CONTA"].sum().reset_index()
    )

    # Renomear colunas para consistência
    dados_agrupados_df.rename(
        columns={"CD_BENCH": "cd_conta", "PERIODO": "periodo", "VL_CONTA": "vl_conta"},
        inplace=True,
    )

    # Garante que a coluna de valor seja numérica antes de pivotar.
    dados_agrupados_df["vl_conta"] = pd.to_numeric(
        dados_agrupados_df["vl_conta"], errors="coerce"
    )

    # 3. Pivotar os dados para ter períodos como colunas
    df_pivot = dados_agrupados_df.pivot_table(
        index="cd_conta", columns="periodo", values="vl_conta"
    ).fillna(0)

    # 4. Filtrar colunas com base no tipo de período selecionado
    if tipo_periodo == "Trimestral":
        periodos_filtrados = [p for p in df_pivot.columns if "_T" in str(p)]
    else:  # Anual
        periodos_filtrados = [p for p in df_pivot.columns if "_T" not in str(p)]

    if not periodos_filtrados:
        return pd.DataFrame()

    df_calculo = df_pivot[sorted(periodos_filtrados, reverse=True)].copy()
    all_available_periods = (
        df_pivot.columns.tolist()
    )  # Lista completa de períodos para LTM

    # 5. EXECUTAR OS CÁLCULOS
    # Iterar sobre o plano de contas, garantindo a ordem correta dos cálculos
    for _, conta in plano_contas_df.iterrows():
        cd_conta = conta["cd_conta"]
        formula = conta["formula"]

        # Se a conta não tem fórmula ou já existe (veio do DB), pula para a próxima
        if pd.isna(formula) or cd_conta in df_calculo.index:
            continue

        # Adiciona a linha da nova conta no DataFrame, inicializada com zeros
        df_calculo.loc[cd_conta] = 0

        # --- LÓGICA PARA FÓRMULAS ESPECIAIS (X-X) ---
        # Saldo Inicial
        if cd_conta == "b001":
            for period in df_calculo.columns:
                # O período anual é tratado como string, ex: '2024'
                # Para facilitar a lógica, usamos um marcador interno para anual
                period_logic = (
                    f"{period}__ANUAL__" if "_T" not in str(period) else str(period)
                )
                prev_period = get_previous_period(period_logic)

                # Remove o marcador para buscar na coluna correta
                prev_period_col = prev_period.replace("__ANUAL__", "")

                if prev_period_col in df_calculo.columns and "b026" in df_calculo.index:
                    df_calculo.at[cd_conta, period] = df_calculo.at[
                        "b026", prev_period_col
                    ]
            continue  # Pula para a próxima conta do plano

        # Contas com acumulado de 12 meses
        if cd_conta in ["d004", "d006", "d007", "d008"]:
            # Identifica as contas base necessárias para os cálculos LTM
            contas_ltm = re.findall(r"[a-d]\d{3}", formula)

            for period in df_calculo.columns:
                if "_T" not in str(period):
                    continue  # Cálculos LTM são apenas para trimestres

                last_12m = get_last_12m_periods(period, all_available_periods)
                if not last_12m:
                    continue

                valores_ltm = {}
                for c in contas_ltm:
                    if (
                        c in df_pivot.index
                    ):  # Usa df_pivot para buscar em todos os períodos
                        valores_ltm[c] = df_pivot.loc[c, last_12m].sum()
                    else:
                        valores_ltm[c] = 0

                # Tenta avaliar a fórmula com os valores acumulados
                try:
                    # Substitui os códigos pelos valores acumulados na string da fórmula
                    formula_eval = formula
                    for c, v in valores_ltm.items():
                        formula_eval = formula_eval.replace(c, str(v))

                    # Lógica para evitar divisão por zero
                    if re.search(r"/\s*0(\.0+)?\b", formula_eval):
                        result = 0.0
                    else:
                        result = eval(formula_eval, {"__builtins__": None}, {})
                    df_calculo.at[cd_conta, period] = result
                except:  # noqa: E722
                    df_calculo.at[cd_conta, period] = 0.0
            continue

        # --- LÓGICA PARA FÓRMULAS SIMPLES (X) ---
        contas_req = re.findall(
            r"[a-d]\d{3}", formula
        )  # Encontra todos os códigos (ex: a001, b023)

        for period in df_calculo.columns:
            formula_eval = formula
            is_calculable = True
            for c_req in contas_req:
                if c_req in df_calculo.index:
                    valor = df_calculo.at[c_req, period]
                    formula_eval = formula_eval.replace(c_req, str(valor))
                else:
                    is_calculable = False
                    break

            if is_calculable:
                try:
                    if re.search(r"/\s*0(\.0+)?\b", formula_eval):
                        result = 0.0
                    else:
                        result = eval(formula_eval, {"__builtins__": None}, {})
                    df_calculo.at[cd_conta, period] = result
                except:
                    df_calculo.at[cd_conta, period] = 0.0

    # 6. Formatação final
    # Juntar os dados calculados com as descrições do plano de contas
    plano_contas_df.set_index("cd_conta", inplace=True)
    df_final = plano_contas_df.join(df_calculo, how="inner")

    # Resetar o índice para ter 'cd_conta' como coluna novamente e ordenar
    df_final.reset_index(inplace=True)
    df_final.sort_values("ordem", inplace=True)

    # Reordenar colunas para a exibição
    colunas_info = ["cd_conta", "ds_conta"]
    colunas_periodo = df_calculo.columns.tolist()

    return df_final[colunas_info + colunas_periodo]
