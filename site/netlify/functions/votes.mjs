/**
 * Rooftop votes for PanamaLive.Ai.
 *
 * GET  /api/votes          -> { threshold, counts: { <venueId>: n } }
 * POST /api/votes {id,voter} -> toggles that voter's vote, returns fresh counts
 *
 * Storage is one tiny record per voter per venue (`v/<venueId>/<voterId>`)
 * rather than a single counter per venue. Blobs have no locking and last write
 * wins, so a shared counter would silently drop votes cast in the same instant.
 * Per-voter records are idempotent, make one-vote-per-person the natural state
 * rather than something to enforce, and make un-voting a delete.
 *
 * This is a POPULARITY SIGNAL, not an election. There is no login, so a
 * determined person can vote again from a fresh browser. The per-IP limit below
 * stops casual repeat-tapping and nothing more. Do not attach a prize to it
 * without adding real identity.
 */
import { getStore } from '@netlify/blobs';

// Only these ids are accepted, so a junk or probing request cannot create keys.
const VENUES = new Set([
  'terraplen', 'lazotea', 'casacasco', 'tantalo', 'ammi',
  'laneta', 'lafisheria', 'cielo', 'terrat', 'primavera',
]);

const THRESHOLD = 5;          // hide a count until a venue has this many votes
const RATE_MAX = 30;          // vote actions allowed per IP per window
const RATE_WINDOW = 60 * 60 * 1000;

function store() {
  // Keep preview and branch deploys out of the live tally.
  const production = process.env.CONTEXT === 'production';
  return getStore({
    name: production ? 'rooftop-votes' : 'rooftop-votes-preview',
    consistency: 'strong',
  });
}

async function tally(s) {
  const counts = {};
  for (const v of VENUES) counts[v] = 0;
  const { blobs } = await s.list({ prefix: 'v/' });
  for (const b of blobs) {
    const id = b.key.split('/')[1];
    if (counts[id] !== undefined) counts[id] += 1;
  }
  return counts;
}

// The raw IP is never stored - only a short digest of it, which is enough to
// rate-limit and useless for identifying anyone.
async function digest(value) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
  return [...new Uint8Array(buf)].slice(0, 8)
    .map((b) => b.toString(16).padStart(2, '0')).join('');
}

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
  });

export default async (req, context) => {
  let s;
  try {
    s = store();
  } catch (err) {
    // Blobs unavailable: say so plainly rather than 500ing. The page treats a
    // failed vote endpoint as "no counts yet" and stays fully usable.
    return json({ error: 'store_unavailable', detail: String(err && err.message) }, 503);
  }

  try {
    if (req.method === 'GET') {
      return json({ threshold: THRESHOLD, counts: await tally(s) });
    }
    if (req.method !== 'POST') {
      return json({ error: 'method_not_allowed' }, 405);
    }

    let body;
    try {
      body = await req.json();
    } catch {
      return json({ error: 'bad_request' }, 400);
    }

    const id = String(body.id || '');
    const voter = String(body.voter || '').replace(/[^A-Za-z0-9-]/g, '').slice(0, 40);
    if (!VENUES.has(id) || voter.length < 8) {
      return json({ error: 'bad_request' }, 400);
    }

    const ip = context?.ip || req.headers.get('x-nf-client-connection-ip') || 'unknown';
    const rateKey = 'rl/' + await digest(ip);
    const now = Date.now();
    const seen = (await s.get(rateKey, { type: 'json' })) || { n: 0, t: now };
    if (now - seen.t > RATE_WINDOW) { seen.n = 0; seen.t = now; }
    if (seen.n >= RATE_MAX) {
      return json({ error: 'rate_limited', threshold: THRESHOLD, counts: await tally(s) }, 429);
    }
    seen.n += 1;
    await s.setJSON(rateKey, seen);

    const key = `v/${id}/${voter}`;
    const had = await s.get(key);
    if (had === null) await s.setJSON(key, { t: now });
    else await s.delete(key);

    return json({ voted: had === null, threshold: THRESHOLD, counts: await tally(s) });
  } catch (err) {
    return json({ error: 'failed', detail: String(err && err.message) }, 500);
  }
};

export const config = { path: '/api/votes' };
