let ultimoUso = 0;

function marcarUso() {
  ultimoUso = Date.now();
}

document.addEventListener("pointerdown", marcarUso);
document.addEventListener("scroll", marcarUso);
document.addEventListener("keydown", marcarUso);

document.addEventListener("htmx:beforeRequest", function (evento) {
  if (document.hidden) {
    evento.preventDefault();
  }
});

document.addEventListener("htmx:beforeSwap", function (evento) {
  if (Date.now() - ultimoUso < 4000) {
    evento.detail.shouldSwap = false;
  }
});

function avisarConexion(conectado) {
  const aviso = document.getElementById("sin-conexion");
  if (aviso) {
    aviso.hidden = conectado;
  }
}

document.addEventListener("htmx:sendError", function () { avisarConexion(false); });
document.addEventListener("htmx:timeout", function () { avisarConexion(false); });
document.addEventListener("htmx:afterRequest", function (evento) {
  if (evento.detail.successful) {
    avisarConexion(true);
  }
});
