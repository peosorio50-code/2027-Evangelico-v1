// O desenho da marca em pedaços: céu, morros, casa com alguém orando na janela e ipê. Mesmas formas do site.
const DEFS = `<defs>
<linearGradient id="gCeu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#86bbe0"/><stop offset=".62" stop-color="#fbd3bd"/><stop offset="1" stop-color="#fff0c4"/></linearGradient>
<linearGradient id="gLonge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a3bbd6"/><stop offset="1" stop-color="#fbe3c4"/></linearGradient>
<linearGradient id="gMeio" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6d95bb"/><stop offset="1" stop-color="#a3bbd6"/></linearGradient>
<linearGradient id="gQuarto" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe89a"/><stop offset="1" stop-color="#ffbf5c"/></linearGradient>
<clipPath id="vidro"><rect x="112" y="522" width="136" height="104"/></clipPath></defs>`;
const sol = (x, y, r) => `<g><circle cx="${x}" cy="${y}" r="${r * 2.05}" fill="#ffc93a" opacity=".2"/><circle cx="${x}" cy="${y}" r="${r * 1.5}" fill="#ffc93a" opacity=".34"/><circle cx="${x}" cy="${y}" r="${r}" fill="#ffc93a"/></g>`;
// quem ora de joelhos ao lado da cama, dentro do vidro (112..248 x 522..626)
const orando = `<g clip-path="url(#vidro)"><path d="M190 594 H262 V630 H190Z" fill="#a5532c"/><path d="M186 584 Q188 577 198 577 H262 V600 H186Z" fill="#fff3d2"/><path d="M216 577 Q220 566 236 566 H262 V579 H216Z" fill="#fffaf0"/>
<g fill="none" stroke="#4a2433" stroke-linecap="round" stroke-linejoin="round"><path d="M138 619 H164" stroke-width="10"/><path d="M164 616 L153 594" stroke-width="15"/><path d="M153 593 C152 580 160 568 169 563" stroke-width="18"/><path d="M168 567 L183 577 L190 562" stroke-width="7.5"/></g><circle cx="180" cy="551" r="10.5" fill="#4a2433"/></g>`;
const janela = `<rect x="104" y="514" width="152" height="120" fill="#c9502f"/><rect class="quarto" x="112" y="522" width="136" height="104" fill="url(#gQuarto)"/>${orando}<path d="M96 634H264V642H96Z" fill="#8f3520"/>`;
const casa = (t = "") => `<g transform="${t}"><rect x="66" y="500" width="300" height="166" fill="#fff6e6"/><path d="M290 500H366V666H290Z" fill="#e6c9b4"/>
<rect x="292" y="370" width="28" height="60" fill="#e6c9b4"/><rect x="288" y="364" width="36" height="10" fill="#c9502f"/>
<path d="M40 506 L104 408 H328 L392 506Z" fill="#c9502f"/><path d="M104 408 H328 L339 425 H93Z" fill="#e87a50"/><path d="M40 506H392V514H40Z" fill="#8f3520"/>
<rect x="306" y="566" width="44" height="100" fill="#8f3520"/><circle cx="342" cy="618" r="3" fill="#ffd75e"/>${janela}</g>`;
const ipe = (t = "") => `<g transform="${t}"><path d="M452 672 C460 630 456 600 432 560 M455 622 C470 590 486 580 504 556 M454 610 C452 580 464 556 466 530" stroke="#4b3a3f" stroke-width="12" fill="none" stroke-linecap="round"/>
<g fill="#e8a91e"><circle cx="424" cy="552" r="36"/><circle cx="510" cy="556" r="36"/><circle cx="466" cy="566" r="32"/></g><g fill="#ffd23d"><circle cx="436" cy="524" r="37"/><circle cx="474" cy="500" r="42"/><circle cx="512" cy="528" r="35"/><circle cx="474" cy="538" r="28"/></g></g>`;
// morros numa tela de largura 1080: y é onde começa o morro mais distante, h até onde desce
const morros = (y, h) => `<path d="M0 ${y + 40} C90 ${y} 170 ${y + 38} 270 ${y + 20} S430 ${y - 36} 540 ${y + 6} S700 ${y + 60} 800 ${y + 28} S960 ${y - 40} 1080 ${y + 4} V${h} H0Z" fill="url(#gLonge)"/>
<path d="M0 ${y + 130} C130 ${y + 70} 260 ${y + 92} 370 ${y + 114} S550 ${y + 146} 680 ${y + 110} S900 ${y + 40} 1080 ${y + 104} V${h} H0Z" fill="url(#gMeio)"/>`;
const svg = (w, h, dentro, x = "") => `<svg class="arte" viewBox="0 0 ${w} ${h}" preserveAspectRatio="xMidYMax slice" ${x}>${DEFS}${dentro}</svg>`;
if (typeof module !== "undefined") module.exports = { casa, ipe, sol, morros, janela, svg };
