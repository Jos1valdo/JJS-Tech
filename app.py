import os
from dotenv import load_dotenv
from werkzeug.datastructures import MultiDict
from banco import criar_tabelas, resumo_painel, salvar_ordem
from functools import wraps
from flask import (Flask, render_template, abort, request, redirect, 
                   url_for, session, flash, send_from_directory)
from werkzeug.security import check_password_hash
from banco import (criar_tabelas, resumo_painel, salvar_ordem,
                   listar_ordens, mudar_status, buscar_ordem, listar_itens, listar_fotos,
                   adicionar_foto)
from fotos import salvar_imagem, PASTA_FOTOS, MAX_FOTOS_POR_ENVIO
from datetime import datetime

load_dotenv() # lê o arquivo .env

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
EMPRESA = {
    "nome": os.environ.get("EMPRESA_NOME", "Assistência Técnica"),
    "slogan": os.environ.get("EMPRESA, SLOGAN", ""),
    "telefone": os.environ.get("EMPRESA_TELEFONE", ""),
    "endereco": os.environ.get("EMPRESA_ENDERECO", ""),
    "cnpj": os.environ.get("EMPRESA_CNPJ", ""),
    "garantia_dias": os.environ.get("GARANTIA_DIAS", "90"),
    "validade_dias": os.environ.get("VALIDADE_ORCAMENTO_DIAS", "7"),
}
app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024  # 40 MB por envio
criar_tabelas()

def guardar_fotos(ordem_id, arquivos):
    """Salva as fotos válidas. Devolve (salvas, recusadas)."""
    arquivos = [a for a in arquivos if a and a.filename]
    salvas = 0
    recusadas = max(0, len(arquivos) - MAX_FOTOS_POR_ENVIO)

    for arquivo in arquivos[:MAX_FOTOS_POR_ENVIO]:
        nome = salvar_imagem(arquivo)
        if nome:
            adicionar_foto(ordem_id, nome)
            salvas += 1
        else:
            recusadas += 1

    return salvas, recusadas        # mesmo recuo do "for": fica FORA do laço

@app.errorhandler(413)
def envio_grande(erro):
    flash("O envio passou do limite de 40 MB. Mande menos fotos por vez.", erro)
    return redirect(request.referrer or url_for("index"))

USUARIOS = {
    "admin": os.environ["ADMIN_HASH"]
}

TITULOS = {
    "orcamento": "Orçamentos",
    "aprovado": "Serviços pendentes",
    "finalizado": "Finalizados",
}

NOMES_STATUS = {
    "orcamento": "Aguardando aprovação",
    "aprovado": "Em andamento",
    "finalizado": "Finalizado",
}
app.jinja_env.globals["NOMES_STATUS"] = NOMES_STATUS


@app.template_filter("brl")
def brl(valor):
    """1250.5 -> R$ 1.250,50"""
    texto = f"{valor or 0:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


@app.template_filter("data_br")
def data_br(texto):
    """'2026-12-17 14:30:00' -> '17/12/2026'"""
    if not texto:
        return "-"
    ano, mes, dia = texto[:10].split("-")
    return f"{dia}/{mes}/{ano}"

def login_required(funcao):
    @wraps(funcao)
    def protegida(*args, **kwargs):
        if "usuario" not in session:
            return redirect(url_for("login"))
        return funcao(*args, **kwargs)
    return protegida

@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip().lower()
        senha = request.form.get("senha", "")
        hash_salvo = USUARIOS.get(usuario)

        if hash_salvo and check_password_hash(hash_salvo, senha):
            session.clear()
            session["usuario"] = usuario
            return redirect(url_for("index"))

        flash("Usuário ou senha incorretos.")

    return render_template("login.html")

def para_numero(texto):
    """Converte '12.5' ou '12,5' em número. Vazio vira 0. Texto inválido gera ValueError."""
    texto = (texto or "").strip().replace(",", ".")
    return float(texto) if texto else 0.0

@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    #resumo = {
     #   "orcamento": {"qtd": 0, "valor": 0},
     #   "aprovado": {"qtd": 0, "valor": 0},
     #   "finalizado": {"qtd": 0, "valor": 0},
    #}
    return render_template("index.html", ativo="index", resumo=resumo_painel(), ultimas=listar_ordens(limite=5))

@app.route("/nova-os", methods=["GET", "POST"])
@login_required
def nova_os():
    if request.method == "GET":
        return render_template("nova_os.html", ativo="nova", dados=MultiDict())

    f = request.form
    erros = []

    cliente = f.get("cliente", "").strip()
    equipamento = f.get("equipamento", "").strip()
    if not cliente:
        erros.append("Informe o nome do cliente.")
    if not equipamento:
        erros.append("Informe o equipamento.")

    # Itens: só entram as linhas com descrição preenchida
    itens = []
    for descricao, valor in zip(f.getlist("item_descricao"), f.getlist("item_valor")):
        descricao = descricao.strip()
        if not descricao:
            continue
        try:
            numero = para_numero(valor)
        except ValueError:
            erros.append(f"Valor inválido no item: {descricao}")
            continue
        if numero < 0:
            erros.append(f"O valor não pode ser negativo: {descricao}")
            continue
        itens.append((descricao, numero))

    try:
        desconto = para_numero(f.get("desconto"))
    except ValueError:
        desconto = 0.0
        erros.append("Desconto inválido.")

    subtotal = sum(valor for _, valor in itens)
    if desconto < 0 or desconto > subtotal:
        erros.append("O desconto não pode ser negativo nem maior que o subtotal.")

    if erros:
        for erro in erros:
            flash(erro, "erro")
        return render_template("nova_os.html", ativo="nova", dados=f)

    dados = {
        "cliente": cliente,
        "telefone": f.get("telefone", "").strip(),
        "documento": f.get("documento", "").strip(),
        "equipamento": equipamento,
        "marca": f.get("marca", "").strip(),
        "serie": f.get("serie", "").strip(),
        "defeito": f.get("defeito", "").strip(),
        "acessorios": f.get("acessorios", "").strip(),
        "observacoes": f.get("observacoes", "").strip(),
        "desconto": desconto,
    }

    ordem_id = salvar_ordem(dados, itens)
    salvas, recusadas = guardar_fotos(ordem_id, request.files.getlist("fotos"))

    flash(f"OS nº {ordem_id} salva com sucesso. {salvas} foto(s) anexada(s).", "ok")
    if recusadas:
        flash(f"{recusadas} arquivo(s) não foram aceitos como foto. "
              "Você pode enviá-los de novo aqui nesta página.", "erro")
    return redirect(url_for("detalhe", ordem_id=ordem_id))

@app.route("/lista/<status>")
@login_required
def lista(status):
    if status not in TITULOS:
        abort(404)
    return render_template("lista.html", titulo=TITULOS[status], ativo=status, ordens=listar_ordens(status))

@app.route("/ordem/<int:ordem_id>/aprovar", methods=["POST"])
@login_required
def aprovar(ordem_id):
    if mudar_status(ordem_id, "aprovado"):
        flash(f"OS nº {ordem_id} aprovada. Ela já está em Serviços pendentes.", "ok")
    else:
        flash("Não foi possível aprovar: essa OS não está aguardando aprovação.", "erro")
    return redirect(url_for("lista", status="orcamento"))


@app.route("/ordem/<int:ordem_id>/finalizar", methods=["POST"])
@login_required
def finalizar(ordem_id):
    if mudar_status(ordem_id, "finalizado"):
        flash(f"OS nº {ordem_id} finalizada.", "ok")
    else:
        flash("Não foi possível finalizar: essa OS não está em andamento.", "erro")
    return redirect(url_for("lista", status="aprovado"))

@app.route("/ordem/<int:ordem_id>")
@login_required
def detalhe(ordem_id):
    ordem = buscar_ordem(ordem_id)
    if ordem is None:
        abort(404)
    return render_template("detalhe.html", ordem=ordem, ativo=ordem["status"],
                           itens=listar_itens(ordem_id), fotos=listar_fotos(ordem_id))


@app.route("/ordem/<int:ordem_id>/fotos", methods=["POST"])
@login_required
def enviar_fotos(ordem_id):
    if buscar_ordem(ordem_id) is None:
        abort(404)

    arquivos = [a for a in request.files.getlist("fotos") if a and a.filename]
    if not arquivos:
        flash("Escolha ao menos uma foto.", "erro")
    else:
        salvas, recusadas = guardar_fotos(ordem_id, arquivos)
        if salvas:
            flash(f"{salvas} foto(s) adicionada(s).", "ok")
        if recusadas:
            flash(f"{recusadas} arquivo(s) não foram aceitos como foto.", "erro")
    return redirect(url_for("detalhe", ordem_id=ordem_id))


@app.route("/fotos/<nome>")
@login_required
def foto(nome):
    return send_from_directory(PASTA_FOTOS, nome)


@app.route("/ordem/<int:ordem_id>/documento")
@login_required
def documento(ordem_id):
    ordem = buscar_ordem(ordem_id)
    if ordem is None:
        abort(404)

    com_fotos = request.args.get("fotos") == "1"

    return render_template(
        "documento.html",
        ordem=ordem,
        itens=listar_itens(ordem_id),
        fotos=listar_fotos(ordem_id) if com_fotos else [],
        com_fotos=com_fotos,
        empresa=EMPRESA,
        emitido=datetime.now().strftime("%d/%m/%Y às %H:%M"),
    )

if __name__ == "__main__":
    app.run(debug=True) 
