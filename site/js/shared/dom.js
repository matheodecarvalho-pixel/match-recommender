// Small helpers to build page elements.

function icon(name, extra = "") {
  const span = el("span", { class: `icon i-${name}${extra}`, "aria-hidden": "true" });
  return window.eyeballIcons ? window.eyeballIcons.fill(span) : span;
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c != null) node.append(c);
  return node;
}

// Replaces what is inside a node. Empty slots (null) are skipped: replaceChildren() alone would print the word "null".
function fill(node, ...children) {
  node.replaceChildren(...children.flat().filter(c => c != null));
}
