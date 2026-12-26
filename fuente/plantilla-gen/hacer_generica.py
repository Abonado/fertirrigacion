"""Hojas del parte con el formato FIELD & DATA para demos y clientes externos: parte de las hojas de plantilla/ y plantilla2/,
quita el logo y los datos de la empresa (trazabilidad, variedad, receta de ejemplo, códigos del procedimiento) y pone el logo de FIELD & DATA.
Después: python3 make_parte.py dentro de plantilla-gen/ y plantilla2-gen/. Las variantes con "parteGen": true usan estas hojas."""
import zipfile,re,io,shutil,os,html
from PIL import Image
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
LOGO=open('plantilla-gen/logo-fd.jpg','rb').read()   # logo FIELD & DATA en el hueco del logo de la hoja (153x64 → 612x256)
COMUN={'PR101 / Ed.05':'fieldanddata.com','Fecha aplicación: 06.07.15':'Parte diario','21121 2ATP1T':''}
R={'plantilla':{**COMUN,'Anexo X':'FIELD & DATA','TOMATE':'','COCO':'','RICOSOL':'','D-1: 5.000':'D-1:','D-2: 5.000':'D-2:','MICROSTEP. FE.':'QUELATO FE','Trad. Calcio':'Corrector calcio','Microstep.Esp.':'Microelementos','Microstep.Fe.':'Quelato hierro'},
   'plantilla2':{**COMUN,'Anexo XI':'FIELD & DATA','Tradecorp CA.':'Corrector calcio','Microestep-Fe':'Microelementos','Micro Step Esp.':'Quelato hierro','D-1: 5000 LITROS (N-P-K)':'D-1:','D-2: 5000 LITROS (S.CALCICA)':'D-2:',
     'D-3: 1000 LITROS (MICRO.ESP)':'D-3:','D-4: 5000 LTS. (A.NIRICO)':'D-4:','MICROSTEP ESP':'QUELATO HIERRO','TRAD.CALCIO':'CORRECTOR CA'}}
BLANK={'plantilla':[],'plantilla2':['D31','D33','D34','I31','M31','O31']}
norm=lambda t:' '.join(t.split())
for d in ['plantilla','plantilla2']:
    g=d+'-gen'
    os.makedirs(g,exist_ok=True)
    shutil.copy(d+'/make_parte.py',g+'/make_parte.py')
    z=zipfile.ZipFile(d+'/parte.xlsx');o=zipfile.ZipFile(g+'/parte.xlsx','w',zipfile.ZIP_DEFLATED)
    for n in z.namelist():
        x=z.read(n)
        if n=='xl/sharedStrings.xml':
            s=x.decode();hechos=set()
            def f(m):
                t=norm(html.unescape(re.sub(r'<[^>]+>','',m.group(1))))
                for a,bb in R[d].items():
                    if t==norm(a): hechos.add(a);return '<si><t xml:space="preserve">'+html.escape(bb,quote=False)+'</t></si>'
                return m.group(0)
            s=re.sub(r'<si>(.*?)</si>',f,s,flags=re.S);falta=set(R[d])-hechos;assert not falta,(d,falta);x=s.encode()
        elif n=='xl/worksheets/sheet1.xml':
            s=x.decode()
            for ref in BLANK[d]:
                s2=re.sub(r'(<c r="'+ref+r'"[^>]*?)><v>[^<]*</v></c>',r'\1/>',s);assert s2!=s,ref;s=s2
            x=s.encode()
        elif n=='xl/media/image1.jpeg': x=LOGO
        elif n=='docProps/app.xml': x=re.sub(rb'<Company>[^<]*</Company>',b'<Company>FIELD &amp; DATA</Company>',x)
        elif n=='docProps/core.xml': x=re.sub(rb'<dc:creator>[^<]*</dc:creator>',b'<dc:creator>FIELD &amp; DATA</dc:creator>',x)
        o.writestr(z.getinfo(n),x)
    o.close();print(g,'ok')
