const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync("design/objetivos.html", "utf8");
const css = fs.readFileSync("design/cockpit.css", "utf8");
const script = /<script>([\s\S]*?)<\/script>/.exec(html);
assert.ok(script, "objetivos.html debe contener su módulo");
const ventanaCss = /\.objetivo-ventana\s*\{([^}]*)\}/.exec(css);
assert.ok(ventanaCss, "la ventana emergente debe tener estilos");
assert.match(ventanaCss[1], /position:\s*fixed/);
assert.match(ventanaCss[1], /inset:\s*0/);
assert.match(ventanaCss[1], /margin:\s*auto/);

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
const estadoCde = hoja.buscarObjetivo("gp1");
const grupoGestion = hoja.grupos().find((area) => area.id === "gestion-proyectos");

assert.equal(hoja.objetivos.length, 13);
assert.equal(hoja.grupos().length, 7);
["id1crecimiento", "ep3", "ep7", "ep9", "ep10"].forEach((id) => {
  assert.equal(hoja.buscarObjetivo(id), null, `${id} debe estar eliminado`);
});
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
assert.equal(hoja.formatoMeta(20.8, "percent"), "21%");
assert.equal(hoja.formatoMeta(60000, "dinero"), "S/ 60,000");
assert.match(hoja.renderObjetivo(estadoCde, grupoGestion), /Pendiente de registrar/);
hoja.puedeEditar = true;
assert.match(hoja.renderObjetivo(estadoCde, grupoGestion), /<option value="1">Sí se hizo<\/option>/);
hoja.aplicarCambio("gp1:0:0:1", 1);
hoja.puedeEditar = false;
assert.match(hoja.renderObjetivo(estadoCde, grupoGestion), /Sí se hizo/);
hoja.aplicarCambio("gp1:0:0:1", 0);
assert.match(hoja.renderObjetivo(estadoCde, grupoGestion), /No se hizo/);
hoja.aplicarCambio("gp1:0:0:1", null);
const metaEditable = hoja.objetivos[10];
hoja.aplicarCambio("mkt11:0:0:0", 60.8);
assert.equal(metaEditable.meta, 61);
hoja.aplicarCambio("mkt11:0:0:0", 60000);
hoja.puedeEditar = true;
assert.match(hoja.renderMeta(metaEditable, "meta", 60000, 0), /step="1" value="60000"/);
hoja.puedeEditar = false;

hoja.grupos().forEach((area) => {
  hoja.areaActiva = area.id;
  const areaHtml = hoja.pintar();
  const botonesGraficos = areaHtml.match(/data-objetivo-popup="graficos"/g) || [];
  const botonesTablas = areaHtml.match(/data-objetivo-popup="tablas"/g) || [];
  const tablasConDatos = area.objetivos.filter((objetivo) => (objetivo.tablas || []).length).length;
  assert.equal(botonesGraficos.length, 0, `${area.nombre} no debe abrir gráficos en ventana`);
  assert.equal(botonesTablas.length, tablasConDatos, `${area.nombre} debe abrir sus tablas en ventana`);
  assert.match(areaHtml, /class="objetivo-detalle"/);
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
  proveedores_registrados: {
    total: 3,
    nombres: ["Constructora Sol", "Ferretería Norte"],
    sin_nombre: 1
  },
  indicadores: [{
    indicador: "N° de proveedores nuevos",
    calculo: "Conteo del padrón AXION",
    alcance: "Registros en la tabla Proveedor",
    motivo: "El módulo empezó a registrar en agosto",
    ojo: "El dato incluye el padrón existente",
    desglose: []
  }],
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
const alcanceTabla = hoja.objetivos[3].tablas[0];
const alcanceTotal = alcanceTabla.filas.find((fila) => fila[0] === "TOTAL");
const referidos = ventas.objetivos.find((objetivo) => objetivo.persistId === "vreferidos");
const unidades = ventas.objetivos.find((objetivo) => objetivo.persistId === "vunidades");
const creditos = hoja.buscarObjetivo("afc10");
const morosidad = hoja.buscarObjetivo("afc1");
const avanceObras = hoja.buscarObjetivo("gp3");
const reclamos = hoja.buscarObjetivo("ep4");
const proveedoresLocales = hoja.buscarObjetivo("log2");
assert.equal(reconocimiento.resultado, 40);
assert.equal(reconocimiento.compararMeta, false);
assert.equal(alcanceTotal[1], 5728868);
assert.equal(alcanceTotal[4], 315927);
assert.equal(alcanceTotal[7], 686400);
assert.equal(referidos.resultado, 3);
assert.equal(unidades.resultado, 28);
assert.equal(creditos.resultado, 3);
assert.equal(morosidad.resultado, 20);
assert.equal(morosidad.compararMeta, false);
assert.equal(avanceObras.resultado, null);
assert.equal(reclamos.resultado, null);
assert.equal(proveedoresLocales.resultado, null);
const alcanceRedes = hoja.objetivos[3].alcanceRedes;
assert.ok(Math.abs(alcanceRedes[0].resultado - 250.743) < 0.01);
assert.ok(Math.abs(alcanceRedes[1].resultado - 16.925) < 0.01);
assert.ok(Math.abs(alcanceRedes[2].resultado - 11.248) < 0.01);
const filaEneroAlcance = alcanceTabla.filas.find((fila) => fila[0] === "Enero");
const facebookEnero = filaEneroAlcance[1];
filaEneroAlcance[1] = "—";
hoja.actualizarResultados(datosCockpit);
assert.equal(hoja.objetivos[3].alcanceRedes[0].resultado, null);
assert.equal(hoja.objetivos[3].alcanceRedes[0].mesesConDato, 11);
filaEneroAlcance[1] = facebookEnero;
hoja.actualizarResultados(datosCockpit);
assert.equal(hoja.objetivos[10].resultado, 12000);
assert.equal(hoja.objetivos[10].compararMeta, true);
assert.equal(hoja.objetivos[11].resultado, 420);
assert.equal(hoja.objetivos[11].compararMeta, false);
assert.ok(hoja.datosGraficoMensual(hoja.objetivos[2], datosCockpit).series
  .some((serie) => serie.nombre === "AXION · campañas"));
assert.deepEqual(
  Array.from(hoja.datosGraficoMensual(reclamos, datosCockpit).series[0].valores.slice(0, 4)),
  [1, 0, 1, 0]
);
assert.equal(hoja.serieReclamos({incidentes: [
  {fecha: "2025-12-20", tipo: "Reclamo"}
]}), null);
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
const alcanceGraficos = hoja.contenidoVentana(hoja.objetivos[3], "graficos");
assert.match(alcanceGraficos, /Evaluación anual por red social/);
assert.match(alcanceGraficos, /data-objetivo-mes="mkt4" data-mes-index="0"/);
const alcanceDetalle = hoja.contenidoDetalleMes(
  hoja.objetivos[3], 0, datosCockpit, "graficos"
);
assert.match(alcanceDetalle, /Desglose de Enero 2026/);
assert.match(alcanceDetalle, /Alcance mensual por red/);
assert.match(alcanceDetalle, /Facebook/);
assert.match(alcanceDetalle, /596,600/);
hoja.areaActiva = "marketing";
const marketingEncuesta = hoja.pintar();
assert.match(marketingEncuesta, /40\.00%/);
const marketingTablas = hoja.contenidoVentana(hoja.objetivos[0], "tablas");
assert.match(marketingTablas, /Reconoce que ha escuchado de Habitat/);
assert.match(marketingTablas, /25–44 años/);
hoja.puedeEditar = true;
assert.doesNotMatch(hoja.pintar(), /data-objetivo-celda="mkt1:2:/);
hoja.puedeEditar = false;
hoja.areaActiva = "administracion";
hoja.pintar();
assert.equal(hoja.tieneDatosMensuales(
  hoja.datosGraficoMensual(hoja.buscarObjetivo("afc1"), datosCockpit)
), false);
hoja.areaActiva = "logistica";
const logisticaHtml = hoja.pintar({}, datosCockpit);
assert.match(hoja.contenidoVentana(hoja.buscarObjetivo("log2"), "graficos"),
  /Proveedores registrados en AXION/);
assert.equal(proveedoresLocales.resultado, null);
assert.match(logisticaHtml, /class="objetivo-grafico-mensual"/);
assert.match(logisticaHtml, /Constructora Sol/);
assert.match(logisticaHtml, /Ferretería Norte/);
assert.match(hoja.renderDetalleObjetivo(proveedoresLocales, datosCockpit),
  /Conteo del padrón AXION/);
hoja.areaActiva = "ejecucion";
hoja.pintar();
assert.equal(hoja.tieneDatosMensuales(
  hoja.datosGraficoMensual(hoja.buscarObjetivo("ep1"), datosCockpit)
), false);

const sinDatosMensuales = {
  series: {},
  incidentes: [{fecha: "2025-12-20", tipo: "Reclamo"}]
};
hoja.pintar({}, sinDatosMensuales);
["gp1", "ep1", "log2"].forEach((id) => {
  const objetivo = hoja.buscarObjetivo(id);
  assert.doesNotMatch(hoja.renderObjetivo(objetivo, hoja.grupos().find(
    (area) => area.objetivos.includes(objetivo)
  )), /class="objetivo-grafico/,
  `${id} no debe mostrar gráficas sin datos mensuales`);
});
assert.match(hoja.renderGraficoMensual(proveedoresLocales, {
  series: {"N° de proveedores nuevos": {puntos: {1: 0}}}
}), /objetivo-grafico-mensual/, "un cero registrado cuenta como dato");
hoja.puedeEditar = true;
[
  ["gestion-proyectos", "gp3"],
  ["ejecucion", "ep4"],
  ["logistica", "log2"]
].forEach(([area, id]) => {
  hoja.areaActiva = area;
  assert.match(hoja.pintar({}, datosCockpit),
    new RegExp(`data-objetivo-celda="${id}:0:0:1"`),
    `${id} debe permitir ingresar el resultado manualmente`);
});
hoja.aplicarCambio("gp3:0:0:1", 75);
hoja.aplicarCambio("ep4:0:0:1", 8);
hoja.aplicarCambio("log2:0:0:1", 6);
hoja.pintar({}, datosCockpit);
assert.equal(avanceObras.resultado, 75);
assert.equal(reclamos.resultado, 8);
assert.equal(proveedoresLocales.resultado, 6);
hoja.puedeEditar = false;

hoja.areaActiva = "ventas";
const ventasHtml = hoja.pintar();
const ventasGraficos = hoja.contenidoVentana(unidades, "graficos");
assert.match(ventasGraficos, /Gráfico de barras\. Meta:/);
assert.match(ventasGraficos, /Resultado: 28/);
assert.match(ventasGraficos, /Evolución mensual/);
assert.match(ventasHtml, /class="objetivo-grafico-mensual"/);
assert.match(ventasHtml, /class="objetivo-grafico"/);
assert.doesNotMatch(ventasHtml, /data-objetivo-popup="graficos"/);
assert.match(ventasHtml, /Detalle mensual de las series graficadas/);

hoja.puedeEditar = true;
hoja.areaActiva = "marketing";
const editableHtml = hoja.pintar();
assert.match(editableHtml, /data-area-objetivo="ventas"/);
assert.match(editableHtml, /data-area-objetivo="administracion"/);
assert.match(editableHtml, /data-objetivo-celda=/);
assert.match(hoja.contenidoVentana(hoja.objetivos[1], "tablas"),
  /data-objetivo-celda="mkt2:1:/);
hoja.puedeEditar = false;
const readonlyHtml = hoja.pintar();
assert.match(readonlyHtml, /S\/ 60,000/);
assert.doesNotMatch(readonlyHtml, /S\/ 60,000\.00/);

hoja.aplicarCambio("vventas:1:0:1", 1215000);
hoja.recalcular();
assert.equal(facturacion.resultado, 9917188);
assert.equal(facturacion.tablas[0].filas[0][3], 1375800 + 1000);

console.log("Objetivos: cifras, formato y recálculo verificados.");
