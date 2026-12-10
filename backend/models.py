
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from pgvector.sqlalchemy import Vector

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=func.now()
    )

    memories = db.relationship("Memory", backref="owner", lazy=True)


class Memory(db.Model):
    __tablename__ = "memories"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    story = db.Column(db.Text, nullable=False)
    memory_date = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    happiness_level = db.Column(db.Integer, nullable=False)
    photo_path = db.Column(db.String(255), nullable=True)
    embedding = db.Column(Vector(768), nullable=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
        index=True
    )
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=func.now()
    )
