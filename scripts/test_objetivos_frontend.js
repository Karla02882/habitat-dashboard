const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync("design/objetivos.html", "utf8");
const script = /<script>([\s\S]*?)<\/script>/.exec(html);
assert.ok(script, "objetivos.html debe contener su módulo");

const context = {
  window: {},
  esc: (value) => String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]),
  Intl,
  Number,
  String,
  Math,
  Object,
  Array
};
vm.runInNewContext(script[1], context);

const hoja = context.window.HOJA;
hoja.recalcular();

const ventas = hoja.seccionesExtra.find((area) => area.id === "ventas");
const facturacion = ventas.objetivos.find((objetivo) => objetivo.persistId === "vventas");
const crecimiento = ventas.objetivos.find((objetivo) => objetivo.persistId === "vcrecimiento");
const leads = ventas.objetivos.find((objetivo) => objetivo.persistId === "vleads");
const seguidoresFacebook = hoja.objetivos[4].tablas[0];

assert.equal(hoja.objetivos.length, 13);
assert.equal(hoja.grupos().length, 7);
assert.equal(facturacion.resultado, 9916188);
assert.equal(leads.tablas[0].filas[12][7], 538);
assert.ok(Math.abs(crecimiento.resultado - 35.563) < 0.01);
const sumaPorcentajesAntes = seguidoresFacebook.filas[12][5];
hoja.aplicarCambio("mkt5:1:0:4", 100);
hoja.recalcular();
assert.ok(Math.abs(seguidoresFacebook.filas[0][5] - 100 / 3337) < 0.000001);
assert.ok(seguidoresFacebook.filas[12][5] > sumaPorcentajesAntes);
assert.equal(hoja.formato(60000, "dinero"), "S/ 60,000.00");
assert.equal(hoja.formato(0.125568, "percent", 100), "12.56%");

hoja.grupos().forEach((area) => {
  hoja.areaActiva = area.id;
  const areaHtml = hoja.pintar();
  const graficos = areaHtml.match(/class="objetivo-grafico"/g) || [];
  const mensuales = areaHtml.match(/class="objetivo-grafico-mensual"/g) || [];
  assert.equal(graficos.length, area.objetivos.length, `${area.nombre} debe mostrar un gráfico por objetivo`);
  assert.equal(mensuales.length, area.objetivos.length, `${area.nombre} debe mostrar evolución mensual por objetivo`);
  assert.match(areaHtml, /data-area-objetivo=/);
  assert.match(areaHtml, /aria-pressed="true"/);
});

const datosCockpit = {
  series: {
    "% ventas por referidos": { puntos: { 1: 9.0909090909, 2: 11.7647058824 } },
    "N° de unidades vendidas": { puntos: { 1: 11, 2: 17 } },
    "N° de proveedores nuevos": { puntos: { 8: 2, 9: 1 } },
    "N° de créditos hipotecarios": { puntos: { 1: 1, 3: 2 } },
    "Morosidad de la cartera": { puntos: { 1: 30, 2: 20 } },
    "Avance promedio de obra": { puntos: { 1: 55, 2: 60 } },
    "Costo por m² ejecutado": { puntos: { 1: 12, 2: 13 } }
  },
  marketing_kpi: {
    indicadores: [
      {codigo: "I3", valor: 3, meses: {1: 1, 2: 2}},
      {codigo: "I4", valor: 12000, meses: Object.fromEntries(
        Array.from({length: 12}, (_, i) => [i + 1, 1000]))},
      {codigo: "I6", valor: 1200, meses: Object.fromEntries(
        Array.from({length: 12}, (_, i) => [i + 1, 100]))},
      {codigo: "I8", valor: 240, meses: Object.fromEntries(
        Array.from({length: 12}, (_, i) => [i + 1, 20]))},
      {codigo: "I9", valor: 120, meses: Object.fromEntries(
        Array.from({length: 12}, (_, i) => [i + 1, 10]))},
      {codigo: "I10", valor: 60, meses: Object.fromEntries(
        Array.from({length: 12}, (_, i) => [i + 1, 5]))}
    ]
  },
  incidentes: [
    {fecha: "2026-01-15", tipo: "Reclamo"},
    {fecha: "2026-03-02T10:00:00", tipo: "Reclamo"},
    {fecha: "2026-04-04", tipo: "Consulta"},
    {fecha: "2025-12-20", tipo: "Reclamo"}
  ]
};
hoja.pintar({}, datosCockpit);
const reconocimiento = hoja.objetivos[0];
const referidos = ventas.objetivos.find((objetivo) => objetivo.persistId === "vreferidos");
const unidades = ventas.objetivos.find((objetivo) => objetivo.persistId === "vunidades");
const creditos = hoja.buscarObjetivo("afc10");
const morosidad = hoja.buscarObjetivo("afc1");
const avanceObras = hoja.buscarObjetivo("gp3");
const reclamos = hoja.buscarObjetivo("ep4");
assert.equal(reconocimiento.resultado, 40);
assert.equal(reconocimiento.compararMeta, false);
assert.equal(referidos.resultado, 3);
assert.equal(unidades.resultado, 28);
assert.equal(creditos.resultado, 3);
assert.equal(morosidad.resultado, 20);
assert.equal(morosidad.compararMeta, false);
assert.equal(avanceObras.resultado, 60);
assert.equal(avanceObras.compararMeta, false);
assert.equal(reclamos.resultado, 2);
assert.equal(hoja.objetivos[10].resultado, 12000);
assert.equal(hoja.objetivos[10].compararMeta, true);
assert.equal(hoja.objetivos[11].resultado, 420);
assert.equal(hoja.objetivos[11].compararMeta, false);
assert.ok(hoja.datosGraficoMensual(hoja.objetivos[2], datosCockpit).series
  .some((serie) => serie.nombre === "AXION · campañas"));
assert.ok(hoja.datosGraficoMensual(hoja.objetivos[3], datosCockpit).series
  .some((serie) => serie.nombre === "AXION · alcance total"));
assert.deepEqual(
  Array.from(hoja.datosGraficoMensual(reclamos, datosCockpit).series[0].valores.slice(0, 4)),
  [1, 0, 1, 0]
);
hoja.pintar({}, {
  marketing_kpi: {
    indicadores: [{codigo: "I4", valor: 1000, meses: {1: 1000}}]
  },
  incidentes: []
});
assert.equal(hoja.objetivos[10].resultado, 1000);
assert.equal(hoja.objetivos[10].compararMeta, false);
assert.match(hoja.objetivos[10].notaDato, /1\/12 meses cargados/);
assert.equal(reclamos.resultado, null);
hoja.pintar({}, datosCockpit);
hoja.areaActiva = "marketing";
const marketingEncuesta = hoja.pintar();
assert.match(marketingEncuesta, /Reconoce que ha escuchado de Habitat/);
assert.match(marketingEncuesta, /40\.00%/);
assert.match(marketingEncuesta, /25–44 años/);
hoja.puedeEditar = true;
assert.doesNotMatch(hoja.pintar(), /data-objetivo-celda="mkt1:2:/);
hoja.puedeEditar = false;
hoja.areaActiva = "administracion";
assert.match(hoja.pintar(), /Último corte AXION/);
hoja.areaActiva = "logistica";
assert.match(hoja.pintar(), /Proveedores registrados en AXION/);
assert.match(hoja.pintar(), /Altas registradas en AXION/);
hoja.areaActiva = "ejecucion";
assert.match(hoja.pintar(), /Gasto atribuido \/ área total \(referencia AXION\)/);

hoja.areaActiva = "ventas";
const ventasHtml = hoja.pintar();
assert.match(ventasHtml, /Gráfico de barras\. Meta:/);
assert.match(ventasHtml, /Sin dato registrado/);
assert.match(ventasHtml, /style="width:61\./);
assert.match(ventasHtml, /Evolución mensual/);

hoja.puedeEditar = true;
hoja.areaActiva = "marketing";
const editableHtml = hoja.pintar();
assert.match(editableHtml, /data-area-objetivo="ventas"/);
assert.match(editableHtml, /data-area-objetivo="administracion"/);
assert.match(editableHtml, /data-objetivo-celda=/);
hoja.puedeEditar = false;
const readonlyHtml = hoja.pintar();
assert.match(readonlyHtml, /S\/ 60,000\.00/);

hoja.aplicarCambio("vventas:1:0:1", 1215000);
hoja.recalcular();
assert.equal(facturacion.resultado, 9917188);
assert.equal(facturacion.tablas[0].filas[0][3], 1375800 + 1000);

console.log("Objetivos: cifras, formato y recálculo verificados.");
