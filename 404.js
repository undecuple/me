(function () {
  var p = (location.pathname || "").slice(0, 120), m = document.getElementById("msg");
  if (!m) { return; }
  m.textContent = "$ git blame " + p + "\nfatal: no such path '" + p + "' in this tree (HEAD)\nhint: the file may have moved, or never existed.";
})();
