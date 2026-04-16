from docx import Document
import os

path = r"c:\SK\Projects\Auto-Linked\Fine_tuning\documents\P V Sai Krishna_ Hexaware.docx"

if os.path.exists(path):
    doc = Document(path)
    print("--- FULL TEXT START ---")
    for para in doc.paragraphs:
        print(para.text)
    print("--- FULL TEXT END ---")
    
    # Also check tables if any
    for i, table in enumerate(doc.tables):
        print(f"--- TABLE {i} ---")
        for row in table.rows:
            print(" | ".join(cell.text for cell in row.cells))
else:
    print(f"File not found: {path}")
