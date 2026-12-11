// SPDX-License-Identifier: Apache-2.0
(function (root) {
  "use strict";
  const normalize = value => value.normalize("NFKC").toLocaleLowerCase("en").trim();
  function selectRows(rows, query, filter) {
    const terms = normalize(query).split(/\s+/).filter(Boolean);
    return rows.filter(row => (!filter || row.category === filter) &&
      terms.every(term => normalize([row.title, row.subtitle, row.category, row.code].join(" ")).includes(term)));
  }
  function mount(container, model, assets = {}) {
    const document = container.ownerDocument;
    const make = (tag, className, text) => {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (typeof text === "string") node.textContent = text;
      return node;
    };
    const button = (label, css, action) => {
      const node = make("button", css, label);
      node.type = "button";
      node.addEventListener("click", action);
      return node;
    };
    const frame = make("div", "abd");
    const label = make("label", "abd-search", "Search " + model.noun);
    const search = make("input");
    search.type = "search";
    search.placeholder = model.placeholder;
    label.append(search);
    const bar = make("div", "abd-filter");
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Filter " + model.noun);
    const tally = make("p", "abd-tally");
    tally.setAttribute("role", "status");
    const list = make("ul", "abd-list");
    const empty = make("div", "abd-empty");
    const controls = make("div", "abd-controls");
    controls.append(label, bar, tally);
    const collection = make("div", "abd-collection");
    collection.append(controls, list, empty);
    const panel = make("section", "abd-detail");
    panel.setAttribute("aria-label", "Item details");
    frame.append(collection, panel);
    container.replaceChildren(frame);

    let filter = "";
    let activeId = null;
    let opener = null;
    let savedScroll = 0;
    const compact = document.defaultView.matchMedia("(max-width: 44rem)");
    const filters = ["", ...model.filters].map(category => {
      const node = button(category || "All", "abd-chip", () => {
        filter = category;
        refresh();
      });
      bar.append(node);
      return [category, node];
    });
    function art(kind) {
      const image = make("img");
      image.src = assets[kind];
      image.alt = "";
      image.width = 168;
      image.height = 108;
      return image;
    }
    function idle() {
      frame.classList.remove("abd-open");
      panel.replaceChildren();
    }
    function close() {
      activeId = null;
      idle();
      for (const row of list.querySelectorAll("button")) row.removeAttribute("aria-current");
      if (opener?.isConnected) opener.focus({preventScroll: true});
      else search.focus({preventScroll: true});
      if (compact.matches) document.defaultView.scrollTo(0, savedScroll);
    }
    function open(row, trigger) {
      if (activeId === null || !compact.matches) savedScroll = document.defaultView.scrollY;
      activeId = row.id;
      opener = trigger;
      for (const node of list.querySelectorAll("button")) {
        if (node === trigger) node.setAttribute("aria-current", "true");
        else node.removeAttribute("aria-current");
      }
      const heading = make("h2", "", row.title);
      heading.tabIndex = -1;
      const facts = make("dl", "abd-facts");
      for (const [term, value] of row.facts) {
        const fact = make("div");
        fact.append(make("dt", "", term), make("dd", "", value));
        facts.append(fact);
      }
      panel.replaceChildren(button("Back to results", "abd-back", close),
        make("p", "abd-kicker", row.code + " / " + row.category), heading,
        make("p", "abd-summary", row.description), facts,
        make("h3", "", row.noteLabel), make("p", "abd-note", row.note));
      frame.classList.add("abd-open");
      heading.focus({preventScroll: true});
      if (compact.matches) heading.scrollIntoView({block: "center"});
    }
    function refresh() {
      const matches = selectRows(model.rows, search.value, filter);
      const firstUse = model.rows.length === 0;
      for (const [key, node] of filters) {
        node.setAttribute("aria-pressed", String(key === filter));
        node.disabled = firstUse;
      }
      search.disabled = firstUse;
      tally.textContent = matches.length + " " + (matches.length === 1 ? "result" : "results");
      list.replaceChildren();
      empty.hidden = matches.length > 0;
      list.hidden = !matches.length;
      empty.replaceChildren();
      let selected;
      for (const row of matches) {
        const trigger = button("", "abd-row", () => open(row, trigger));
        const item = make("li");
        const lines = make("span", "abd-rowtext");
        lines.append(make("span", "abd-code", row.code), make("strong", "", row.title), make("span", "abd-subtitle", row.subtitle));
        const marker = make("span", "abd-marker", row.category);
        marker.setAttribute("data-tone", row.tone || "");
        trigger.append(lines, marker);
        item.append(trigger);
        list.append(item);
        if (row.id === activeId) selected = [row, trigger];
      }
      if (selected) {
        opener = selected[1];
        opener.setAttribute("aria-current", "true");
      } else {
        activeId = null;
        opener = null;
        idle();
      }
      if (!matches.length) {
        const illustration = firstUse ? "firstUse" : "noMatch";
        if (assets[illustration]) empty.append(art(illustration));
        empty.append(
          make("h2", "", firstUse ? model.firstTitle : "No matching results"),
          make("p", "", firstUse ? model.firstHelp : "Try fewer words or clear the filters."));
        if (!firstUse) empty.append(button("Clear search and filters", "abd-reset", () => {
          search.value = "";
          filter = "";
          refresh();
          search.focus();
        }));
      }
    }
    search.addEventListener("input", refresh);
    panel.addEventListener("keydown", event => {
      if (event.key === "Escape" && activeId !== null) {
        event.stopPropagation();
        close();
      }
    });
    refresh();
  }
  root.AriaBrowseDetail = {mount, selectRows};
})(globalThis);
