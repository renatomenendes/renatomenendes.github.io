"use strict";
const search = document.querySelector("#catalog-search");
const platform = document.querySelector("#catalog-platform");
const status = document.querySelector("#catalog-count");
const groups = [...document.querySelectorAll("details[data-platform]")];
const normalize = value => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("pt-BR");
function filter() {
  const query = normalize(search.value.trim());
  let visible = 0;
  for (const group of groups) {
    const selected = platform.value === "all" || platform.value === group.dataset.platform;
    let matches = 0;
    for (const row of group.querySelectorAll("tbody tr")) {
      const match = selected && normalize(row.textContent).includes(query);
      row.hidden = !match;
      if (match) matches += 1;
    }
    group.hidden = matches === 0;
    if (matches && (query || platform.value !== "all")) group.open = true;
    visible += matches;
  }
  status.textContent = visible + (visible === 1 ? " registro encontrado" : " registros encontrados");
}
search.addEventListener("input", filter);
platform.addEventListener("change", filter);
