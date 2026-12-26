/* DEMO · Grupo Durán (finca simulada, datos inventados): Finca Las Moreras en Mazarrón con un cabezal de tomate en sustrato (4 naves, con bandejas de drenaje)
   y un cabezal de papaya en suelo bajo invernadero (2 naves, cuentas por árbol). Sustituye a DEFAULT_CONFIG en esta demo. */
const DEMO_DIAS_ATRAS=n=>{const d=new Date();d.setDate(d.getDate()-n);return d.toISOString().slice(0,10)};
const DEMO_PLANT=DEMO_DIAS_ATRAS(112);          // tomate trasplantado a finales de verano
const DEMO_PLANT_PAP=DEMO_DIAS_ATRAS(430);      // papaya en su segundo año, ya en producción
const DEMO_PRODUCTOS={...PRODUCTOS,trad:{n:'Corrector de calcio',liq:false,ce:0,un:0},fe:{n:'Quelato de hierro',liq:false,ce:0,un:0},
  mgso4:{n:'Sulfato de magnesio',liq:false,ce:0.9,un:0},mgn:{n:'Nitrato de magnesio',liq:false,ce:0.9,un:11},bor:{n:'Ácido bórico',liq:false,ce:0,un:0}};
/* Tomate: depósitos que se rellenan cada día (potásico y cálcico) y otros cuando hace falta (hierro y nítrico) */
function dpot(id,cab,kg){return{id,nombre:'Depósito potásico',cabezales:[cab],lpcm:31,capacidad:5000,principal:'kno3',kgPrincipal:kg,venturis:2,reparto:true,modo:'diario',cmHabitual:150,ejCm:30,productos:[{p:'kno3',dosis:32},{p:'k2so4',dosis:12},{p:'mgso4',dosis:8},{p:'mkp',dosis:7},{p:'zn',dosis:0.5},{p:'mn',dosis:0.5},{p:'h3po4',dosis:6}]}}
function dcal(id,cab,kg){return{id,nombre:'Depósito solución cálcica',cabezales:[cab],lpcm:31,capacidad:5000,principal:'ca',kgPrincipal:kg,venturis:1,reparto:true,modo:'diario',cmHabitual:120,ejCm:25,productos:[{p:'ca',dosis:75},{p:'trad',dosis:1}]}}
function dfe(id,cab){return{id,nombre:'Depósito quelato de hierro',cabezales:[cab],lpcm:15.6,capacidad:2000,principal:'fe',kgPrincipal:15,venturis:1,reparto:true,cmHabitual:80,ejCm:40,productos:[{p:'fe',dosis:3}]}}
function dnit(id,cab){return{id,nombre:'Depósito ácido nítrico',cabezales:[cab],lpcm:15.6,capacidad:3000,principal:'hno3',kgPrincipal:100,venturis:1,reparto:false,cmHabitual:140,ejCm:9,productos:[{p:'hno3',dosis:8}]}}
function dsec(cab,n,min,bjs){return{id:cab+'_s'+n,nombre:'Sector '+n+' · Nave '+n,ejMin:min,bandejas:bjs.map((b,i)=>({id:cab+'_b'+n+'_'+(i+1),nombre:'Bandeja '+n+'.'+(i+1),caudal:b,ejDren:Math.round(min*b*0.25)}))}}
/* Papaya en suelo: el técnico da % en cada depósito y la app saca lo gastado en gramos o ml por árbol */
function dpap(id,nombre,lpcm,cap,principal,kg,prods){return{id,nombre,cabezales:['c2'],lpcm,capacidad:cap,principal,kgPrincipal:kg,venturis:1,reparto:false,cmHabitual:null,modo:'manual',productos:prods}}
const DEFAULT_CONFIG={v:1,demo:true,mig:{modoManual:1,metalicos:1,gasNaves:1,navesPlanos:1,m3Franco:1},productos:DEMO_PRODUCTOS,alertas:{ceMax:4.2,dCE:1.6,phMin:5.5,phMax:7,llenado:33},riego:{ini:'08:30',fin:'17:00'},medida:'cm',medidaV:2,
  cultivo:{c1:{cultivo:'Tomate',variedad:'Rama tipo racimo',plantacion:DEMO_PLANT,guias:2},c2:{cultivo:'Papaya',variedad:'Tipo Formosa',plantacion:DEMO_PLANT_PAP,guias:1}},
  almacenes:[{id:'alm1',nombre:'Almacén Las Moreras',cabezales:['c1','c2']}],
  fincas:[{id:'moreras',nombre:'Finca Las Moreras',cabezales:['c1','c2']}],ubic:{lat:37.599,lon:-1.314},stockMin:{kno3:250,ca:300,hno3:150},saco:{},
  cabezales:[
    {id:'c1',nombre:'Tomate',ejM3:34,sectores:[dsec('c1',1,58,[212,206]),dsec('c1',2,58,[201,210]),dsec('c1',3,54,[207,203]),dsec('c1',4,54,[210,198])]},
    {id:'c2',nombre:'Papaya',suelo:true,ha:2,arboles:3400,noTomate:true,ejM3:0,sectores:[{id:'c2_s1',nombre:'Sector 1 · Nave 1',ejMin:75,bandejas:[]},{id:'c2_s2',nombre:'Sector 2 · Nave 2',ejMin:75,bandejas:[]}]}
  ],
  bidones:[dpot('pot_c1','c1',56),dcal('cal_c1','c1',200),dfe('fe_c1','c1'),dnit('nit_c1','c1'),
    dpap('npk_c2','Depósito nitrato potásico',31,5000,'kno3',120,[{p:'kno3',dosis:1},{p:'mkp',dosis:0.25}]),
    dpap('cal_c2','Depósito calcio y magnesio',31,5000,'ca',200,[{p:'ca',dosis:1},{p:'mgn',dosis:0.4}]),
    dpap('mic_c2','Depósito microelementos',15.6,2000,'fe',30,[{p:'fe',dosis:1},{p:'bor',dosis:0.2},{p:'zn',dosis:0.15},{p:'mn',dosis:0.15}]),
    dpap('aci_c2','Depósito ácido nítrico',15.6,3000,'hno3',100,[{p:'hno3',dosis:1}])]};
