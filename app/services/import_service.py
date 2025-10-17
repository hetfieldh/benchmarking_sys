# app/services/import_service.py

from io import BytesIO
from typing import Optional
from zipfile import ZipFile

import pandas as pd
import requests
from flask import current_app

from app.utils.db_utils import get_db_engine

# As constantes foram movidas para dentro da função ou serão lidas do config.
# Isso torna o serviço mais modular.


def run_full_import():
    """
    Executa o processo completo de download, tratamento e importação de dados
    para o banco de dados.
    """
    print("Iniciando o processo de importação...")

    # --------------------------------------------------------------------------------------
    # --> PARÂMETROS <--
    # --------------------------------------------------------------------------------------
    ANOS = [2023, 2024, 2025]  # Mantenha como desejar
    TIPO_PERIODO = ["ITR", "DFP"]
    TIPO_DEMONSTRATIVO = "con"
    DEMONSTRATIVOS = ["BPA", "BPP", "DMPL", "DRA", "DVA", "DFC_MD", "DFC_MI", "DRE"]
    EMPRESAS_CVM = [
        "008672",
        "020982",
        "022357",
        "014460",
        "016101",
        "020524",
        "020770",
        "021350",
        "025100",
        "017329",
        "018660",
        "021237",
        "021490",
        "015253",
        "026620",
    ]
    COLUNAS_PADRAO = [
        "CNPJ_CIA",
        "DENOM_CIA",
        "CD_CVM",
        "CD_CONTA",
        "DS_CONTA",
        "GRUPO_DFP",
        "DT_REFER",
        "DT_INI_EXERC",
        "DT_FIM_EXERC",
        "VL_CONTA",
        "MOEDA",
        "ESCALA_MOEDA",
        "ORDEM_EXERC",
        "ST_CONTA_FIXA",
        "VERSAO",
        "COLUNA_DF",
        "TIPO_DEMONSTRATIVO",
        "TIPO_PER",
        "PERIODO",
        "ANO",
        "FONTE",
        "CD_BENCH",
        "DS_BENCH",
    ]

    # ... (COLE TODAS AS SUAS FUNÇÕES AQUI: baixar_zip, processa_csv_do_zip, etc.) ...
    # vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv
    # Cole aqui, da linha def baixar_zip(...) até a linha return pd.DataFrame(columns=COLUNAS_PADRAO)

    # +++ INÍCIO DO CÓDIGO A SER COLADO +++
    # Baixa arquivos ZIP
    def baixar_zip(ano, tipo_periodo, tipo_demonstrativo, demonstrativos):
        url = f"http://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/{tipo_periodo}/DADOS/{tipo_periodo.lower()}_cia_aberta_{ano}.zip"
        try:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            with ZipFile(BytesIO(response.content)) as zf:
                datasets = {}
                for demonstrativo in demonstrativos:
                    nome_arquivo = f"{tipo_periodo.lower()}_cia_aberta_{demonstrativo}_{tipo_demonstrativo}_{ano}.csv"
                    if nome_arquivo in zf.namelist():
                        df = processa_csv_do_zip(zf, nome_arquivo, ano)
                        if not df.empty:
                            df["TIPO_PER"] = tipo_periodo
                            df["TIPO_DEMONSTRATIVO"] = demonstrativo
                            df["ANO"] = ano
                            df["FONTE"] = "CVM"
                            datasets[demonstrativo] = df
                return datasets
        except requests.exceptions.RequestException as e:
            print(f"Erro ao baixar dados da CVM para o ano {ano}: {e}")
            return {}

    # Processa os arquivos ZIP e lê arquivos CSV
    def processa_csv_do_zip(zip_file, nome_arquivo_csv, ano):
        try:
            with zip_file.open(nome_arquivo_csv) as f:
                lines = [
                    line.decode("ISO-8859-1").strip().split(";")
                    for line in f.readlines()
                ]
        except Exception as e:
            return pd.DataFrame()

        if not lines or len(lines) < 2:
            return pd.DataFrame()

        df = pd.DataFrame(lines[1:], columns=lines[0])

        if "CD_CONTA" in df.columns:
            df["CD_CONTA"] = df["CD_CONTA"].astype(str)
        if "CD_CVM" in df.columns:
            df["CD_CVM"] = df["CD_CVM"].astype(str)

        for col in ["DT_REFER", "DT_INI_EXERC", "DT_FIM_EXERC"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")

        if "DT_FIM_EXERC" in df.columns:
            df = df[df["DT_FIM_EXERC"].dt.year == ano]
        if "CD_CVM" in df.columns:
            df = df[df["CD_CVM"].isin(EMPRESAS_CVM)].copy()

        return df

    # Demonstrativos DFP (todos)
    def filtro_dfp(df, nome_demonstrativo, ano_arquivo):
        if nome_demonstrativo in ["BPA", "BPP"]:
            if "DT_FIM_EXERC" not in df.columns:
                return pd.DataFrame()
            mask = (
                (df["DT_FIM_EXERC"].dt.month == 12)
                & (df["DT_FIM_EXERC"].dt.day == 31)
                & (df["DT_FIM_EXERC"].dt.year == ano_arquivo)
            )
            out = df[mask].copy()
            if not out.empty:
                out["PERIODO"] = out["DT_FIM_EXERC"].dt.year.astype(str)
            return out

        required = ["DT_REFER", "DT_INI_EXERC", "DT_FIM_EXERC"]
        if not all(c in df.columns for c in required):
            return pd.DataFrame()
        mask = (
            (df["DT_REFER"].dt.month == 12)
            & (df["DT_REFER"].dt.day == 31)
            & (df["DT_INI_EXERC"].dt.month == 1)
            & (df["DT_INI_EXERC"].dt.day == 1)
            & (df["DT_FIM_EXERC"].dt.month == 12)
            & (df["DT_FIM_EXERC"].dt.day == 31)
            & (df["DT_FIM_EXERC"].dt.year == ano_arquivo)
        )
        out = df[mask].copy()
        if not out.empty:
            out["PERIODO"] = out["DT_FIM_EXERC"].dt.year.astype(str)
        return out

    # Demonstrativos ITR (DMPL, DVA, BPA e BPP)
    def filtro_itr_dmpl_dva(df, ano_arquivo):
        df = df[
            (df["DT_REFER"] == df["DT_FIM_EXERC"])
            & (
                df["DT_FIM_EXERC"]
                .dt.strftime("%m-%d")
                .isin(["03-31", "06-30", "09-30"])
            )
            & (df["DT_FIM_EXERC"].dt.year == ano_arquivo)
        ].copy()
        if df.empty:
            return df

        df["PERIODO"] = (
            df["DT_FIM_EXERC"].dt.year.astype(str)
            + "_"
            + df["DT_FIM_EXERC"].dt.month.map({3: "1T", 6: "2T", 9: "3T"})
        )

        return df

    # Demonstrativos ITR (DRE e DRA)
    def filtro_itr_dre_dra(df, ano_arquivo):
        def filtro_dre(dini, dfim):
            if pd.isna(dini) or pd.isna(dfim):
                return None
            ano = dfim.year
            if ano != ano_arquivo:
                return None
            if dini == pd.Timestamp(ano, 1, 1) and dfim == pd.Timestamp(ano, 3, 31):
                return f"{ano}_1T"
            if dini == pd.Timestamp(ano, 4, 1) and dfim == pd.Timestamp(ano, 6, 30):
                return f"{ano}_2T"
            if dini == pd.Timestamp(ano, 7, 1) and dfim == pd.Timestamp(ano, 9, 30):
                return f"{ano}_3T"
            return None

        df["PERIODO"] = df.apply(
            lambda r: filtro_dre(r["DT_INI_EXERC"], r["DT_FIM_EXERC"]), axis=1
        )

        return df[df["PERIODO"].notna()].copy()

    # Demonstrativos ITR (DFC_MD e DFC_MI)
    def filtro_itr_dfc(df, ano_arquivo):
        df = df[
            df["DT_FIM_EXERC"].dt.strftime("%m-%d").isin(["03-31", "06-30", "09-30"])
        ].copy()

        df = df[df["DT_FIM_EXERC"].dt.year == ano_arquivo]
        if df.empty:
            return df

        df["PERIODO"] = (
            df["DT_FIM_EXERC"].dt.year.astype(str)
            + "_"
            + df["DT_FIM_EXERC"].dt.month.map({3: "1T", 6: "2T", 9: "3T"})
        )

        return df

    # Pipeline de aplicação dos filtros
    def aplicar_filtros(df, nome_demonstrativo, tipo_periodo, ano):
        if df.empty:
            return df

        if tipo_periodo == "DFP":
            df = filtro_dfp(df, nome_demonstrativo, ano)
        elif tipo_periodo == "ITR":
            if nome_demonstrativo in ["DMPL", "DVA", "BPA", "BPP"]:
                df = filtro_itr_dmpl_dva(df, ano)
            elif nome_demonstrativo in ["DRE", "DRA"]:
                df = filtro_itr_dre_dra(df, ano)
            elif nome_demonstrativo in ["DFC_MD", "DFC_MI"]:
                df = filtro_itr_dfc(df, ano)

        return df

    # Gerar o dataframe da CVM
    def gerar_dataset_completo(anos, tipos_periodo, demonstrativos):
        lista_df_final = []
        demonstrativos_fluxo = ["DRE", "DRA", "DFC_MD", "DFC_MI", "DVA", "DMPL"]
        colunas_dfp_originais = []

        for ano in anos:
            print(f"Processando dados da CVM para o ano: {ano}")
            datasets_dfp = baixar_zip(ano, "DFP", "con", demonstrativos)
            datasets_itr = baixar_zip(ano, "ITR", "con", demonstrativos)

            for nome in demonstrativos:
                df_filtrado_dfp = pd.DataFrame()
                df_filtrado_itr = pd.DataFrame()

                if nome in datasets_dfp:
                    df_dfp = datasets_dfp[nome]
                    colunas_dfp_originais = df_dfp.columns.tolist()  # Captura colunas
                    df_filtrado_dfp = aplicar_filtros(df_dfp, nome, "DFP", ano)
                    if not df_filtrado_dfp.empty:
                        lista_df_final.append(df_filtrado_dfp.copy())

                if nome in datasets_itr:
                    df_itr = datasets_itr[nome]
                    df_filtrado_itr = aplicar_filtros(df_itr, nome, "ITR", ano)
                    if not df_filtrado_itr.empty:
                        lista_df_final.append(df_filtrado_itr.copy())

                if (
                    (nome in demonstrativos_fluxo)
                    and (not df_filtrado_dfp.empty)
                    and (not df_filtrado_itr.empty)
                ):
                    df_itr_para_soma = df_filtrado_itr[
                        df_filtrado_itr["PERIODO"].str.contains("T")
                    ].copy()
                    if not df_itr_para_soma.empty:
                        df_itr_para_soma["VL_CONTA"] = pd.to_numeric(
                            df_itr_para_soma["VL_CONTA"], errors="coerce"
                        )
                        soma_trimestres = (
                            df_itr_para_soma.groupby(
                                ["CNPJ_CIA", "CD_CVM", "CD_CONTA", "DS_CONTA"]
                            )["VL_CONTA"]
                            .sum()
                            .reset_index()
                        )
                        soma_trimestres.rename(
                            columns={"VL_CONTA": "VL_CONTA_itr_soma"}, inplace=True
                        )
                        chaves = ["CNPJ_CIA", "CD_CVM", "CD_CONTA", "DS_CONTA"]
                        df_4t = pd.merge(
                            df_filtrado_dfp, soma_trimestres, on=chaves, how="left"
                        )
                        df_4t["VL_CONTA_dfp"] = pd.to_numeric(
                            df_4t["VL_CONTA"], errors="coerce"
                        )
                        df_4t["VL_CONTA_itr_soma"] = pd.to_numeric(
                            df_4t["VL_CONTA_itr_soma"], errors="coerce"
                        )
                        df_4t["VL_CONTA"] = df_4t["VL_CONTA_dfp"] - df_4t[
                            "VL_CONTA_itr_soma"
                        ].fillna(0)
                        df_4t["PERIODO"] = f"{ano}_4T"
                        df_4t["TIPO_PER"] = "ITR"
                        lista_df_final.append(df_4t)

                elif (nome not in demonstrativos_fluxo) and (not df_filtrado_dfp.empty):
                    df_dfp_4t = df_filtrado_dfp.copy()
                    df_dfp_4t["PERIODO"] = f"{ano}_4T"
                    df_dfp_4t["TIPO_PER"] = "ITR"
                    lista_df_final.append(df_dfp_4t)

        if not lista_df_final:
            return pd.DataFrame()

        df_final = pd.concat(lista_df_final, ignore_index=True)
        # Assegurar que todas as colunas padrão existam
        for col in colunas_dfp_originais + [
            "TIPO_PER",
            "TIPO_DEMONSTRATIVO",
            "ANO",
            "FONTE",
            "PERIODO",
        ]:
            if col not in df_final.columns:
                df_final[col] = pd.NA
        return df_final

    # Importar e gerar a base local (CSV)
    def base_local():
        local_arquivo_csv = current_app.config["LOCAL_ARQUIVO_CSV"]
        if not local_arquivo_csv.endswith(".csv"):
            raise ValueError(
                "Formato de arquivo não suportado. Apenas .csv é permitido."
            )
        df = pd.read_csv(local_arquivo_csv, dtype=str)
        for col in df.columns:
            if col.startswith("DT_"):
                df[col] = pd.to_datetime(df[col], errors="coerce")
            elif col.startswith("VL_"):
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df

    # Importar e gerar a base XLSX
    def import_excel():
        local_arquivo_xlsx = current_app.config["LOCAL_ARQUIVO_XLSX"]
        if not local_arquivo_xlsx.endswith(".xlsx"):
            raise ValueError(
                "Formato de arquivo não suportado. Apenas .xlsx é permitido."
            )
        df = pd.read_excel(local_arquivo_xlsx, dtype=str)
        return df

    # +++ FIM DO CÓDIGO A SER COLADO +++

    # --------------------------------------------------------------------------------------
    # --> PIPELINE DE EXECUÇÕES <--
    # --------------------------------------------------------------------------------------
    print("Buscando dados da CVM...")
    df_cvm = gerar_dataset_completo(ANOS, TIPO_PERIODO, DEMONSTRATIVOS)

    print("Buscando dados locais da Terral (CSV e XLSX)...")
    df_terral = base_local()
    df_terral["FONTE"] = "Terral"
    df_contas = import_excel()
    df_contas = df_contas.dropna(subset=["CD_BENCH"])

    # --------------------------------------------------------------------------------------
    # --> TRATAMENTO DOS DATAFRAMES <--
    # --------------------------------------------------------------------------------------
    print("Tratando e unificando os dataframes...")
    df_cvm["CD_BENCH"] = None
    df_cvm["DS_BENCH"] = None
    df_terral["CD_BENCH"] = None
    df_terral["DS_BENCH"] = None

    map_cvm = (
        df_contas.sort_values(["CD_CVM", "DS_CVM"])
        .drop_duplicates(subset=["CD_CVM", "DS_CVM"], keep="first")
        .set_index(["CD_CVM", "DS_CVM"])[["CD_BENCH", "DS_BENCH"]]
    )
    chaves_cvm = list(zip(df_cvm["CD_CONTA"], df_cvm["DS_CONTA"]))
    df_cvm["CD_BENCH"] = pd.Series(chaves_cvm).map(map_cvm["CD_BENCH"]).values
    df_cvm["DS_BENCH"] = pd.Series(chaves_cvm).map(map_cvm["DS_BENCH"]).values

    map_terral = (
        df_contas.sort_values(["CD_TERRAL", "DS_TERRAL"])
        .drop_duplicates(subset=["CD_TERRAL", "DS_TERRAL"], keep="first")
        .set_index(["CD_TERRAL", "DS_TERRAL"])[["CD_BENCH", "DS_BENCH"]]
    )
    chaves_terral = list(zip(df_terral["CD_CONTA"], df_terral["DS_CONTA"]))
    df_terral["CD_BENCH"] = pd.Series(chaves_terral).map(map_terral["CD_BENCH"]).values
    df_terral["DS_BENCH"] = pd.Series(chaves_terral).map(map_terral["DS_BENCH"]).values

    df_total = pd.concat([df_cvm, df_terral], ignore_index=True)

    # Garantir que todas as colunas do df_total existam na tabela
    # e alinhar os nomes (Pandas usa lowercase por padrão em to_sql se não for especificado)
    df_total.rename(columns=str.upper, inplace=True)

    # --------------------------------------------------------------------------------------
    # --> INSERÇÃO NO BANCO DE DADOS <--
    # --------------------------------------------------------------------------------------
    engine = get_db_engine()
    if engine:
        try:
            print(
                f"Conectado ao banco de dados. Preparando para inserir {len(df_total)} registros..."
            )
            # Sobrescreve a tabela completamente a cada importação
            df_total.to_sql("demonstrativos", engine, if_exists="replace", index=False)
            print(
                "Importação concluída com sucesso! A tabela 'demonstrativos' foi atualizada."
            )
        except Exception as e:
            print(f"Ocorreu um erro ao inserir os dados no banco: {e}")
    else:
        print(
            "Não foi possível conectar ao banco de dados. A importação foi cancelada."
        )
