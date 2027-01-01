"use strict";
// Illustrations des articles sans photo : carte, booster, display ou lot. Dessins originaux, aucun visuel officiel.
const VISUELS = (() => {
  const teintes = [["#ffb03a", "#f26100", "#8f2b00"], ["#ff8a3d", "#d83a00", "#5e1200"], ["#ffd06b", "#f58a07", "#a14400"], ["#5b5049", "#241d19", "#090706"]];
  const rayons = Array.from({ length: 18 }, (_, i) => { const a = i * Math.PI / 9, b = a + .16, p = t => `${(100 + 260 * Math.cos(t)).toFixed(1)},${(128 + 260 * Math.sin(t)).toFixed(1)}`; return `<polygon points="100,128 ${p(a)} ${p(b)}"/>`; }).join("");
  const x = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const coupe = (t, n) => t.length > n ? t.slice(0, n - 1).trim() + "…" : t;
  let k = 0;
  return p => {
    const id = "v" + ++k, h = [...(p.extension + p.numero + p.nom)].reduce((s, c) => (s * 31 + c.charCodeAt(0)) >>> 0, 7), [a, b, c] = teintes[h % 4], or = h % 4 === 3 ? "#ff8a1f" : "#fff", num = (p.numero || "").replace(/_.*$/, "").split("-")[1] || "";
    const defs = `<defs><radialGradient id="${id}" cx=".5" cy=".42" r=".8"><stop stop-color="${a}"/><stop offset=".5" stop-color="${b}"/><stop offset="1" stop-color="${c}"/></radialGradient><linearGradient id="${id}s" x2="1" y2="1"><stop offset=".3" stop-color="#fff" stop-opacity="0"/><stop offset=".45" stop-color="#fff" stop-opacity=".38"/><stop offset=".52" stop-color="#fff" stop-opacity=".06"/><stop offset=".6" stop-color="#fff" stop-opacity=".22"/><stop offset=".72" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="${id}c"><rect width="200" height="280" rx="12"/></clipPath></defs>`;
    const t = (X, Y, s, v, o = "") => `<text x="${X}" y="${Y}" font-size="${s}" font-weight="800" fill="#fff" ${o}>${x(v)}</text>`, mil = 'text-anchor="middle"';
    const carte = (gros, bas) => `<g clip-path="url(#${id}c)"><rect width="200" height="280" fill="url(#${id})"/><g fill="#fff" opacity=".13">${rayons}</g><rect y="222" width="200" height="58" fill="#000" opacity=".5"/><rect width="200" height="280" fill="url(#${id}s)"/></g><circle cx="100" cy="128" r="55" fill="#000" opacity=".28"/><circle cx="100" cy="128" r="55" fill="none" stroke="${or}" stroke-width="2.500"/><circle cx="100" cy="128" r="61" fill="none" stroke="${or}" stroke-width="1" opacity=".6"/>${t(100, 142, gros.length > 3 ? 32 : 42, gros, mil)}${bas}<rect x="5" y="5" width="190" height="270" rx="9" fill="none" stroke="${or}" stroke-width="2" opacity=".75"/>`;
    const enTete = t(17, 36, 20, p.extension) + (p.rarete ? `<rect x="${183 - 12 - p.rarete.length * 11}" y="17" width="${12 + p.rarete.length * 11}" height="25" rx="12.500" fill="#fff"/><text x="${177 - p.rarete.length * 5.5}" y="35" font-size="15" font-weight="800" fill="#1b1310" ${mil}>${x(p.rarete)}</text>` : "");
    let d;
    if (p.type === "Booster") {
      const dents = Array.from({ length: 21 }, (_, i) => `${30 + i * 7},${i % 2 ? 8 : 14}`).join(" "), dentb = Array.from({ length: 21 }, (_, i) => `${170 - i * 7},${i % 2 ? 272 : 266}`).join(" ");
      d = `<clipPath id="${id}b"><polygon points="${dents} ${dentb}"/></clipPath><g clip-path="url(#${id}b)"><rect width="200" height="280" fill="url(#${id})"/><g fill="#fff" opacity=".14">${rayons}</g><rect width="200" height="280" fill="url(#${id}s)"/><g fill="#000" opacity=".2"><rect y="30" width="200" height="3"/><rect y="247" width="200" height="3"/></g><path d="M34 0v280M166 0v280" stroke="#fff" stroke-width="5" opacity=".18"/></g>${t(100, 142, 34, p.extension, mil)}<text x="100" y="168" font-size="15" font-weight="600" fill="#fff" ${mil}>Booster</text>`;
    } else if (p.type === "Display") {
      d = `<path d="M20 92L52 52H188L160 92z" fill="${a}"/><path d="M160 92L188 52V204L160 246z" fill="${c}"/><rect x="20" y="92" width="140" height="154" fill="url(#${id})"/><path d="M20 92H160V246H20z" fill="url(#${id}s)"/><path d="M20 128Q90 160 160 128" fill="none" stroke="#fff" stroke-width="2" opacity=".5"/>${t(90, 190, 32, p.extension, mil)}<text x="90" y="214" font-size="15" font-weight="600" fill="#fff" ${mil}>Display</text>`;
    } else if (p.type === "Carte") d = carte(num || p.extension, enTete + t(100, 256, 16, coupe(p.nom, 20), mil));
    else d = `<g transform="translate(24 26) scale(.76)"><g transform="rotate(-13 100 280)" opacity=".75"><rect width="200" height="280" rx="12" fill="${c}"/></g><g transform="rotate(12 100 280)"><rect width="200" height="280" rx="12" fill="${b}"/></g>${carte(p.extension || p.type, t(100, 256, 18, p.type, mil))}</g>`;
    return `<svg viewBox="0 0 200 280" aria-hidden="true">${defs}${d}</svg>`;
  };
})();
