
# ui/pdf_export.py (optional)
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def summary_to_pdf(sections: dict, file_path: str, title: str = "Prospectus Summary"):
    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4
    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, title); y -= 28
    c.setFont("Helvetica", 10)
    for k, v in sections.items():
        c.drawString(40, y, k.replace("_", " ").title()); y -= 16
        for line in v.split("\n"):
            c.drawString(54, y, line[:95]); y -= 12
            if y < 80: c.showPage(); y = height - 50
    c.save()
