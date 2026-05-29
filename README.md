# dungeon-web

Browser front-end for the mainframe-parity Zork in `~/Projects/zork-term`.

- **Frontend**: Next.js 16 + TypeScript + Tailwind v4 (App Router, Turbopack)
- **API**: stateless Python serverless function at `api/turn.py`, calls `zork.turn(state, command)`
- **State**: localStorage on the client (anonymous play); Supabase optional later
- **Deploy target**: `dungeon.brightpathtechnology.io` via Vercel

## Source of truth for `zork.py`

`~/Projects/zork-term/zork.py` is canonical. `api/zork.py` is a tracked copy that Vercel deploys. Refresh it before committing any game-logic change:

```bash
./scripts/sync-zork.sh
```

(Vercel doesn't follow symlinks outside the project root, so a real copy is the right move.)

## Local development

Two modes:

```bash
# Frontend only — fast iteration on UI. The /api/turn fetch will 404.
npm run dev

# Full stack — Next.js + Python function. Requires the Vercel CLI.
npx vercel dev
```

For full-stack `vercel dev` you'll be prompted once to link the project to a Vercel account. Anonymous play needs no env vars.

## Deploy

```bash
./scripts/sync-zork.sh        # refresh api/zork.py
npm run build                 # confirm clean
npx vercel --prod             # deploy
```

DNS: `dungeon.brightpathtechnology.io` → Vercel project (not yet wired).

## Architecture

```
┌──────────────────┐   POST /api/turn       ┌────────────────────┐
│ app/page.tsx     │ ─────────────────────▶ │ api/turn.py        │
│ (client, React)  │   {state, command}     │  zork.turn(...)    │
│ localStorage     │ ◀───────────────────── │ stateless function │
└──────────────────┘   {state, output, ...} └────────────────────┘
```

A single turn: client sends current `state` (or `null` for a new game) plus the typed `command`. The Python function loads a `World`, runs the parser + ticks, and returns the new state, the captured stdout (`output`), and the meta (`score`, `moves`, `game_over`). Client appends `output` to the transcript and overwrites the saved state.
