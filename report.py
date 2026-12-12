"""PDF report of the last days (uses the fpdf2 library)."""
from fpdf import FPDF


def latin(text):
    """The built-in PDF fonts support Latin-1 only; other characters become '?'."""
    return str(text).encode("latin-1", "replace").decode("latin-1")


def build_pdf(username, target, rows):
    """rows: list of dicts with date, kcal, protein, fat, carbs. Returns the PDF as bytes."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, "Calorie Tracker - Weekly Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, latin(f"User: {username}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Daily target: {target} kcal", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    widths = [40, 30, 30, 25, 25]
    headers = ["Date", "kcal", "Protein (g)", "Fat (g)", "Carbs (g)"]
    pdf.set_font("Helvetica", "B", 11)
    for w, h in zip(widths, headers):
        pdf.cell(w, 8, h, border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 11)
    for r in rows:
        values = [r["date"], r["kcal"], r["protein"], r["fat"], r["carbs"]]
        for w, v in zip(widths, values):
            pdf.cell(w, 8, str(v), border=1)
        pdf.ln()
    days_with_food = [r for r in rows if r["kcal"] > 0]
    if days_with_food:
            avg_kcal = round(sum(r["kcal"] for r in days_with_food) / len(days_with_food), 1)
            avg_protein = round(sum(r["protein"] for r in days_with_food) / len(days_with_food), 1)
            avg_fat = round(sum(r["fat"] for r in days_with_food) / len(days_with_food), 1)
            avg_carbs = round(sum(r["carbs"] for r in days_with_food) / len(days_with_food), 1)
    else:
            avg_kcal = avg_protein = avg_fat = avg_carbs = 0

            pdf.set_font("Helvetica", "B", 11)
    for w, v in zip(widths, ["Average", avg_kcal, avg_protein, avg_fat, avg_carbs]):
        pdf.cell(w, 8, str(v), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 11)

    pdf.ln(4)
    if days_with_food:
            avg = round(sum(r["kcal"] for r in days_with_food) / len(days_with_food))
            pdf.cell(0, 7, f"Average on days with meals: {avg} kcal", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(0, 5, "Educational project. Estimates only, not medical advice.")
    return bytes(pdf.output())
