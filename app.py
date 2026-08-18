from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
import os
import re
import smtplib
from email.message import EmailMessage
from datetime import datetime

app = Flask(__name__)
app.secret_key = "armazon"

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "banco.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def strip_html(texto):
    if not texto:
        return ""
    return re.sub(r"<[^>]+>", "", texto)


def resumo_texto(html, limite=220):
    texto = strip_html(html).strip()
    if len(texto) <= limite:
        return texto
    return texto[:limite].rsplit(" ", 1)[0] + "..."


def tempo_leitura(html):
    texto = strip_html(html)
    palavras = len(texto.split())
    minutos = max(1, round(palavras / 200))
    return minutos


def add_column_if_missing(cursor, table_name, column_name, column_definition):
    cursor.execute(f"PRAGMA table_info({table_name})")
    existing = [row["name"] for row in cursor.fetchall()]
    if column_name not in existing:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}")


def lista_criadores(texto):
    if not texto:
        return []
    return [linha.strip() for linha in texto.splitlines() if linha.strip()]


def enviar_email_nova_noticia(titulo, resumo, link):
    EMAIL_REMETENTE = "SEUEMAIL@gmail.com"
    SENHA_EMAIL = "SUA_SENHA_DE_APP"

    if EMAIL_REMETENTE == "SEUEMAIL@gmail.com" or SENHA_EMAIL == "SUA_SENHA_DE_APP":
        return

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT email FROM inscritos")
    inscritos = cursor.fetchall()
    conn.close()

    if not inscritos:
        return

    for item in inscritos:
        destino = item["email"]

        try:
            msg = EmailMessage()
            msg["Subject"] = f"Nova notícia no UMC NEWS: {titulo}"
            msg["From"] = EMAIL_REMETENTE
            msg["To"] = destino
            msg.set_content(
                f"""Olá!

Temos uma nova notícia no UMC NEWS.

Título: {titulo}

Resumo:
{resumo}

Acesse:
{link}

UMC NEWS
"""
            )

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                smtp.login(EMAIL_REMETENTE, SENHA_EMAIL)
                smtp.send_message(msg)

        except Exception as e:
            print(f"Erro ao enviar para {destino}: {e}")


def criar_tabelas():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS noticias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titulo TEXT NOT NULL,
        conteudo TEXT NOT NULL,
        data TEXT NOT NULL,
        fonte TEXT NOT NULL,
        autor TEXT NOT NULL,
        categoria TEXT NOT NULL,
        destaque INTEGER DEFAULT 0,
        fixada INTEGER DEFAULT 0,
        views INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS imagens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        noticia_id INTEGER NOT NULL,
        arquivo TEXT NOT NULL,
        FOREIGN KEY (noticia_id) REFERENCES noticias(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config (
        id INTEGER PRIMARY KEY,
        email TEXT,
        criador TEXT,
        admin_login TEXT,
        admin_senha TEXT,
        recovery_key TEXT,
        home_views INTEGER DEFAULT 0
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inscritos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    INSERT OR IGNORE INTO config
    (id, email, criador, admin_login, admin_senha, recovery_key, home_views)
    VALUES
    (1, 'seuemail@exemplo.com', 'Seu Nome', 'armazon', '1234', 'armazon python', 0)
    """)

    add_column_if_missing(cursor, "config", "criadores", "TEXT")
    cursor.execute("UPDATE config SET criadores = COALESCE(criadores, criador) WHERE id = 1")

    conn.commit()
    conn.close()


criar_tabelas()


def buscar_config():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM config WHERE id = 1")
    config = cursor.fetchone()
    conn.close()
    return config


@app.route("/")
def index():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("UPDATE config SET home_views = home_views + 1 WHERE id = 1")
    conn.commit()

    q = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()

    base_query = "SELECT * FROM noticias WHERE 1=1"
    params = []

    if q:
        base_query += " AND (titulo LIKE ? OR conteudo LIKE ? OR autor LIKE ? OR fonte LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])

    if categoria:
        base_query += " AND categoria = ?"
        params.append(categoria)

    cursor.execute("""
    SELECT * FROM noticias
    WHERE destaque = 1
    ORDER BY id DESC
    LIMIT 1
    """)
    destaque = cursor.fetchone()

    cursor.execute("""
    SELECT * FROM noticias
    WHERE fixada = 1
    ORDER BY id DESC
    LIMIT 3
    """)
    fixadas = cursor.fetchall()

    final_query = base_query + " ORDER BY fixada DESC, id DESC"
    cursor.execute(final_query, params)
    noticias = cursor.fetchall()

    noticias_formatadas = []
    for noticia in noticias:
        cursor.execute(
            "SELECT arquivo FROM imagens WHERE noticia_id = ? ORDER BY id ASC",
            (noticia["id"],)
        )
        imagens = cursor.fetchall()
        noticia_dict = dict(noticia)
        noticia_dict["imagens"] = [img["arquivo"] for img in imagens]
        noticia_dict["resumo"] = resumo_texto(noticia["conteudo"])
        noticia_dict["tempo"] = tempo_leitura(noticia["conteudo"])
        noticias_formatadas.append(noticia_dict)

    destaque_formatado = None
    if destaque:
        cursor.execute(
            "SELECT arquivo FROM imagens WHERE noticia_id = ? ORDER BY id ASC",
            (destaque["id"],)
        )
        imgs_destaque = cursor.fetchall()
        destaque_formatado = dict(destaque)
        destaque_formatado["imagens"] = [img["arquivo"] for img in imgs_destaque]
        destaque_formatado["resumo"] = resumo_texto(destaque["conteudo"], 260)
        destaque_formatado["tempo"] = tempo_leitura(destaque["conteudo"])

    fixadas_formatadas = []
    for noticia in fixadas:
        cursor.execute(
            "SELECT arquivo FROM imagens WHERE noticia_id = ? ORDER BY id ASC",
            (noticia["id"],)
        )
        imgs = cursor.fetchall()
        n = dict(noticia)
        n["imagens"] = [img["arquivo"] for img in imgs]
        n["resumo"] = resumo_texto(noticia["conteudo"], 120)
        n["tempo"] = tempo_leitura(noticia["conteudo"])
        fixadas_formatadas.append(n)

    cursor.execute("SELECT DISTINCT categoria FROM noticias ORDER BY categoria ASC")
    categorias = [row["categoria"] for row in cursor.fetchall() if row["categoria"]]

    cursor.execute("SELECT * FROM config WHERE id = 1")
    config = cursor.fetchone()
    config_dict = dict(config)
    config_dict["lista_criadores"] = lista_criadores(config_dict.get("criadores", ""))

    conn.close()

    return render_template(
        "index.html",
        noticias=noticias_formatadas,
        destaque=destaque_formatado,
        fixadas=fixadas_formatadas,
        categorias=categorias,
        config=config_dict,
        q=q,
        categoria=categoria
    )


@app.route("/inscrever", methods=["POST"])
def inscrever():
    email = request.form.get("email", "").strip().lower()

    if not email:
        flash("Digite um e-mail válido.", "erro")
        return redirect("/")

    conn = conectar()
    cursor = conn.cursor()

    try:
        cursor.execute("INSERT INTO inscritos (email) VALUES (?)", (email,))
        conn.commit()
        flash("E-mail cadastrado com sucesso. Você receberá nossas novidades.", "sucesso")
    except sqlite3.IntegrityError:
        flash("Esse e-mail já está cadastrado.", "info")

    conn.close()
    return redirect("/")


@app.route("/noticia/<int:id>")
def noticia(id):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("UPDATE noticias SET views = views + 1 WHERE id = ?", (id,))
    conn.commit()

    cursor.execute("SELECT * FROM noticias WHERE id = ?", (id,))
    noticia = cursor.fetchone()

    if not noticia:
        conn.close()
        return "Notícia não encontrada", 404

    cursor.execute("SELECT arquivo FROM imagens WHERE noticia_id = ? ORDER BY id ASC", (id,))
    imagens = [row["arquivo"] for row in cursor.fetchall()]

    noticia_formatada = dict(noticia)
    noticia_formatada["imagens"] = imagens
    noticia_formatada["tempo"] = tempo_leitura(noticia["conteudo"])

    cursor.execute("""
    SELECT id, titulo, categoria
    FROM noticias
    WHERE id != ?
    ORDER BY id DESC
    LIMIT 5
    """, (id,))
    relacionadas = cursor.fetchall()

    cursor.execute("SELECT * FROM config WHERE id = 1")
    config = cursor.fetchone()
    config_dict = dict(config)
    config_dict["lista_criadores"] = lista_criadores(config_dict.get("criadores", ""))

    conn.close()

    return render_template(
        "noticia.html",
        noticia=noticia_formatada,
        relacionadas=relacionadas,
        config=config_dict
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        login_digitado = request.form.get("login", "").strip()
        senha_digitada = request.form.get("senha", "").strip()

        config = buscar_config()

        if login_digitado == config["admin_login"] and senha_digitada == config["admin_senha"]:
            session["logado"] = True
            return redirect("/admin")
        else:
            erro = "Login ou senha inválidos."

    return render_template("login.html", erro=erro)


@app.route("/esqueci", methods=["GET", "POST"])
def esqueci():
    erro = None
    sucesso = None

    if request.method == "POST":
        chave = request.form.get("chave", "").strip()
        nova = request.form.get("nova", "").strip()

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT recovery_key FROM config WHERE id = 1")
        recovery = cursor.fetchone()

        if chave == recovery["recovery_key"]:
            cursor.execute("UPDATE config SET admin_senha = ? WHERE id = 1", (nova,))
            conn.commit()
            sucesso = "Senha redefinida com sucesso."
        else:
            erro = "Palavra-chave incorreta."

        conn.close()

    return render_template("esqueci.html", erro=erro, sucesso=sucesso)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("logado"):
        return redirect("/login")

    conn = conectar()
    cursor = conn.cursor()

    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        conteudo = request.form.get("conteudo", "").strip()
        data = request.form.get("data", "").strip()
        fonte = request.form.get("fonte", "").strip()
        autor = request.form.get("autor", "").strip()
        categoria = request.form.get("categoria", "").strip()
        destaque = 1 if request.form.get("destaque") else 0
        fixada = 1 if request.form.get("fixada") else 0

        cursor.execute("""
        INSERT INTO noticias (titulo, conteudo, data, fonte, autor, categoria, destaque, fixada)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (titulo, conteudo, data, fonte, autor, categoria, destaque, fixada))
        noticia_id = cursor.lastrowid

        arquivos = request.files.getlist("imagens")
        for arquivo in arquivos:
            if arquivo and arquivo.filename:
                nome = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{arquivo.filename}"
                caminho = os.path.join(UPLOAD_FOLDER, nome)
                arquivo.save(caminho)

                cursor.execute("""
                INSERT INTO imagens (noticia_id, arquivo)
                VALUES (?, ?)
                """, (noticia_id, nome))

        conn.commit()

        resumo = resumo_texto(conteudo, 180)
        link = f"http://127.0.0.1:5000/noticia/{noticia_id}"
        conn.close()
        enviar_email_nova_noticia(titulo, resumo, link)
        flash("Notícia publicada com sucesso.", "sucesso")
        return redirect("/admin")

    cursor.execute("SELECT * FROM noticias ORDER BY fixada DESC, id DESC")
    noticias = cursor.fetchall()

    noticias_formatadas = []
    for noticia in noticias:
        cursor.execute("SELECT arquivo FROM imagens WHERE noticia_id = ? ORDER BY id ASC", (noticia["id"],))
        imagens = cursor.fetchall()
        n = dict(noticia)
        n["imagens"] = [img["arquivo"] for img in imagens]
        noticias_formatadas.append(n)

    cursor.execute("SELECT * FROM inscritos ORDER BY id DESC")
    inscritos = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM inscritos")
    total_inscritos = cursor.fetchone()["total"]

    cursor.execute("SELECT SUM(views) AS total_views FROM noticias")
    total_views_site = cursor.fetchone()["total_views"] or 0

    cursor.execute("""
    SELECT titulo, views
    FROM noticias
    ORDER BY views DESC, id DESC
    LIMIT 7
    """)
    ranking = cursor.fetchall()

    cursor.execute("SELECT * FROM config WHERE id = 1")
    config = cursor.fetchone()
    config_dict = dict(config)
    config_dict["lista_criadores"] = lista_criadores(config_dict.get("criadores", ""))

    conn.close()

    return render_template(
        "admin.html",
        noticias=noticias_formatadas,
        inscritos=inscritos,
        total_inscritos=total_inscritos,
        total_views_site=total_views_site,
        ranking=ranking,
        config=config_dict
    )


@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    if not session.get("logado"):
        return redirect("/login")

    conn = conectar()
    cursor = conn.cursor()

    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        conteudo = request.form.get("conteudo", "").strip()
        data = request.form.get("data", "").strip()
        fonte = request.form.get("fonte", "").strip()
        autor = request.form.get("autor", "").strip()
        categoria = request.form.get("categoria", "").strip()
        destaque = 1 if request.form.get("destaque") else 0
        fixada = 1 if request.form.get("fixada") else 0

        cursor.execute("""
        UPDATE noticias
        SET titulo = ?, conteudo = ?, data = ?, fonte = ?, autor = ?, categoria = ?, destaque = ?, fixada = ?
        WHERE id = ?
        """, (titulo, conteudo, data, fonte, autor, categoria, destaque, fixada, id))

        arquivos = request.files.getlist("imagens")
        for arquivo in arquivos:
            if arquivo and arquivo.filename:
                nome = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{arquivo.filename}"
                caminho = os.path.join(UPLOAD_FOLDER, nome)
                arquivo.save(caminho)

                cursor.execute("""
                INSERT INTO imagens (noticia_id, arquivo)
                VALUES (?, ?)
                """, (id, nome))

        conn.commit()
        conn.close()
        flash("Notícia atualizada com sucesso.", "sucesso")
        return redirect("/admin")

    cursor.execute("SELECT * FROM noticias WHERE id = ?", (id,))
    noticia = cursor.fetchone()

    cursor.execute("SELECT * FROM imagens WHERE noticia_id = ? ORDER BY id ASC", (id,))
    imagens = cursor.fetchall()

    conn.close()

    if not noticia:
        return "Notícia não encontrada", 404

    return render_template("editar.html", noticia=noticia, imagens=imagens)


@app.route("/deletar/<int:id>")
def deletar(id):
    if not session.get("logado"):
        return redirect("/login")

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT arquivo FROM imagens WHERE noticia_id = ?", (id,))
    imagens = cursor.fetchall()
    for img in imagens:
        caminho = os.path.join(UPLOAD_FOLDER, img["arquivo"])
        if os.path.exists(caminho):
            os.remove(caminho)

    cursor.execute("DELETE FROM imagens WHERE noticia_id = ?", (id,))
    cursor.execute("DELETE FROM noticias WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Notícia excluída com sucesso.", "sucesso")
    return redirect("/admin")


@app.route("/deletar-imagem/<int:id_imagem>/<int:id_noticia>")
def deletar_imagem(id_imagem, id_noticia):
    if not session.get("logado"):
        return redirect("/login")

    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT arquivo FROM imagens WHERE id = ?", (id_imagem,))
    img = cursor.fetchone()

    if img:
        caminho = os.path.join(UPLOAD_FOLDER, img["arquivo"])
        if os.path.exists(caminho):
            os.remove(caminho)

    cursor.execute("DELETE FROM imagens WHERE id = ?", (id_imagem,))
    conn.commit()
    conn.close()

    flash("Imagem removida com sucesso.", "sucesso")
    return redirect(url_for("editar", id=id_noticia))


@app.route("/remover-inscrito/<int:id>")
def remover_inscrito(id):
    if not session.get("logado"):
        return redirect("/login")

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inscritos WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Inscrito removido com sucesso.", "sucesso")
    return redirect("/admin")


@app.route("/config", methods=["POST"])
def config():
    if not session.get("logado"):
        return redirect("/login")

    email = request.form.get("email", "").strip()
    criadores = request.form.get("criadores", "").strip()

    primeira_linha = ""
    for linha in criadores.splitlines():
        if linha.strip():
            primeira_linha = linha.strip()
            break

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE config
    SET email = ?, criador = ?, criadores = ?
    WHERE id = 1
    """, (email, primeira_linha, criadores))
    conn.commit()
    conn.close()

    flash("Configurações salvas com sucesso.", "sucesso")
    return redirect("/admin")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)