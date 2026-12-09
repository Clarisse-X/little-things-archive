import json
import os
from google import genai
from google.genai import types

EMBEDDING_MODEL = "gemini-embedding-001"
WRITER_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY belum diatur di environment server.")
    return genai.Client(api_key=api_key)


def generate_memory_draft(raw_notes: str, category: str = "random happiness") -> dict:
    client = _get_client()
    prompt = f"""
    Kamu adalah asisten penulis jurnal kebahagiaan untuk aplikasi 'Little Things Archive'.
    Ubah catatan singkat berikut menjadi:
    1. "title": judul kenangan yang hangat (maksimal 60 karakter).
    2. "story": cerita kenangan yang rapi, tulus, dan natural (maksimal 2-3 kalimat).
    3. "caption": caption singkat 1 kalimat puitis/manis yang cocok dibagikan sebagai kutipan momen ini.

    Catatan pengguna: "{raw_notes}"
    Kategori: "{category}"

    Kembalikan HANYA dalam format JSON valid dengan kunci "title", "story", dan "caption".
    """
    last_error = None
    for model_name in WRITER_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.7,
                    http_options=types.HttpOptions(timeout=12000),
                ),
            )
            return json.loads(response.text)
        except Exception as err:
            last_error = err
            continue
    raise last_error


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