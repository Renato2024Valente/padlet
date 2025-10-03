
import os
import sqlite3
from uuid import uuid4
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash

# ===== Config =====
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
DB_PATH = os.path.join(os.path.dirname(__file__), "photos.db")
ADMIN_PIN = os.environ.get("ADMIN_PIN", "1234")  # troque via variável de ambiente

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

# ===== DB Helpers =====
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS photos("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "filename TEXT NOT NULL,"
            "title TEXT,"
            "description TEXT,"
            "created_at TEXT NOT NULL"
            ")"
        )
init_db()

# ===== Routes =====
@app.get("/")
def index():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM photos ORDER BY id DESC").fetchall()
    return render_template("index.html", photos=rows, admin_pin_required=ADMIN_PIN != "")

@app.post("/upload")
def upload():
    file = request.files.get("file")
    title = request.form.get("title","").strip()
    description = request.form.get("description","").strip()
    if not file or file.filename == "":
        flash("Selecione uma imagem.", "error")
        return redirect(url_for("index"))

    # simples whitelist/extensão
    allowed = {"png","jpg","jpeg","gif","webp"}
    ext = file.filename.rsplit(".",1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed:
        flash("Formato não suportado. Envie PNG/JPG/GIF/WEBP.", "error")
        return redirect(url_for("index"))

    # nome único
    fname = f"{uuid4().hex}.{ext}"
    path = os.path.join(UPLOAD_DIR, fname)
    file.save(path)

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO photos(filename, title, description, created_at) VALUES (?,?,?,?)",
            (fname, title, description, datetime.utcnow().isoformat())
        )
    flash("Foto enviada com sucesso!", "ok")
    return redirect(url_for("index"))

@app.post("/delete/<int:photo_id>")
def delete(photo_id):
    pin = request.form.get("pin","")
    if pin != ADMIN_PIN:
        flash("PIN incorreto.", "error")
        return redirect(url_for("index"))

    with get_conn() as conn:
        row = conn.execute("SELECT filename FROM photos WHERE id=?", (photo_id,)).fetchone()
        if not row:
            flash("Foto não encontrada.", "error")
            return redirect(url_for("index"))
        # apaga arquivo
        filepath = os.path.join(UPLOAD_DIR, row["filename"])
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
        except Exception:
            pass
        conn.execute("DELETE FROM photos WHERE id=?", (photo_id,))
    flash("Foto excluída.", "ok")
    return redirect(url_for("index"))

@app.get("/uploads/<path:filename>")
def uploads(filename):
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=False)

if __name__ == "__main__":
    # Porta 5000 por padrão
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
