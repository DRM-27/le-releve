// Redirection des anciennes adresses de pages de jeux (Cloudflare Pages Functions).
//
// Pourquoi : jusqu'au 03/12, l'adresse d'une page de jeu contenait le nom du jeu, qui change à chaque mise à jour
// (« [UPD 11] », « [DAY 2 🎁] »…). L'ancienne adresse renvoyait alors une erreur 404, y compris pour des pages que Google montrait.
// Les adresses sont maintenant fixes (tools/adresses.py), et toute adresse /jeux/<n'importe quoi>-<id>/ qui n'existe pas
// est redirigée (301, définitive) vers la page actuelle du même jeu, dans la même langue.
//
// La fonction ne s'exécute que sur /jeux/*, /en/jeux/*, /es/jeux/* et /pt-br/jeux/* (_routes.json, écrit par tools/build.py).
// Une page qui existe est servie telle quelle ; seules les 404 sont examinées.

const GAME_PATH = /^\/((?:en|es|pt-br)\/)?jeux\/([^/]+)\/?$/;

export function cibleRedirection(pathname, adresses) {
  const m = pathname.match(GAME_PATH);
  if (!m) return null;
  const id = (m[2].match(/(\d{4,})$/) || [])[1];
  if (!id) return null;
  const slug = adresses[id];
  if (!slug || slug === m[2]) return null;
  return `/${m[1] || ""}jeux/${slug}/`;
}

export async function onRequest(context) {
  const res = await context.next();
  if (res.status !== 404) return res;
  try {
    const url = new URL(context.request.url);
    if (!GAME_PATH.test(url.pathname)) return res;
    const r = await context.env.ASSETS.fetch(new URL("/api/jeux/adresses.json", url.origin));
    if (!r.ok) return res;
    const cible = cibleRedirection(url.pathname, await r.json());
    if (!cible) return res;
    return Response.redirect(url.origin + cible + url.search, 301);
  } catch (e) {
    return res;
  }
}
