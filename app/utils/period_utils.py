# app/utils/period_utils.py


def get_previous_period(period_str):
    """
    Calcula o período imediatamente anterior.
    Ex: '2024_2T' -> '2024_1T'
        '2024_1T' -> '2023' (fechamento anual anterior)
        '2024'    -> '2023'
    """
    if "__ANUAL__" in period_str:  # Tratamento para o caso de fechamento anual
        year = int(period_str.split("__")[0])
        return f"{year - 1}__ANUAL__"

    if "_T" in period_str:
        year, quarter_str = period_str.split("_")
        year = int(year)
        quarter = int(quarter_str[0])
        if quarter == 1:
            # O anterior ao 1T é o fechamento anual do ano anterior
            return f"{year - 1}__ANUAL__"
        else:
            return f"{year}_{quarter - 1}T"
    else:  # Se for um período anual, retorna o ano anterior
        year = int(period_str)
        return f"{year - 1}__ANUAL__"


def get_last_12m_periods(period_str, all_periods):
    """
    Retorna uma lista dos 4 últimos trimestres a partir do período atual.
    """
    if "_T" not in period_str:
        # Se o período for anual, não há "últimos 12 meses" para calcular,
        # pois o próprio valor já é o acumulado. Retorna o próprio período.
        return [period_str]

    # Ordena todos os períodos trimestrais disponíveis
    sorted_periods = sorted(
        [p for p in all_periods if "_T" in p],
        key=lambda x: (int(x.split("_")[0]), int(x.split("_")[1][0])),
    )

    try:
        current_index = sorted_periods.index(period_str)
    except ValueError:
        return []  # Período atual não encontrado

    # Pega o período atual e os 3 anteriores
    start_index = max(0, current_index - 3)
    last_4_quarters = sorted_periods[start_index : current_index + 1]

    # Garante que estamos retornando exatamente 4 trimestres, se disponíveis
    if len(last_4_quarters) < 4:
        # Poderia adicionar uma lógica para avisar que o cálculo pode ser impreciso
        pass

    return last_4_quarters
