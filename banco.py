import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(BASE_DIR, "instance")
CAMINHO_BANCO = os.path.join(PASTA, "banco.sqlite")


def conectar():
    os.makedirs(PASTA, exist_ok=True)
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row          # permite ler linha["cliente"]
    conexao.execute("PRAGMA foreign_keys = ON")  # ativa as chaves estrangeiras
    _garantir_tabelas(conexao)
    return conexao



def criar_tabelas():
    os.makedirs(PASTA, exist_ok=True)
    conexao = conectar()
    with conexao:
        conexao.executescript("""
            CREATE TABLE IF NOT EXISTS ordens (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente       TEXT NOT NULL,
                telefone      TEXT,
                documento     TEXT,
                equipamento   TEXT NOT NULL,
                marca         TEXT,
                serie         TEXT,
                defeito       TEXT,
                acessorios    TEXT,
                observacoes   TEXT,
                desconto      REAL NOT NULL DEFAULT 0,
                status        TEXT NOT NULL DEFAULT 'orcamento',
                criada_em     TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                aprovada_em   TEXT,
                finalizada_em TEXT
            );

            CREATE TABLE IF NOT EXISTS itens (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ordem_id  INTEGER NOT NULL REFERENCES ordens(id) ON DELETE CASCADE,
                descricao TEXT NOT NULL,
                valor     REAL NOT NULL DEFAULT 0
            );
        """)
    conexao.close()

def _garantir_tabelas(conexao):
    conexao.executescript("""
        CREATE TABLE IF NOT EXISTS ordens (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente       TEXT NOT NULL,
            telefone      TEXT,
            documento     TEXT,
            equipamento   TEXT NOT NULL,
            marca         TEXT,
            serie         TEXT,
            defeito       TEXT,
            acessorios    TEXT,
            observacoes   TEXT,
            desconto      REAL NOT NULL DEFAULT 0,
            status        TEXT NOT NULL DEFAULT 'orcamento',
            criada_em     TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            aprovada_em   TEXT,
            finalizada_em TEXT
        );

        CREATE TABLE IF NOT EXISTS itens (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            ordem_id  INTEGER NOT NULL REFERENCES ordens(id) ON DELETE CASCADE,
            descricao TEXT NOT NULL,
            valor     REAL NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS fotos (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            ordem_id    INTEGER NOT NULL REFERENCES ordens(id) ON DELETE CASCADE,
            arquivo     TEXT NOT NULL, 
            criada_em   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
    """)


def criar_tabelas():
    conectar().close()

def resumo_painel():
    """Quantidade e valor total das Ordem de Serviços em cada status."""
    resumo = {s: {"qtd": 0, "valor": 0} for s in ("orcamento", "aprovado", "finalizado")}

    conexao = conectar()
    linhas = conexao.execute("""
        SELECT status,
               COUNT(*)                 AS qtd,
               COALESCE(SUM(total), 0)  AS valor
        FROM (
            SELECT o.id, o.status,
                   COALESCE(SUM(i.valor), 0) - o.desconto AS total
            FROM ordens o
            LEFT JOIN itens i ON i.ordem_id = o.id
            GROUP BY o.id
        )
        GROUP BY status
    """).fetchall()
    conexao.close()

    for linha in linhas:
        resumo[linha["status"]] = {"qtd": linha["qtd"], "valor": linha["valor"]}
    return resumo

def salvar_ordem(dados, itens):
    """Grava a OS e seus itens numa única transação. Devolve o número da OS."""
    conexao = conectar()
    try:
        with conexao:   # confirma tudo no final, ou desfaz tudo se algo falhar
            cursor = conexao.execute(
                """
                INSERT INTO ordens
                    (cliente, telefone, documento, equipamento, marca,
                     serie, defeito, acessorios, observacoes, desconto)
                VALUES
                    (:cliente, :telefone, :documento, :equipamento, :marca,
                     :serie, :defeito, :acessorios, :observacoes, :desconto)
                """,
                dados,
            )
            ordem_id = cursor.lastrowid

            conexao.executemany(
                "INSERT INTO itens (ordem_id, descricao, valor) VALUES (?, ?, ?)",
                [(ordem_id, descricao, valor) for descricao, valor in itens],
            )
    finally:
        conexao.close()

    return ordem_id

def listar_ordens(status=None, limite=None):
    """Lista as OS com o total já calculado. Filtra por status e limita a quantidade, se pedido."""
    sql = """
        SELECT o.*, COALESCE(SUM(i.valor), 0) - o.desconto AS total
        FROM ordens o
        LEFT JOIN itens i ON i.ordem_id = o.id
    """
    parametros = []

    if status:
        sql += " WHERE o.status = ?"
        parametros.append(status)

    sql += " GROUP BY o.id ORDER BY o.id DESC"

    if limite:
        sql += " LIMIT ?"
        parametros.append(limite)

    conexao = conectar()
    linhas = conexao.execute(sql, parametros).fetchall()
    conexao.close()
    return linhas


# status novo -> (status de origem exigido, coluna onde gravar a data)
TRANSICOES = {
    "aprovado": ("orcamento", "aprovada_em"),
    "finalizado": ("aprovado", "finalizada_em"),
}


def mudar_status(ordem_id, novo_status):
    """Move a OS para o próximo status. Devolve True se mudou, False se a transição não era válida."""
    origem, coluna_data = TRANSICOES[novo_status]

    conexao = conectar()
    with conexao:
        cursor = conexao.execute(
            f"""
            UPDATE ordens
            SET status = ?, {coluna_data} = datetime('now', 'localtime')
            WHERE id = ? AND status = ?
            """,
            (novo_status, ordem_id, origem),
        )
    conexao.close()
    return cursor.rowcount == 1

def buscar_ordem(ordem_id):
    """Devolve a OS com subtotal e total, ou None se não existir."""
    conexao = conectar()
    ordem = conexao.execute(
        """
        SELECT o.*,
               COALESCE(SUM(i.valor), 0)               AS subtotal,
               COALESCE(SUM(i.valor), 0) - o.desconto  AS total
        FROM ordens o
        LEFT JOIN itens i ON i.ordem_id = o.id
        WHERE o.id = ?
        GROUP BY o.id
        """,
        (ordem_id,),
    ).fetchone()
    conexao.close()
    return ordem


def listar_itens(ordem_id):
    conexao = conectar()
    itens = conexao.execute(
        "SELECT * FROM itens WHERE ordem_id = ? ORDER BY id", (ordem_id,)
    ).fetchall()
    conexao.close()
    return itens


def listar_fotos(ordem_id):
    conexao = conectar()
    fotos = conexao.execute(
        "SELECT * FROM fotos WHERE ordem_id = ? ORDER BY id", (ordem_id,)
    ).fetchall()
    conexao.close()
    return fotos


def adicionar_foto(ordem_id, arquivo):
    conexao = conectar()
    with conexao:
        conexao.execute(
            "INSERT INTO fotos (ordem_id, arquivo) VALUES (?, ?)",
            (ordem_id, arquivo),
        )
    conexao.close()