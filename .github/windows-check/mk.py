from pptx import Presentation
from pptx.util import Inches
import openpyxl, datetime as dt, docx
LINES=[[("Platelets 10",0),("9",1),("/L",0)],[("H",0),("2",-1),("O",0)],[("Na",0),("+",1),(" and Ca",0),("2+",1)],[("give fluids",0),("1",1),(" first",0)],[("10",0),("-3",1),(" M",0)]]
p=Presentation()
s=p.slides.add_slide(p.slide_layouts[0]); s.shapes.title.text="Renal Lecture"; s.placeholders[1].text="Dr Example"
s=p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text="Hyponatremia ≤ 135 & workup"
tf=s.placeholders[1].text_frame; tf.text="Check osmolality"; q=tf.add_paragraph(); q.text="Then urine Na <20"; q.level=1
s.notes_slide.notes_text_frame.text="Say this is on the exam."
s=p.slides.add_slide(p.slide_layouts[5]); s.shapes.title.text="Table"
t=s.shapes.add_table(2,2,Inches(1),Inches(2),Inches(5),Inches(1)).table; t.cell(0,0).text="Drug"; t.cell(0,1).text="Dose"; t.cell(1,0).text="Lithium"; t.cell(1,1).text="300"
g=s.shapes.add_group_shape(); tb=g.shapes.add_textbox(0,0,Inches(2),Inches(1)); tb.text_frame.text="grouped 日本 text"
# reorder: move last slide first
l=p.slides._sldIdLst; x=list(l)[2]; l.remove(x); l.insert(0,x)
p.save("a.pptx")
w=openpyxl.Workbook(); a=w.active; a.title="Scores"; a.append(["Date","Topic","Score","OK"]); a.append([dt.date(2026,12,1),"Siadh | x",72.5,True]); a.append([dt.datetime(2026,12,2,9,30),"日本",0.1+0.2,None]); a["H9"]="far"; b=w.create_sheet("Hidden"); b.append(["secret"]); b.sheet_state="hidden"; w.create_sheet("Empty"); w.save("a.xlsx")
d=docx.Document(); d.add_heading("Shock",1); d.add_paragraph("MAP < 65 & lactate ≥ 2\tthen fluids"); tt=d.add_table(1,2); tt.cell(0,0).text="c1"; tt.cell(0,1).text="c2"; d.save("a.docx")
open("b.html","w",encoding="utf8").write("<html><head><title>No</title></head><body><h1>Shock ≥</h1><p>Low <b>MAP</b> &amp; café “quoted” 日本 😀 text.</p><ul><li>fluids</li><li>pressors</li></ul><table><tr><td>a</td><td>b</td></tr></table></body></html>")
import zipfile
open("c.rtf","w").write(r"{\rtf1\ansi\ansicpg1252 {\b Syncope} notes\par Head CT isn\'92t first \u8804? 65\par}")
with zipfile.ZipFile("c.odt","w") as z:
    z.writestr("mimetype","application/vnd.oasis.opendocument.text")
    z.writestr("content.xml",'<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text><text:h text:outline-level="1">Shock ≥</text:h><text:p>Fluids first</text:p></office:text></office:body></office:document-content>')
with zipfile.ZipFile("c.epub","w") as z:
    z.writestr("mimetype","application/epub+zip")
    z.writestr("META-INF/container.xml",'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    z.writestr("c.opf",'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata/><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>')
    z.writestr("a.xhtml",'<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Chapter</h1><p>Text ≤ 5</p></body></html>')

# raised and lowered text, in real files
d=docx.Document()
for l in LINES:
    q=d.add_paragraph()
    for x,u in l:
        z=q.add_run(x)
        if u: setattr(z.font,"superscript" if u>0 else "subscript",True)
d.save("raised.docx")
p=Presentation(); s=p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text="Labs"; tf=s.placeholders[1].text_frame
w=openpyxl.Workbook(); a=w.active
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
for i,l in enumerate(LINES):
    q=tf.paragraphs[0] if i==0 else tf.add_paragraph(); c=[]
    for x,u in l:
        z=q.add_run(); z.text=x
        if u: z.font._element.set("baseline","30000" if u>0 else "-25000")
        c.append(TextBlock(InlineFont(vertAlign="superscript" if u>0 else "subscript"),x) if u else x)
    a.append([CellRichText(*c)])
p.save("raised.pptx"); w.save("raised.xlsx")
h="".join("<p>"+"".join(f"<sup>{x}</sup>" if u>0 else f"<sub>{x}</sub>" if u else x for x,u in l)+"</p>" for l in LINES); open("raised.html","w",encoding="utf8").write(h)
open("raised.rtf","w").write("{\\rtf1\\ansi "+"".join("".join("{\\super "+x+"}" if u>0 else "{\\sub "+x+"}" if u else x for x,u in l)+"\\par " for l in LINES)+"}")
