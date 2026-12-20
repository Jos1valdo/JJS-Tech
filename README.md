# Sistema de Ordens de Serviço para Assistência Técnica

Sistema web para gerenciar ordens de serviço (OS) e orçamentos de uma assistência técnica, desenvolvido com Python e Flask. O projeto nasceu da necessidade do meu próprio negócio, a JJS Tech, e tem como objetivo substituir o talão de papel por um registro digital, organizado e seguro.

> **Status:** em desenvolvimento. Veja o que já está pronto e o que falta em [Funcionalidades](#funcionalidades).

![Visão geral do sistema](docs/visao-geral.png)

## O problema

Em muitas assistências técnicas de bairro, a ordem de serviço ainda é feita em talão de papel. Na prática, isso gera situações recorrentes:

- O cliente perde a via e, na retirada, não consegue comprovar que o aparelho é dele.
- O técnico, com vários equipamentos na bancada, não sabe identificar o dono de cada um sem o papel.
- Não há registro do estado em que o aparelho chegou, o que abre espaço para discussões sobre danos e acessórios.
- Consultar o histórico de um cliente ou saber quanto há em serviços pendentes exige revirar papéis.

## A solução

Um sistema web em que cada aparelho que entra na assistência vira um registro com dados do cliente, defeito relatado, acessórios deixados, serviços e valores, e (em breve) fotos do estado do equipamento na entrada. A OS segue um fluxo claro de status, do orçamento até o serviço finalizado, e pode ser entregue ao cliente em PDF.

## Funcionalidades

### Implementado

- [x] Login com senha protegida por hash e controle de sessão
- [x] Botão de sair e identificação do usuário logado
- [x] Proteção de todas as rotas do sistema (acesso apenas autenticado)
- [x] Painel "Visão Geral" com quantidade e valor total de OS por status, calculados direto do banco
- [x] Formulário de nova OS com dados do cliente, equipamento, defeito relatado e acessórios
- [x] Serviços e peças com quantos itens forem necessários, cada um com descrição e valor
- [x] Cálculo automático de subtotal, desconto e total
- [x] Modelagem do banco de dados com relacionamento entre ordens e itens
- [x] Interface responsiva, para uso no computador e no celular
- [x] Identidade visual própria (logo, ícone da aba e paleta de cores)

### Em desenvolvimento

- [ ] Salvar a OS pelo formulário no banco de dados
- [ ] Listagens por status: orçamentos, serviços pendentes e finalizados
- [ ] Fluxo de status: orçamento, aprovado e finalizado, com registro de data de cada etapa
- [ ] Upload de fotos do aparelho na entrada (com abertura direta da câmera no celular)
- [ ] Documento da OS pronto para impressão e geração de PDF
- [ ] Edição e exclusão de ordens de serviço
- [ ] Busca por cliente, equipamento ou número da OS
- [ ] Histórico de ordens por cliente
- [ ] Faturamento mensal no painel
- [ ] Cadastro de usuários e troca de senha

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3 |
| Framework web | Flask |
| Templates | Jinja2 |
| Banco de dados | SQLite |
| Front-end | HTML5, CSS3 (Grid, Flexbox, variáveis CSS, media queries) e JavaScript |
| Segurança | Werkzeug (hash de senha) e sessões assinadas do Flask |

## Estrutura do projeto

```
sistema-os/
├── app.py                 # rotas, login e configuração do Flask
├── banco.py               # conexão, criação das tabelas e consultas
├── teste_banco.py         # script de desenvolvimento para inserir uma OS de teste
├── requirements.txt       # dependências do projeto
├── templates/
│   ├── base.html          # estrutura comum: menu lateral e rodapé do menu
│   ├── login.html         # tela de acesso
│   ├── index.html         # Visão Geral (painel)
│   ├── nova_os.html       # formulário de ordem de serviço
│   └── lista.html         # listagem por status
├── static/
│   ├── css/estilo.css     # estilos e layout responsivo
│   ├── js/
│   │   ├── menu.js        # menu recolhível no celular
│   │   └── nova_os.js     # itens dinâmicos e cálculo do total
│   └── img/               # logo e favicon
└── instance/
    └── banco.sqlite       # banco de dados (gerado automaticamente, fora do Git)
```

## Modelo de dados

Uma ordem de serviço possui vários itens (relação um para muitos). Ao excluir uma OS, seus itens são removidos junto (`ON DELETE CASCADE`).

```
ordens                                itens
+---------------+                     +-------------+
| id (PK)       |<---------+          | id (PK)     |
| cliente       |          |          | ordem_id FK |---+
| telefone      |          +----------| descricao   |   |
| documento     |                     | valor       |   |
| equipamento   |                     +-------------+   |
| marca         |                                       |
| serie         |<--------------------------------------+
| defeito       |
| acessorios    |
| observacoes   |
| desconto      |
| status        |   orcamento | aprovado | finalizado
| criada_em     |
| aprovada_em   |
| finalizada_em |
+---------------+
```

Os valores são sempre passados ao banco por parâmetros (`?`), o que protege contra SQL injection.

## Como executar localmente

Pré-requisito: Python 3.9 ou superior.

**1. Clone o repositório**

```bash
git clone https://github.com/SEU-USUARIO/sistema-os.git
cd sistema-os
```

**2. Crie e ative o ambiente virtual**

```powershell
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

**3. Instale as dependências**

```bash
pip install -r requirements.txt
```

**4. Configure o acesso**

Gere o hash da senha que você quer usar:

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('SUA_SENHA'))"
```

No `app.py`, cole o resultado no dicionário `USUARIOS`:

```python
USUARIOS = {
    "admin": "COLE_O_HASH_AQUI"
}
```

Opcionalmente, defina uma chave secreta própria para as sessões:

```bash
# Windows (PowerShell)
$env:SECRET_KEY = "uma-chave-longa-e-aleatoria"

# Linux / macOS
export SECRET_KEY="uma-chave-longa-e-aleatoria"
```

Uma boa chave pode ser gerada com `python -c "import secrets; print(secrets.token_hex(32))"`.

**5. Inicie o servidor**

```bash
python -m flask --app app run --debug
```

Acesse `http://127.0.0.1:5000` e entre com o usuário `admin` e a senha definida no passo 4. O banco de dados é criado automaticamente na primeira execução.

**Acesso pelo celular (mesma rede Wi-Fi):** inicie com `--host=0.0.0.0` e abra no celular o IP do computador, por exemplo `192.168.0.15:5000`. Use apenas em rede confiável e nunca com o modo debug exposto na internet.

## Segurança

- Senhas nunca são armazenadas em texto, apenas o hash gerado pelo Werkzeug.
- A mensagem de erro de login é a mesma para usuário inexistente e senha incorreta.
- As sessões são assinadas com `SECRET_KEY`; em produção, ela deve vir de variável de ambiente e nunca do código.
- Todas as consultas ao banco usam parâmetros, sem concatenação de texto.
- O diretório `instance/` (banco de dados com dados de clientes) não deve ser versionado.

## Roadmap

1. Persistência completa da OS e listagens por status
2. Fluxo de aprovação e finalização
3. Upload de fotos e documento em PDF
4. Busca, histórico por cliente e painel de faturamento
5. Usuários no banco de dados, troca de senha e proteção contra tentativas repetidas de login
6. Publicação online com HTTPS
7. Evolução para um produto utilizável por outras assistências técnicas

## O que este projeto me ensinou

- Estruturar uma aplicação Flask com rotas, templates e herança de layout
- Modelar um banco relacional e escrever consultas SQL com agregações e junções
- Implementar autenticação com sessões e hash de senha
- Construir uma interface responsiva sem frameworks de CSS
- Manipular o DOM com JavaScript puro para criar formulários dinâmicos

## Autor

**[Seu nome]**
Estudante de [seu curso] e fundador da JJS Tech.

LinkedIn: [link do seu perfil]
GitHub: [link do seu perfil]

## Licença

Projeto de uso pessoal e de portfólio. Todos os direitos reservados ao autor. A licença será definida quando o sistema for aberto para uso comercial.
