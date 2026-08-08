import os
import hashlib

import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

DATA_DIR = os.path.join(PROJECT_DIR, "data")
CHROMA_DIR = os.path.join(PROJECT_DIR, "chroma_db")


embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


chroma_client = chromadb.PersistentClient(
    path=CHROMA_DIR
)


collection = chroma_client.get_or_create_collection(
    name="workshop_documents"
)


def extract_text_from_pdf(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)

    texts = []

    for page in reader.pages:
        text = page.extract_text()

        if text:
            texts.append(text)

    return "\n".join(texts)


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
):
    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def create_embedding(text: str):
    embedding = embedding_model.encode(
        text,
        normalize_embeddings=True,
    )

    return embedding.tolist()


def document_exists(source_name: str):
    try:
        result = collection.get(
            where={
                "source": source_name
            }
        )

        return len(
            result.get("ids", [])
        ) > 0

    except Exception:
        return False


def ingest_pdf(pdf_path: str):
    if not os.path.exists(pdf_path):
        print(
            f"Không tìm thấy PDF: {pdf_path}"
        )
        return

    source_name = os.path.basename(pdf_path)

    if document_exists(source_name):
        print(
            f"PDF đã tồn tại: {source_name}"
        )
        return

    text = extract_text_from_pdf(
        pdf_path
    )

    chunks = chunk_text(text)

    if not chunks:
        print(
            f"PDF không có nội dung: {source_name}"
        )
        return

    print(
        f"Đang xử lý {source_name}: "
        f"{len(chunks)} chunks"
    )

    for index, chunk in enumerate(chunks):
        embedding = create_embedding(
            chunk
        )

        raw_id = f"{source_name}-{index}"

        chunk_id = hashlib.md5(
            raw_id.encode("utf-8")
        ).hexdigest()

        collection.add(
            ids=[
                chunk_id
            ],
            documents=[
                chunk
            ],
            embeddings=[
                embedding
            ],
            metadatas=[
                {
                    "source": source_name,
                    "chunk": index,
                }
            ],
        )

    print(
        f"Đã đưa {source_name} vào ChromaDB."
    )


def search_document(
    query: str,
    top_k: int = 3,
):
    try:
        count = collection.count()

        if count == 0:
            return ""

        query_embedding = create_embedding(
            query
        )

        result = collection.query(
            query_embeddings=[
                query_embedding
            ],
            n_results=min(
                top_k,
                count
            ),
        )

        documents = result.get(
            "documents",
            [[]]
        )[0]

        if not documents:
            return ""

        context = []

        for i, document in enumerate(
            documents
        ):
            context.append(
                f"[Tài liệu {i + 1}]\n"
                f"{document}"
            )

        return "\n\n".join(context)

    except Exception as e:
        print(
            "Lỗi RAG:",
            e
        )
        return ""


def ingest_default_documents():
    os.makedirs(
        DATA_DIR,
        exist_ok=True
    )

    pdf_files = [
        filename
        for filename in os.listdir(DATA_DIR)
        if filename.lower().endswith(".pdf")
    ]

    if not pdf_files:
        print(
            "Chưa có file PDF trong thư mục data."
        )
        return

    for filename in pdf_files:
        path = os.path.join(
            DATA_DIR,
            filename
        )

        try:
            ingest_pdf(path)

        except Exception as e:
            print(
                f"Lỗi ingest {filename}: {e}"
            )