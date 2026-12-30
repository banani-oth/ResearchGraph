"""Téléchargements produits en mémoire à partir des seules lignes affichées."""
from io import BytesIO
from xml.sax.saxutils import escape
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, LongTable, TableStyle, Spacer
import streamlit as st


def propre(valeur):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(valeur))


def excel(lignes):
    sortie = BytesIO()
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "ResearchGraph"
    colonnes = list(lignes[0])
    feuille.append(colonnes)
    for ligne in lignes:
        feuille.append([propre(ligne[c]) if isinstance(ligne[c], str) else ligne[c] for c in colonnes])
    for cells in feuille:
        for cell in cells:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # Ne pas interpréter les titres comme formules.
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if cell.row == 1:
                cell.fill = PatternFill("solid", fgColor="202B29")
                cell.font = Font(color="DCFF49", bold=True)
            elif not cell.row % 2:
                cell.fill = PatternFill("solid", fgColor="EDF4F8")
    for i, c in enumerate(colonnes, 1):
        taille = max(len(c), *(len(str(r[c])) for r in lignes))
        feuille.column_dimensions[get_column_letter(i)].width = max(14, min(62, taille + 4))
    feuille.freeze_panes = "A2"
    feuille.auto_filter.ref = feuille.dimensions
    feuille.row_dimensions[1].height = 25
    classeur.save(sortie)
    return sortie.getvalue()


def pdf(lignes, titre):
    flux = BytesIO()
    doc = SimpleDocTemplate(flux, pagesize=landscape(A4), leftMargin=30, rightMargin=30,
                            bottomMargin=36, topMargin=32, title=titre, author="ResearchGraph")
    def pied(canvas, _):
        canvas.setFillColorRGB(.27, .34, .38)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(36, 19, f"ResearchGraph    /    {len(lignes)} résultats")
        canvas.drawRightString(805, 19, str(doc.page))
    style = ParagraphStyle("cell", fontName="Helvetica", fontSize=9, leading=12, textColor=colors.HexColor("#243534"))
    en_tete = ParagraphStyle("head", parent=style, fontName="Helvetica-Bold", textColor=colors.HexColor("#DCFF49"))
    cles = list(lignes[0])
    poids = [max(11, min(58, max(len(c), *(len(str(r[c])) for r in lignes)))) for c in cles]
    valeurs = [[Paragraph(escape(c), en_tete) for c in cles]]
    valeurs.extend([Paragraph(escape(propre(r[c])), style) for c in cles] for r in lignes)
    tableau = LongTable(valeurs, repeatRows=1, colWidths=[(doc.width-14)*p/sum(poids) for p in poids])
    tableau.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), "#202B29"),
                                  ("ROWBACKGROUNDS", (0,1), (-1,-1), ["#F1F6F9", "#FFFFFF"]),
                                  ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                                  ("TOPPADDING", (0,0), (-1,-1), 6),
                                  ("BOTTOMPADDING", (0,0), (-1,-1), 6)]))
    doc.build([Paragraph(escape(titre), ParagraphStyle("titre", fontName="Helvetica-Bold",
               fontSize=18, leading=23)), Spacer(1, 15), tableau], onFirstPage=pied, onLaterPages=pied)
    return flux.getvalue()


def telecharger(lignes, titre, cle):
    if not lignes:
        return
    with st.container(horizontal=True, key="export_" + cle):
        for ext, libelle, mime, produire in [
            ("pdf", "PDF", "application/pdf", lambda: pdf(lignes, titre)),
            ("xlsx", "Excel", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", lambda: excel(lignes))
        ]:
            st.download_button(libelle, produire, file_name=f"researchgraph-{cle}.{ext}", mime=mime,
                               icon=":material/download:", key=cle + ext, on_click="ignore")
