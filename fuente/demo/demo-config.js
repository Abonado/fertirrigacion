/* DEMO · Finca Valdeluz (datos inventados): calabacín en fibra de coco, 3 cabezales y 11 naves. Sustituye a DEFAULT_CONFIG en la versión de demostración. */
const DEMO_PLANT=(()=>{const d=new Date();d.setDate(d.getDate()-82);return d.toISOString().slice(0,10)})();
const DEMO_PRODUCTOS={...PRODUCTOS,trad:{n:'Corrector de calcio',liq:false,ce:0,un:0},fe:{n:'Quelato de hierro',liq:false,ce:0,un:0}};
function dpot(id,cab,kg){return{id,nombre:'Depósito potásico',cabezales:[cab],lpcm:31,capacidad:5000,principal:'kno3',kgPrincipal:kg,venturis:2,reparto:true,modo:'diario',cmHabitual:150,ejCm:30,productos:[{p:'kno3',dosis:30},{p:'k2so4',dosis:15},{p:'kcl',dosis:0},{p:'mkp',dosis:6},{p:'nacl',dosis:0},{p:'zn',dosis:0.5},{p:'mn',dosis:0.5},{p:'h3po4',dosis:7}]}}
function dcal(id,cab,kg){return{id,nombre:'Depósito solución cálcica',cabezales:[cab],lpcm:31,capacidad:5000,principal:'ca',kgPrincipal:kg,venturis:1,reparto:true,modo:'diario',cmHabitual:120,ejCm:25,productos:[{p:'ca',dosis:70},{p:'trad',dosis:1}]}}
function dfe(id,cab){return{id,nombre:'Depósito quelato de hierro',cabezales:[cab],lpcm:15.6,capacidad:2000,principal:'fe',kgPrincipal:15,venturis:1,reparto:true,cmHabitual:80,ejCm:40,productos:[{p:'fe',dosis:3}]}}
function dnit(id,cab){return{id,nombre:'Depósito ácido nítrico',cabezales:[cab],lpcm:15.6,capacidad:3000,principal:'hno3',kgPrincipal:100,venturis:1,reparto:false,cmHabitual:140,ejCm:9,productos:[{p:'hno3',dosis:8}]}}
function dsec(cab,n,min,bjs){return{id:cab+'_s'+n,nombre:'Sector '+n+' · Nave '+n,ejMin:min,bandejas:bjs.map((b,i)=>({id:cab+'_b'+n+'_'+(i+1),nombre:'Bandeja '+n+'.'+(i+1),caudal:b,ejDren:Math.round(min*b*0.25)}))}}
const DEFAULT_CONFIG={v:1,demo:true,mig:{modoManual:1,metalicos:1,gasNaves:1,navesPlanos:1,m3Franco:1},noTomate:true,productos:DEMO_PRODUCTOS,alertas:{ceMax:3.8,dCE:1.5,phMin:5.5,phMax:7,llenado:33},riego:{ini:'08:30',fin:'17:30'},medida:'cm',medidaV:2,
  cultivo:{c1:{cultivo:'Calabacín',variedad:'Verde tipo Almería',plantacion:DEMO_PLANT,guias:1},c2:{cultivo:'Calabacín',variedad:'Verde tipo Almería',plantacion:DEMO_PLANT,guias:1},c3:{cultivo:'Calabacín',variedad:'Blanco tipo Gris',plantacion:DEMO_PLANT,guias:1}},
  almacenes:[{id:'alm1',nombre:'Almacén Valdeluz',cabezales:['c1','c2','c3']}],
  fincas:[{id:'valdeluz',nombre:'Finca Valdeluz',cabezales:['c1','c2','c3']}],ubic:{lat:36.776,lon:-2.814},stockMin:{kno3:200,ca:300,hno3:150},saco:{},
  cabezales:[
    {id:'c1',nombre:'Cabezal 1',ejM3:30,sectores:[dsec('c1',1,55,[210,204]),dsec('c1',2,55,[198,212]),dsec('c1',3,50,[205,201]),dsec('c1',4,50,[209,196])]},
    {id:'c2',nombre:'Cabezal 2',ejM3:28,sectores:[dsec('c2',1,52,[202,208]),dsec('c2',2,52,[215,199]),dsec('c2',3,48,[203,207]),dsec('c2',4,48,[200,211])]},
    {id:'c3',nombre:'Multitúnel',ejM3:22,sectores:[dsec('c3',1,45,[220,214]),dsec('c3',2,45,[208,216]),dsec('c3',3,40,[212,205])]}
  ],
  bidones:[dpot('pot_c1','c1',54),dcal('cal_c1','c1',200),dfe('fe_c1','c1'),dnit('nit_c1','c1'),
           dpot('pot_c2','c2',54),dcal('cal_c2','c2',200),dfe('fe_c2','c2'),dnit('nit_c2','c2'),
           dpot('pot_c3','c3',54),dcal('cal_c3','c3',200),dfe('fe_c3','c3'),dnit('nit_c3','c3')]};
