/* Shared navigation, formatting, and fetch helpers for the multi-page clinical UI. */
(() => {
  const NAV_ITEMS = [
    { href: "/", label: "Overview", key: "overview" },
    { href: "/query", label: "Query Explorer", key: "query" },
    { href: "/data-quality", label: "Data Quality", key: "quality" },
    { href: "/privacy", label: "Privacy & Safety", key: "privacy" },
  ];

  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") node.className = v;
      else if (k === "html") node.innerHTML = v;
      else node.setAttribute(k, v);
    }
    for (const child of children) {
      if (child !== null && child !== undefined) node.append(child);
    }
    return node;
  }

  function renderChrome(activeKey) {
    const header = document.getElementById("site-nav");
    if (header) {
      header.className = "topbar";
      const brand = el(
        "a",
        { class: "brand", href: "/" },
        el("span", {
          class: "brand-mark",
          "aria-hidden": "true",
          html: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12h6"/><path d="M12 9v6"/></svg>`,
        }),
        el(
          "span",
          {},
          "Mini Clinical Data Platform",
          el("span", { class: "brand-sub" }, "Synthetic data · Counts only")
        )
      );

      const nav = el("nav", { class: "nav", "aria-label": "Main navigation" });
      for (const item of NAV_ITEMS) {
        nav.append(
          el(
            "a",
            {
              href: item.href,
              class: item.key === activeKey ? "active" : "",
              ...(item.key === activeKey ? { "aria-current": "page" } : {}),
            },
            item.label
          )
        );
      }
      header.replaceChildren(el("div", { class: "wrap topbar-inner" }, brand, nav));
    }

    const footer = document.getElementById("site-footer");
    if (footer) {
      footer.replaceChildren(
        el(
          "div",
          { class: "wrap footer-inner" },
          el(
            "span",
            {},
            "Data source: Coherent Data Set, MITRE (CC BY 4.0) · Synthetic patients only."
          ),
          el("span", {}, "Minimum released count: 10 · No raw SQL or individual records.")
        )
      );
    }
  }

  const fmt = (n) => (typeof n === "number" ? n.toLocaleString() : String(n));

  async function fetchJson(url) {
    const res = await fetch(url);
    let body = null;
    try {
      body = await res.json();
    } catch {
      body = null;
    }
    return { ok: res.ok, status: res.status, body };
  }

  window.ClinicalUI = {
    el,
    renderChrome,
    fmt,
    fetchJson,
    byId: (id) => document.getElementById(id),
  };
})();
