from app.retrieval.chunker import chunk_text


def test_chunk_text_preserves_order_and_overlap():
    text = " ".join(f"word{i}" for i in range(100))
    chunks = chunk_text(text, chunk_size=120, chunk_overlap=20)

    assert len(chunks) > 1
    assert [chunk.index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].metadata["start_offset"] == 0
    assert all(chunk.text for chunk in chunks)


def test_chunk_text_respects_paragraph_boundaries():
    text = "Paragraph one has methodology details.\n\nParagraph two discusses results."
    chunks = chunk_text(text, chunk_size=40, chunk_overlap=8)

    assert len(chunks) >= 2
    assert "methodology" in chunks[0].text.lower()


def test_empty_text_returns_no_chunks():
    assert chunk_text("   ", chunk_size=100, chunk_overlap=10) == []
