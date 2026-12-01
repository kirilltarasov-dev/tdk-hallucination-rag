"""Build a separate literature and concision revision from the verified v12.

Use the managed document Python runtime. No experiment or prior manuscript
is changed. Render, inspect all pages, then materialize and verify the TOC.
"""
import argparse
import copy
import hashlib
import json
import re
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

SOURCE=Path('deliverables/TDK_Research_Paper_v12_Kirill_Tarasov.docx')

def build(output):
    if output.exists():raise FileExistsError(output)
    receipt=json.loads(Path('docs/tdk_v12_verification.json').read_text())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==receipt['sha256'][str(SOURCE)]
    doc=Document(SOURCE);original=list(doc.paragraphs);tables=list(doc.tables)
    table_xml=[etree.tostring(copy.deepcopy(t._tbl)) for t in tables]
    before_words=sum(len(p.text.split()) for p in original[83:237])
    refs={str(i):original[246+i].text.split('] ',1)[1] for i in range(1,13)}
    additions=json.loads(Path('docs/literature_sources_v13_2026-11-30.json').read_text())
    refs.update({k:v['reference'] for k,v in additions.items()})
    changes=json.loads(Path('docs/tdk_v13_condensed_paragraphs.json').read_text())
    for index,value in changes.items():original[int(index)].text=value
    # Reserve Table 1 for related work while preserving all historical cells.
    for p in doc.paragraphs:
        text=re.sub(r'\bTable (\d+)\b',lambda m:'Table '+str(int(m[1])+1),p.text)
        text=re.sub(r'\bTables (\d+)–(\d+)\b',lambda m:f'Tables {int(m[1])+1}–{int(m[2])+1}',text)
        if text!=p.text:
            for run in list(p.runs)[1:]:run._r.getparent().remove(run._r)
            if p.runs:p.runs[0].text=text
            else:p.text=text
    def before(anchor,text,style=None):
        p=doc.add_paragraph(text,style);anchor._p.addprevious(p._p)
        p.paragraph_format.widow_control=True
        return p
    # Replace only related work, retaining the title and all other headings.
    start,end=original[83],original[101]
    el=start._p.getnext()
    while el is not end._p:
        nxt=el.getnext();el.getparent().remove(el);el=nxt
    related=json.loads(Path('docs/tdk_v13_related_work.json').read_text())
    for title,paras in related['sections']:
        before(end,title,'Heading 2')
        for text in paras:before(end,text)
    p=before(end,'Table 1. Related mechanisms and the scope of the present evaluation.')
    p.paragraph_format.keep_with_next=True
    for run in p.runs:run.bold=True
    table=doc.add_table(rows=0,cols=3);table.autofit=False
    for col,width in zip(table.columns,[4.1,5.2,6.7]):col.width=Cm(width)
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        x=OxmlElement('w:'+edge)
        for k,v in {'val':'single','sz':'4','color':'D9D9D9'}.items():x.set(qn('w:'+k),v)
        borders.append(x)
    table._tbl.tblPr.append(borders)
    for ri,values in enumerate(related['comparison_table']):
        row=table.add_row();pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if ri==0:pr.append(OxmlElement('w:tblHeader'))
        for cell,width,value in zip(row.cells,[4.1,5.2,6.7],values):
            cell.width=Cm(width);cell.text=value
            if ri==0:
                x=OxmlElement('w:shd');x.set(qn('w:fill'),'E7E6E6');cell._tc.get_or_add_tcPr().append(x)
            for para in cell.paragraphs:
                para.paragraph_format.line_spacing=1.05
                para.paragraph_format.space_after=Pt(5)
                para.paragraph_format.space_before=Pt(5)
                for run in para.runs:run.font.size=Pt(10);run.bold=ri==0
    end._p.addprevious(table._tbl)
    # Number references by first occurrence, including the comparison table.
    mapping={}
    def citations(text):
        def sub(m):
            key=m[1]
            if key not in refs:return m[0]
            mapping.setdefault(key,len(mapping)+1)
            return '['+str(mapping[key])+']'
        return re.sub(r'\[(\d+|[a-z][a-z0-9]*)\]',sub,text)
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    for elem in doc.element.body:
        if elem is original[246]._p:break
        if elem.tag==qn('w:p'):
            p=Paragraph(elem,doc);text=citations(p.text)
            if text!=p.text:p.text=text
        elif elem.tag==qn('w:tbl'):
            for row in Table(elem,doc).rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        text=citations(p.text)
                        if text!=p.text:
                            for run in list(p.runs)[1:]:run._r.getparent().remove(run._r)
                            p.runs[0].text=text
    assert set(mapping)==set(refs),(set(refs)-set(mapping))
    # The existing result tables contain no citations and must stay identical.
    for t,expected in zip(tables,table_xml):
        assert etree.tostring(copy.deepcopy(t._tbl))==expected
    anchor=original[259]
    for p in original[247:259]:p._p.getparent().remove(p._p)
    for key,num in mapping.items():
        p=before(anchor,f'[{num}] '+refs[key]);p.paragraph_format.line_spacing=1.05
        p.paragraph_format.space_after=Pt(5);p.paragraph_format.keep_together=True
        for run in p.runs:run.font.size=Pt(10.5)
    # Refresh static contents, retaining the inherited 9.5-point TOC design.
    contents,abstract=original[11],original[64]
    el=contents._p.getnext()
    while el is not abstract._p:
        nxt=el.getnext();el.getparent().remove(el);el=nxt
    headings=[p for p in doc.paragraphs if p.style.name in ('Heading 1','Heading 2') and p.text!='Contents']
    for h in headings:
        p=before(abstract,h.text+'\t0');p.paragraph_format.line_spacing=1
        p.paragraph_format.space_after=Pt(0);p.paragraph_format.left_indent=Cm(.35 if h.style.name=='Heading 2' else 0)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(15.7),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
        for run in p.runs:run.font.size=Pt(9.5);run.bold=h.style.name=='Heading 1'
    # Preserve bibliography links as reference text, not invented DOI values.
    doc.core_properties.subject='TDK literature synthesis and concise reporting through EXP-057'
    doc.save(output)
    body=[p for p in doc.paragraphs]
    a=next(i for i,p in enumerate(body) if p.text=='2. Background and Related Work' and p.style.name=='Heading 1')
    b=next(i for i,p in enumerate(body) if p.text=='7. Conclusion and Next Steps' and p.style.name=='Heading 1')
    print(json.dumps({'original_analytical_words':before_words,'revised_analytical_words':sum(len(p.text.split()) for p in body[a:b]),'references':len(mapping),'citation_mapping':mapping}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--pages',type=Path);args=parser.parse_args()
    if args.pages:
        from update_tdk_v9 import update_pages
        update_pages(args.output,args.pages)
    else:build(args.output)
