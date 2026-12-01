import sys
sys.path.insert(0, r"C:\Users\iostrouh\projects\ai-projects\ai-agent-corp-docs_v2\backend")

with open(r"C:\Users\iostrouh\test_import_result.txt", "w") as f:
    try:
        from app.integrations.docling_service import DoclingService
        from app.services.document.docling_client import DoclingClient

        f.write("Import successful\n")
        f.write(f"DoclingService has parse_document_in_chunks: {hasattr(DoclingService, 'parse_document_in_chunks')}\n")
        f.write(f"DoclingClient has parse_document: {hasattr(DoclingClient, 'parse_document')}\n")

        service = DoclingService()
        f.write(f"max_pages_per_chunk: {service.max_pages_per_chunk}\n")

        client = DoclingClient()
        f.write(f"DoclingClient created successfully\n")
    except Exception as e:
        f.write(f"Error: {e}\n")
        import traceback
        f.write(traceback.format_exc())