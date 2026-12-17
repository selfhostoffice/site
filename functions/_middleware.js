// Pages _redirects cannot match on host, so send the duplicate hosts to the canonical domain here.
// www.selfhostoffice.com and selfhostoffice.pages.dev both served full copies of the site.
const DUPES = new Set(['www.selfhostoffice.com', 'selfhostoffice.pages.dev']);
export function onRequest({ request, next }) {
  const u = new URL(request.url);
  if (DUPES.has(u.hostname)) return Response.redirect('https://selfhostoffice.com' + u.pathname + u.search, 301);
  return next();
}
