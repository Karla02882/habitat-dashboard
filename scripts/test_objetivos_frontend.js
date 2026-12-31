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
assert.equal(facturacion.resultado, 11120188);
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
  assert.equal(graficos.length, area.objetivos.length, `${area.nombre} debe mostrar un gráfico por objetivo`);
  assert.match(areaHtml, /data-area-objetivo=/);
  assert.match(areaHtml, /aria-pressed="true"/);
});

hoja.areaActiva = "ventas";
const ventasHtml = hoja.pintar();
assert.match(ventasHtml, /Gráfico de barras\. Meta:/);
assert.match(ventasHtml, /Sin dato registrado/);
assert.match(ventasHtml, /style="width:69\./);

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
assert.equal(facturacion.resultado, 11121188);
assert.equal(facturacion.tablas[0].filas[0][3], 1375800 + 1000);

console.log("Objetivos: cifras, formato y recálculo verificados.");
