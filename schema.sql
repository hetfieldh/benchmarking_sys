-- schema.sql

-- Garante que o banco de dados exista. Crie-o se não existir.
CREATE DATABASE IF NOT EXISTS benchmarking_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Usa o banco de dados para as operações seguintes.
USE benchmarking_db;

-- Tabela para armazenar as informações do plano de contas.
CREATE TABLE IF NOT EXISTS plano_contas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cd_conta VARCHAR(10) NOT NULL UNIQUE,
    ds_conta VARCHAR(255) NOT NULL,
    formula VARCHAR(255),
    ordem INT NOT NULL
);

-- Apaga a tabela 'demonstrativos' se ela já existir, para garantir a recriação com a estrutura correta.
DROP TABLE IF EXISTS demonstrativos;

-- Tabela principal que armazenará os dados importados (estrutura alinhada com o script Python).
CREATE TABLE demonstrativos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    CNPJ_CIA VARCHAR(20),
    DENOM_CIA VARCHAR(255),
    CD_CVM VARCHAR(10),
    CD_CONTA VARCHAR(50),
    DS_CONTA VARCHAR(255),
    GRUPO_DFP VARCHAR(255),
    DT_REFER DATE,
    DT_INI_EXERC DATE,
    DT_FIM_EXERC DATE,
    VL_CONTA DECIMAL(20, 2),
    MOEDA VARCHAR(10),
    ESCALA_MOEDA VARCHAR(20),
    ORDEM_EXERC VARCHAR(20),
    ST_CONTA_FIXA VARCHAR(5),
    VERSAO VARCHAR(20),
    COLUNA_DF VARCHAR(255),
    TIPO_DEMONSTRATIVO VARCHAR(50),
    TIPO_PER VARCHAR(10),
    PERIODO VARCHAR(20),
    ANO INT,
    FONTE VARCHAR(50),
    CD_BENCH VARCHAR(50),
    DS_BENCH VARCHAR(255)
);


-- Tabela para armazenar os indicadores calculados.
CREATE TABLE IF NOT EXISTS indicadores_acm (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    cd_cvm VARCHAR(20) NOT NULL,
    periodo VARCHAR(20) NOT NULL,
    cd_indicador VARCHAR(10) NOT NULL,
    vl_indicador DECIMAL(18, 2) NOT NULL
);

-- Populando a tabela plano_contas com os dados do ANEXO 2
-- Usamos INSERT IGNORE para não dar erro se os dados já existirem.
INSERT IGNORE INTO plano_contas (cd_conta, ds_conta, formula, ordem) VALUES
('a001', 'Receita Líquida', 'a001', 1),
('a002', 'Custos', 'a002', 2),
('a003', 'Lucro Bruto', 'a001 + a002', 3),
('a004', 'Margem Bruta %', 'a003 / a001', 4),
('a005', 'Despesas', 'a006 + a007', 5),
('a006', 'Comerciais / Vendas', 'a006', 6),
('a007', 'Gerais e Administrativas', 'a007', 7),
('a008', '% Despesas / Receita Líquida', 'a005 / a001', 8),
('a009', 'Avaliação a valor justo de Prop. para Investimentos', 'a009', 9),
('a010', 'EBITDA', 'a003 + a005', 10),
('a011', 'Margem EBITDA', 'a010 / a001', 11),
('a012', 'Depreciação', 'a012', 12),
('a013', 'Receitas e Despesas não Operacionais', 'a013', 13),
('a014', 'EBIT', 'a010 + a012 + a013', 14),
('a015', 'Margem EBIT', 'a014 / a001', 15),
('a016', 'Resultado Financeiro', 'a017 + a018', 16),
('a017', 'Receitas Financeiras', 'a017', 17),
('a018', 'Despesas Financeiras', 'a018', 18),
('a019', 'EBT', 'a014 + a016', 19),
('a020', 'Impostos IR / CS', 'a020', 20),
('a021', 'Taxa Efetiva %', '(a020 / a019)', 21),
('a022', 'Lucro Liquido', 'a019 + a020', 22),
('a023', 'Margem Lucro Líquido', 'a022 / a001', 23),
('b001', 'Saldo Inicial', 'b001', 24),
('b002', '(+) Entradas Operacionais', 'b002', 25),
('b003', '(-) Impostos PIS/COFINS/ISS', 'b003', 26),
('b004', '(-) Saídas Operacionais', 'b004', 27),
('b005', '(=) Fluxo de Caixa Operacional', 'b002 + b003 + b004', 28),
('b006', 'NOI', 'b006', 29),
('b007', 'Investimentos', 'b008 + b009 + b010', 30),
('b008', 'Capex Manutenção', 'b008', 31),
('b009', 'Novos Negócios', 'b009', 32),
('b010', 'Melhoria Ativos Existentes', 'b010', 33),
('b011', 'Compra e Venda de Ativos (Participação)', 'b011', 34),
('b012', 'Financiamentos', 'b013 + b014 + b015', 35),
('b013', 'Captações', 'b013', 36),
('b014', 'Amortizações', 'b014', 37),
('b015', 'Juros Financiamentos', 'b015', 38),
('b016', 'IRPJ / CSLL', 'b017', 39),
('b017', 'Impostos', 'b017', 40),
('b018', '(=) Fluxo de Caixa Livre', 'b005 + b007 + b011 + b012 + b016', 41),
('b019', 'Acionistas', 'b020 + b021 + b022 + b023 + b024 + b025', 42),
('b020', 'Ajustes Participação de Sócios', 'b020', 43),
('b021', 'Lucros Distribuídos', 'b021', 44),
('b022', 'Mútuos/ Empréstimos SPE', 'b022', 45),
('b023', 'Aportes', 'b023', 46),
('b024', 'Outros', 'b024', 47),
('b025', 'Dividendos para acionistas PF', 'b025', 48),
('b026', 'Saldo Final', 'b001 + b018 + b019', 49),
('b027', 'Saldo SPEs', 'b027', 50),
('b028', 'Saldo Final Terral', 'b026 - b027', 51),
('c001', 'Ativo Total', 'c002 + c003 + c004 + c005 + c006 + c007', 52),
('c002', 'Ativo Circulante', 'c002', 53),
('c003', 'Realizável a longo prazo', 'c003', 54),
('c004', 'Investimentos_', 'c004', 55),
('c005', 'Imobilizado', 'c005', 56),
('c006', 'Intangível', 'c006', 57),
('c007', 'Permanente', 'c007', 58),
('c008', 'Passivo Total', 'c009 + c010 + c011', 59),
('c009', 'Passivo Circulante', 'c009', 60),
('c010', 'Exigível a LP', 'c010', 61),
('c011', 'Patrimônio Líquido', 'c011', 62),
('d001', 'Dívida Bruta', 'd001', 63),
('d002', 'Caixa', 'b026', 64),
('d003', 'Dívida Líquida', 'd001 - d002', 65),
('d004', 'Dívida Bruta Acumulada / Ebitda últ. 12 meses', 'd001 / a010', 66),
('d005', 'Dívida Líquida Acumulada / Patrimônio Líquido', 'd003 / c011', 67),
('d006', 'Alavancagem', 'd003 / a010', 68),
('d007', 'ROE (Return on Equity)', 'a022 / c011', 69),
('d008', 'ROIC', '(a014 * (1 - (a020 / a019))) / (c011 + d003)', 70);
