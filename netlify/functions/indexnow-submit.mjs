const SITE = "https://sudusi.netlify.app";
const KEY = "ffc182127163f46e4ceacf3b380c7258";
const ENDPOINT = "https://api.indexnow.org/indexnow";

export default async (request) => {
  if (request.method !== "POST") {
    return new Response(JSON.stringify({ error: "Method not allowed" }), {
      status: 405,
      headers: { "content-type": "application/json", "allow": "POST" },
    });
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return new Response(JSON.stringify({ error: "Invalid JSON body" }), {
      status: 400,
      headers: { "content-type": "application/json" },
    });
  }

  const event = typeof body?.event === "string" ? body.event : "published";
  if (!["published", "updated", "deleted"].includes(event)) {
    return new Response(JSON.stringify({ error: "Event must be published, updated, or deleted" }), {
      status: 400,
      headers: { "content-type": "application/json" },
    });
  }

  const raw = typeof body?.url === "string" ? body.url : "";
  let target;
  try {
    target = new URL(raw);
  } catch {
    return new Response(JSON.stringify({ error: "A valid article URL is required" }), {
      status: 400,
      headers: { "content-type": "application/json" },
    });
  }

  if (
    target.origin !== SITE ||
    !target.pathname.startsWith("/article/") ||
    target.pathname.length <= "/article/".length ||
    target.search ||
    target.hash
  ) {
    return new Response(JSON.stringify({ error: "Only canonical Sudusi article URLs can be submitted" }), {
      status: 400,
      headers: { "content-type": "application/json" },
    });
  }

  const payload = {
    host: new URL(SITE).host,
    key: KEY,
    keyLocation: `${SITE}/${KEY}.txt`,
    urlList: [target.href],
  };

  let lastStatus = 0;
  let lastMessage = "";
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const response = await fetch(ENDPOINT, {
        method: "POST",
        headers: { "content-type": "application/json; charset=utf-8" },
        body: JSON.stringify(payload),
      });
      lastStatus = response.status;
      lastMessage = (await response.text()).slice(0, 500);

      if (response.ok) {
        console.log("[IndexNow] Accepted", event, target.href, response.status);
        return new Response(JSON.stringify({
          submitted: true,
          url: target.href,
          event,
          indexnowStatus: response.status,
        }), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      }

      if (response.status !== 429 && response.status < 500) break;
    } catch (error) {
      lastMessage = String(error?.message || error);
    }

    if (attempt < 2) await new Promise((resolve) => setTimeout(resolve, 500 * (2 ** attempt)));
  }

  console.error("[IndexNow] Submission failed", event, target.href, lastStatus, lastMessage);
  return new Response(JSON.stringify({
    submitted: false,
    indexnowStatus: lastStatus || null,
    error: lastMessage || "IndexNow request failed",
  }), {
    status: 502,
    headers: { "content-type": "application/json" },
  });
};
