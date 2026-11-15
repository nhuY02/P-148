from pathlib import Path
import zipfile
import copy
from lxml import etree as E
root=Path(r'E:\P-148\.codex\slide-review-build')
a='http://schemas.openxmlformats.org/drawingml/2006/main';p='http://schemas.openxmlformats.org/presentationml/2006/main'
for prefix,uri in [('a',a),('p',p),('r','http://schemas.openxmlformats.org/officeDocument/2006/relationships')]:E.register_namespace(prefix,uri)
with zipfile.ZipFile(root/'candidate-v2-raw.pptx') as zin,zipfile.ZipFile(root/'candidate-v2.pptx','w',zipfile.ZIP_DEFLATED) as zout:
 for item in zin.infolist():
  if item.filename.startswith('ppt/fonts/'):continue
  data=zin.read(item.filename)
  if item.filename.endswith('.xml') or item.filename.endswith('.rels'):
   t=E.fromstring(data)
   if item.filename.startswith('ppt/') and item.filename.endswith('.xml'):
    for el in t.iter():
     if el.tag in {f'{{{a}}}latin',f'{{{a}}}ea',f'{{{a}}}cs'}:el.set('typeface','Arial')
     if el.tag==f'{{{a}}}pPr' and el.get('algn') in {'just','justLow','dist','thaiDist'}:el.set('algn','l')
     if el.tag in {f'{{{a}}}rPr',f'{{{a}}}defRPr',f'{{{a}}}endParaRPr'}:
      for typ in ['latin','ea','cs']:
       child=el.find(f'{{{a}}}{typ}')
       if child is None:child=E.SubElement(el,f'{{{a}}}{typ}')
       child.set('typeface','Arial')
    for parent in t.iter():
     for el in list(parent):
      if el.tag==f'{{{p}}}embeddedFontLst':parent.remove(el)
    if item.filename=='ppt/slides/slide10.xml':
     for para in t.iter(f'{{{a}}}p'):
      value=''.join(para.itertext())
      if ' — ' in value and value.startswith(('Nguyễn Minh Hiển','Hoàng Văn Tài','Hà Trung Dũng','Trần Thị Như Ý')):
       oldrun=para.find(f'{{{a}}}r'); props=oldrun.find(f'{{{a}}}rPr')
       name,body=value.split(' — ',1)
       for child in list(para):
        if child.tag in {f'{{{a}}}r',f'{{{a}}}br'}:para.remove(child)
       insert_at=1 if para.find(f'{{{a}}}pPr') is not None else 0
       for index,(text,bold) in enumerate([(name,'1'),(' — '+body,'0')]):
        run=E.Element(f'{{{a}}}r'); style=copy.deepcopy(props) if props is not None else E.Element(f'{{{a}}}rPr');style.set('b',bold);run.append(style);E.SubElement(run,f'{{{a}}}t').text=text;para.insert(insert_at+index,run)
    if item.filename=='ppt/presentation.xml':t.set('embedTrueTypeFonts','0');t.set('saveSubsetFonts','0')
   if item.filename.endswith('.rels'):
    for el in list(t):
     if el.get('Type','').endswith('/font'):t.remove(el)
   if item.filename=='[Content_Types].xml':
    for el in list(t):
     if el.get('PartName','').startswith('/ppt/fonts/') or el.get('Extension') in {'fntdata','odttf'}:t.remove(el)
   data=E.tostring(t,encoding='utf-8',xml_declaration=True)
  zout.writestr(item,data)
print('Normalized Arial in slide runs, themes, masters, layouts and notes; removed embedded font parts.')

