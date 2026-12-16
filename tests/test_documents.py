"""Session 4 tests: secure upload, loaders, chunking, ask with citations."""

from library_assistant.services.chunking import Segment, chunk_segment

POLICIES = (
    b"Opening hours\n\n"
    b"The university library is open Sunday to Thursday from 8:00 AM to 8:00 PM. "
    b"On Saturday the library is open from 10:00 AM to 4:00 PM. "
    b"The library is closed on Friday.\n\n"
    b"Fines\n\n"
    b"The late return fine is 5 EGP per book per day.\n"
)


def make_pdf(text: str) -> bytes:
    """Build a minimal one-page PDF with real extractable text."""
    content = f"BT /F1 18 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n"
        + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{index} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_at = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode()
    pdf += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_at}\n%%EOF\n"
    ).encode()
    return bytes(pdf)


def test_upload_txt_and_ask_with_citation(client):
    uploaded = client.post(
        "/documents",
        files={"file": ("library-policies.txt", POLICIES, "text/plain")},
    )
    assert uploaded.status_code == 201
    document = uploaded.json()
    assert document["original_filename"] == "library-policies.txt"
    # Random disk name: not the user's filename, keeps only the extension.
    assert document["stored_filename"] != "library-policies.txt"
    assert document["stored_filename"].endswith(".txt")
    assert document["chunk_count"] >= 1

    answer = client.post(
        "/ask", json={"question": "When is the library open on Saturday?"}
    )
    assert answer.status_code == 200
    body = answer.json()
    assert "Saturday" in body["answer"]
    assert body["citations"]
    assert body["citations"][0]["document_name"] == "library-policies.txt"


def test_upload_markdown_keeps_section(client):
    md = b"# Catalog\n\n## Computer Science\n\n- Clean Code is on shelf CS-204.\n"
    uploaded = client.post(
        "/documents", files={"file": ("catalog.md", md, "text/markdown")}
    )
    assert uploaded.status_code == 201
    sections = [c["section"] for c in uploaded.json()["chunks"]]
    assert "Computer Science" in sections


def test_upload_pdf_keeps_page_number(client):
    pdf = make_pdf("The library opens at 8 in the morning")
    uploaded = client.post(
        "/documents", files={"file": ("hours.pdf", pdf, "application/pdf")}
    )
    assert uploaded.status_code == 201
    chunks = uploaded.json()["chunks"]
    assert chunks and chunks[0]["page"] == 1
    assert "library opens" in chunks[0]["text"]


def test_upload_rejects_disallowed_extension(client):
    response = client.post(
        "/documents", files={"file": ("evil.exe", b"MZ....", "application/octet-stream")}
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_document_type"


def test_upload_rejects_wrong_magic_bytes(client):
    # A PNG renamed to .txt must be caught by magic-byte sniffing.
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    response = client.post(
        "/documents", files={"file": ("photo.txt", png, "text/plain")}
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_document_type"

    # Plain text renamed to .pdf must also be caught (no %PDF- header).
    response = client.post(
        "/documents",
        files={"file": ("fake.pdf", b"just some text", "application/pdf")},
    )
    assert response.status_code == 415


def test_upload_rejects_oversize_file(client):
    big = b"a" * 5000  # test limit is 4096 bytes
    response = client.post(
        "/documents", files={"file": ("big.txt", big, "text/plain")}
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "document_too_large"


def test_upload_empty_file_is_400(client):
    response = client.post(
        "/documents", files={"file": ("empty.txt", b"", "text/plain")}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unreadable_document"


def test_list_documents(client):
    client.post(
        "/documents",
        files={"file": ("library-policies.txt", POLICIES, "text/plain")},
    )
    response = client.get("/documents")
    assert response.status_code == 200
    documents = response.json()["documents"]
    assert len(documents) == 1
    assert documents[0]["original_filename"] == "library-policies.txt"


def test_chunking_800_with_120_overlap():
    text = "x" * 2000
    chunks = chunk_segment(
        Segment(text=text, section="S"),
        document_id="doc1",
        document_name="big.txt",
        start_index=0,
        chunk_size=800,
        chunk_overlap=120,
    )
    assert [len(c.text) for c in chunks] == [800, 800, 640]
    # Overlap: chunk 2 starts 680 chars in, so its first 120 chars repeat
    # the last 120 chars of chunk 1 (identical here since text is all 'x',
    # so verify positions through a numbered text instead).
    numbered = "".join(str(i % 10) for i in range(2000))
    chunks = chunk_segment(
        Segment(text=numbered),
        document_id="doc1",
        document_name="big.txt",
        start_index=0,
        chunk_size=800,
        chunk_overlap=120,
    )
    assert chunks[1].text[:120] == chunks[0].text[-120:]
    assert all(c.section is None for c in chunks)
