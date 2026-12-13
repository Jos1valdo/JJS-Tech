from flask import Flask, render_template, abort

app = Flask(__name__)

TITULOS = {
    "orcamento": "Orçamentos",
    "aprovado": "Serviços pendentes",
    "finalizado": "Finalizados",
}


@app.route("/")
def index():
    return render_template("index.html", ativo="index")


@app.route("/nova-os")
def nova_os():
    return render_template("nova_os.html", ativo="nova")


@app.route("/lista/<status>")
def lista(status):
    if status not in TITULOS:
        abort(404)
    return render_template("lista.html", titulo=TITULOS[status], ativo=status)

if __name__ == "__main__":
    app.run(debug=True) 