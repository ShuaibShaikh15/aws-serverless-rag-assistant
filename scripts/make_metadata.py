import json, pathlib, re
for pdf in pathlib.Path(".").rglob("*.pdf"):
    dept = pdf.parent.name                      # finance / hr / it
    m = re.search(r"(20\d\d)", pdf.name)
    meta = {"metadataAttributes": {
        "department": dept,
        "doc_type": "report" if dept == "finance" else "policy",
        "year": int(m.group(1)) if m else 2025}}
    pdf.with_name(pdf.name + ".metadata.json").write_text(json.dumps(meta))
print("done")