import json
import os
from google import genai
from google.genai import types

EMBEDDING_MODEL = "gemini-embedding-001"
WRITER_MODEL = "gemini-3.5-flash-lite"


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY belum diatur di environment server.")
    return genai.Client(api_key=api_key)


def generate_memory_draft(raw_notes: str, category: str = "random happiness") -> dict:
    """
    AI Memory Writer: Mengubah poin singkat pengguna menjadi judul dan cerita kenangan hangat.
    """
    client = _get_client()
    prompt = f"""
    Kamu adalah asisten penulis jurnal kebahagiaan untuk aplikasi 'Little Things Archive'.
    Ubah catatan singkat berikut menjadi sebuah kartu kenangan singkat yang hangat, tulus, dan natural (maksimal 2-3 kalimat untuk cerita).

    Catatan pengguna: "{raw_notes}"
    Kategori: "{category}"

    Kembalikan HANYA dalam format JSON valid dengan kunci "title" (maksimal 60 karakter) dan "story".
    """
    response = client.models.generate_content(
        model=WRITER_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    return json.loads(response.text)


def generate_embedding(text: str) -> list[float]:
    """
    Generate vector embedding (768 dimensi) dari teks kenangan untuk pgvector.
    """
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Teks untuk embedding tidak boleh kosong.")

    client = _get_client()
    result = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=clean_text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=768,
        ),
    )
    return result.embeddings[0].values