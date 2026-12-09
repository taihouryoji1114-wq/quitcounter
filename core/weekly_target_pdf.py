"""Downloadable weekly sheet using the same table content as the screen."""
from html import escape
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer


class SheetParser(HTMLParser):
    def __init__(self):
        super().__init__();self.rows=[];self.spans=[];self.notes=[];self.cell=None;self.note=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.rows.append([])
        if tag in ('td','th'):
            self.cell='';self.colspan=int(dict(attrs).get('colspan','1'))
        if tag in ('br','small') and self.cell is not None:self.cell+='\n'
        if tag=='p':self.note=''
    def handle_data(self,value):
        if self.cell is not None:self.cell+=value
        elif self.note is not None:self.note+=value
    def handle_endtag(self,tag):
        if tag in ('td','th') and self.cell is not None:
            col=len(self.rows[-1]);row=len(self.rows)-1
            self.rows[-1].append(self.cell)
            self.rows[-1].extend(['']*(self.colspan-1))
            if self.colspan>1:self.spans.append(('SPAN',(col,row),(col+self.colspan-1,row)))
            self.cell=None
        if tag=='p' and self.note is not None:self.notes.append(self.note);self.note=None


def weekly_target_pdf(table_html, period):
    if 'WeeklyJapanese' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('WeeklyJapanese',str(Path(__file__).resolve().parent.parent/'static/NotoSansJP-Variable.ttf')))
    parser=SheetParser();parser.feed(table_html)
    normal=ParagraphStyle('weekly-normal',fontName='WeeklyJapanese',fontSize=9,leading=13,textColor=colors.black)
    cell=ParagraphStyle('weekly-cell',parent=normal,alignment=TA_CENTER,fontSize=11,leading=15)
    title=ParagraphStyle('weekly-title',parent=normal,fontSize=19,leading=25)
    def paragraph(value,style=normal):return Paragraph(escape(value).replace('\n','<br/>'),style)
    out=BytesIO()
    doc=SimpleDocTemplate(out,pagesize=landscape(A4),leftMargin=12*mm,rightMargin=12*mm,topMargin=10*mm,bottomMargin=10*mm)
    table=Table([[paragraph(v,cell) for v in row] for row in parser.rows],colWidths=[32*mm]+[40*mm]*6,repeatRows=1)
    table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.5,colors.HexColor('#79857d')),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eee9')),('BACKGROUND',(0,-1),(-1,-1),colors.HexColor('#e8eee9')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]+parser.spans))
    doc.build([paragraph('みんなで目指す、今週の売上',title),paragraph(period),Spacer(1,4*mm),table,Spacer(1,3*mm)]+[paragraph(n) for n in parser.notes])
    return out.getvalue()
