def extract_uploaded_file(upload):
    name=upload.name.lower()
    data=upload.getvalue()
    if name.endswith(".pdf"):
        try: import fitz
        except ImportError as e: raise RuntimeError("PyMuPDF missing. Run pip install -r requirements.txt") from e
        doc=fitz.open(stream=data,filetype="pdf")
        pages=[f"\n[PDF page {i}]\n{p.get_text('text')}" for i,p in enumerate(doc,1)]
        text="\n".join(pages).strip()
        if not text: raise ValueError("No selectable PDF text found. OCR scanned PDFs first or upload TXT.")
        return text
    if name.endswith((".txt",".md")): return data.decode("utf-8-sig",errors="replace").strip()
    raise ValueError("Supported formats: PDF, TXT, MD.")
