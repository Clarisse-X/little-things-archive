
import os
import re
import hmac
from datetime import date
from functools import wraps

from flask import Flask, jsonify, request, session
from sqlalchemy import or_
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, Memory, User
from ai_service import generate_memory_draft, generate_embedding

app = Flask(__name__)
app.logger.setLevel("INFO")

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("COOKIE_SECURE", "false").lower() == "true"

ADMIN_PIN = os.getenv("ADMIN_PIN")

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/little_things"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Silakan login terlebih dahulu"}), 401
        return func(*args, **kwargs)
    return wrapper


def verify_admin_pin():
    provided = request.headers.get("X-Admin-PIN", "")
    return bool(
        ADMIN_PIN and provided and hmac.compare_digest(provided, ADMIN_PIN)
    )


@app.before_request
def log_request():
    app.logger.info("%s %s", request.method, request.path)


ALLOWED_CATEGORIES = {
    "self-love", "friendship", "achievement", "family", "random happiness"
}


def validation_error(details):
    return jsonify({"error": "Validasi gagal", "details": details}), 400


def memory_to_dict(memory):
    return {
        "id": memory.id,
        "title": memory.title,
        "story": memory.story,
        "memory_date": memory.memory_date.isoformat(),
        "category": memory.category,
        "happiness_level": memory.happiness_level,
        "created_at": memory.created_at.isoformat(),
    }


def validate_memory_data(data, partial=False):
    details = {}
    cleaned = {}

    if not isinstance(data, dict):
        return {}, {"body": "Body harus berupa JSON object"}

    required = ["title", "story", "memory_date", "category", "happiness_level"]

    for field in required:
        if not partial and field not in data:
            details[field] = f"{field} wajib diisi"

    if "title" in data:
        value = data["title"]
        if not isinstance(value, str) or not value.strip():
            details["title"] = "Judul wajib diisi"
        elif len(value.strip()) > 150:
            details["title"] = "Judul maksimal 150 karakter"
        else:
            cleaned["title"] = value.strip()

    if "story" in data:
        value = data["story"]
        if not isinstance(value, str) or not value.strip():
            details["story"] = "Cerita wajib diisi"
        else:
            cleaned["story"] = value.strip()

    if "memory_date" in data:
        value = data["memory_date"]
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            details["memory_date"] = "Tanggal harus berformat YYYY-MM-DD"
        else:
            try:
                cleaned["memory_date"] = date.fromisoformat(value)
            except ValueError:
                details["memory_date"] = "Tanggal tidak valid"

    if "category" in data:
        value = data["category"]
        if not isinstance(value, str) or value not in ALLOWED_CATEGORIES:
            details["category"] = "Kategori tidak valid"
        else:
            cleaned["category"] = value

    if "happiness_level" in data:
        value = data["happiness_level"]
        if type(value) is not int or not 1 <= value <= 5:
            details["happiness_level"] = "Tingkat kebahagiaan harus angka 1 sampai 5"
        else:
            cleaned["happiness_level"] = value

    return cleaned, details


# AUTHENTICATION

@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    if not isinstance(username, str) or not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
        return jsonify({"error": "Username harus 3-30 karakter (huruf, angka, underscore)"}), 400

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({"error": "Password minimal 8 karakter"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username sudah digunakan"}), 409

    first_user = User.query.count() == 0

    user = User(
        username=username,
        password_hash=generate_password_hash(password)
    )

    try:
        db.session.add(user)
        db.session.commit()

        # Memory lama diberikan kepada akun pertama agar tidak hilang.
        if first_user:
            db.session.execute(
                db.text("UPDATE memories SET user_id = :uid WHERE user_id IS NULL"),
                {"uid": user.id}
            )
            db.session.commit()

        session.clear()
        session["user_id"] = user.id

        return jsonify({"message": "Registrasi berhasil", "username": user.username}), 201
    except Exception:
        db.session.rollback()
        app.logger.exception("Registration failed")
        return jsonify({"error": "Gagal membuat akun"}), 500


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    user = User.query.filter_by(username=username).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Username atau password salah"}), 401

    session.clear()
    session["user_id"] = user.id

    return jsonify({"message": "Login berhasil", "username": user.username}), 200


@app.post("/api/logout")
@login_required
def logout():
    session.clear()
    return jsonify({"message": "Logout berhasil"}), 200


@app.get("/api/me")
@login_required
def current_user():
    user = db.session.get(User, session["user_id"])
    if not user:
        session.clear()
        return jsonify({"error": "Akun tidak ditemukan"}), 401
    return jsonify({"id": user.id, "username": user.username}), 200


@app.get("/")
def home():
    return jsonify({"message": "Little Things Archive API is running!"})


@app.get("/health")
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({
            "status": "ok",
            "service": "little-things-archive-api",
            "database": "connected"
        }), 200
    except Exception:
        app.logger.exception("Database health check failed")
        return jsonify({"status": "error", "database": "unavailable"}), 503


@app.post("/api/verify-pin")
@login_required
def verify_pin_endpoint():
    data = request.get_json(silent=True) or {}
    provided_pin = data.get("pin", "")

    if not isinstance(provided_pin, str) or not provided_pin:
        return jsonify({"error": "PIN wajib diisi"}), 400

    if not verify_admin_pin_value(provided_pin):
        return jsonify({"error": "PIN Admin salah"}), 401

    return jsonify({"message": "PIN Admin benar"}), 200


def verify_admin_pin_value(provided):
    return bool(ADMIN_PIN and hmac.compare_digest(provided, ADMIN_PIN))


# AI MEMORY WRITER

@app.post("/api/ai/write-memory")
@login_required
def ai_write_memory():
    data = request.get_json(silent=True) or {}
    raw_notes = data.get("notes", "")
    category = data.get("category", "random happiness")

    if not isinstance(raw_notes, str) or not raw_notes.strip():
        return validation_error({"notes": "Catatan singkat wajib diisi"})

    try:
        draft = generate_memory_draft(raw_notes.strip(), category)
        return jsonify({
            "title": draft.get("title", "").strip(),
            "story": draft.get("story", "").strip(),
            "caption": draft.get("caption", "").strip()
        }), 200
    except Exception:
        app.logger.exception("AI Memory Writer failed")
        return jsonify({"error": "Gagal menghasilkan draf AI"}), 500


# VECTOR SEARCH: hanya mencari memory milik akun yang login.

@app.get("/api/memories/<int:memory_id>/similar")
@login_required
def get_similar_memories(memory_id):
    uid = session["user_id"]

    target = db.session.execute(
        db.text("""
            SELECT embedding FROM memories
            WHERE id = :id AND user_id = :uid
        """),
        {"id": memory_id, "uid": uid}
    ).fetchone()

    if not target or target[0] is None:
        return jsonify({"error": "Kenangan atau embedding tidak ditemukan"}), 404

    try:
        rows = db.session.execute(
            db.text("""
                SELECT id, title, story, memory_date, category, happiness_level,
                       1 - (embedding <=> :target_vec) AS similarity_score
                FROM memories
                WHERE user_id = :uid
                  AND id != :id
                  AND embedding IS NOT NULL
                ORDER BY embedding <=> :target_vec
                LIMIT 3
            """),
            {
                "id": memory_id,
                "uid": uid,
                "target_vec": str(target[0])
            }
        ).fetchall()

        return jsonify([
            {
                "id": r.id,
                "title": r.title,
                "story": r.story,
                "memory_date": r.memory_date.isoformat(),
                "category": r.category,
                "happiness_level": r.happiness_level,
                "similarity_score": round(float(r.similarity_score), 4)
            }
            for r in rows
        ]), 200
    except Exception:
        app.logger.exception("Vector search failed")
        return jsonify({"error": "Gagal mencari kenangan serupa"}), 500


# MEMORY CRUD

@app.get("/api/memories")
@login_required
def get_memories():
    query = Memory.query.filter_by(user_id=session["user_id"])

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(
            Memory.title.ilike(pattern),
            Memory.story.ilike(pattern)
        ))

    if category:
        if category not in ALLOWED_CATEGORIES:
            return validation_error({"category": "Kategori tidak valid"})
        query = query.filter(Memory.category == category)

    memories = query.order_by(
        Memory.memory_date.desc(), Memory.id.desc()
    ).all()

    return jsonify([memory_to_dict(m) for m in memories]), 200


@app.get("/api/memories/<int:memory_id>")
@login_required
def get_memory(memory_id):
    memory = Memory.query.filter_by(
        id=memory_id, user_id=session["user_id"]
    ).first()

    if not memory:
        return jsonify({"error": "Memory tidak ditemukan"}), 404

    return jsonify(memory_to_dict(memory)), 200


@app.post("/api/memories")
@login_required
def create_memory():
    data = request.get_json(silent=True)
    cleaned, details = validate_memory_data(data)

    if details:
        return validation_error(details)

    memory = Memory(**cleaned, user_id=session["user_id"])

    if hasattr(memory, "embedding"):
        try:
            memory.embedding = generate_embedding(f"{memory.title}. {memory.story}")
        except Exception:
            app.logger.warning("Embedding generation skipped/failed")

    try:
        db.session.add(memory)
        db.session.commit()
        return jsonify(memory_to_dict(memory)), 201
    except Exception:
        db.session.rollback()
        app.logger.exception("Create memory failed")
        return jsonify({"error": "Gagal menyimpan memory"}), 500


@app.put("/api/memories/<int:memory_id>")
@login_required
def update_memory(memory_id):
    if not verify_admin_pin():
        return jsonify({"error": "PIN Admin salah atau tidak valid"}), 401

    memory = Memory.query.filter_by(
        id=memory_id, user_id=session["user_id"]
    ).first()

    if not memory:
        return jsonify({"error": "Memory tidak ditemukan"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return validation_error({"body": "Body harus berupa JSON object yang tidak kosong"})

    cleaned, details = validate_memory_data(data, partial=True)
    if details:
        return validation_error(details)

    for field, value in cleaned.items():
        setattr(memory, field, value)

    if hasattr(memory, "embedding") and ("title" in cleaned or "story" in cleaned):
        try:
            memory.embedding = generate_embedding(f"{memory.title}. {memory.story}")
        except Exception:
            app.logger.warning("Embedding update skipped/failed")

    try:
        db.session.commit()
        return jsonify(memory_to_dict(memory)), 200
    except Exception:
        db.session.rollback()
        app.logger.exception("Update memory failed")
        return jsonify({"error": "Gagal memperbarui memory"}), 500


@app.delete("/api/memories/<int:memory_id>")
@login_required
def delete_memory(memory_id):
    if not verify_admin_pin():
        return jsonify({"error": "PIN Admin salah atau tidak valid"}), 401

    memory = Memory.query.filter_by(
        id=memory_id, user_id=session["user_id"]
    ).first()

    if not memory:
        return jsonify({"error": "Memory tidak ditemukan"}), 404

    deleted = memory_to_dict(memory)

    try:
        db.session.delete(memory)
        db.session.commit()
        return jsonify(deleted), 200
    except Exception:
        db.session.rollback()
        app.logger.exception("Delete memory failed")
        return jsonify({"error": "Gagal menghapus memory"}), 500


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

        # Menambahkan kolom ke tabel lama tanpa menghapus data.
        db.session.execute(db.text("""
            ALTER TABLE memories
            ADD COLUMN IF NOT EXISTS user_id INTEGER
            REFERENCES users(id)
        """))
        db.session.execute(db.text("""
            CREATE INDEX IF NOT EXISTS ix_memories_user_id
            ON memories(user_id)
        """))
        db.session.commit()

    app.run(host="0.0.0.0", port=5000, debug=False)
