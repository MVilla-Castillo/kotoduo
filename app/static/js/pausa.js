document.addEventListener("htmx:beforeRequest", function (evento) {
  if (document.hidden) {
    evento.preventDefault();
  }
});
