export async function onRequest(context) {
  const { request, env, params } = context;
  const upstream = env.API_ORIGIN;
  if (!upstream) return new Response(JSON.stringify({ detail: "API_ORIGIN ayarı eksik." }), { status: 503, headers: { "content-type": "application/json" } });
  const suffix = Array.isArray(params.path) ? params.path.join("/") : (params.path || "");
  const target = new URL(upstream.replace(/\\/$/, "") + "/api/v1/" + suffix);
  target.search = new URL(request.url).search;
  const headers = new Headers(request.headers);
  headers.set("origin", new URL(request.url).origin);
  const proxied = new Request(target, { method: request.method, headers, body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body, redirect: "manual" });
  return fetch(proxied);
}
