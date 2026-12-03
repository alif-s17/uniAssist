# UniAssist Frontend Guide Pack

Adds the React Native (Expo) build guide to your repo. Works with `uniassist-ai-context` (backend/accuracy pack).

```
docs/08_FRONTEND_GUIDE.md      how to build the app (setup, screens, states, responsive, testing, ship, pitfalls)
docs/09_FRONTEND_PROMPTS.md    FE0–FE8 prompts in build order (≈ 4 h total)
AGENTS_FRONTEND_SECTION.md     paste into AGENTS.md / CLAUDE.md
app-starter/src/               tokens.ts, API types + client, routeBadge, useTheme, useLayout
```

## Install
```bash
cp -r uniassist-frontend-guide/docs/* /path/to/repo/docs/
cat uniassist-frontend-guide/AGENTS_FRONTEND_SECTION.md >> /path/to/repo/AGENTS.md
# keep the folder next to the repo so FE0 can copy app-starter/src into /app/src
```
Then run prompt **FE0** from `docs/09_FRONTEND_PROMPTS.md`.

## What was verified
- `tokens.ts`, `api/types.ts`, `api/client.ts`, `lib/routeBadge.ts` compile with TypeScript 5 in strict mode.
- Every color pair in `tokens.ts` was computed at ≥ 4.5:1 contrast (WCAG AA), light and dark.
- NOT verified here: `useTheme.ts`, `useLayout.ts` (need react-native), the Expo setup commands, and the screens — Expo templates and versions change, so trust what `create-expo-app` generates and use `npx expo install`.
