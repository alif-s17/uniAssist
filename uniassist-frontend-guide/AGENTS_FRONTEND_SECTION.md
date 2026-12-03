## Frontend (append this to AGENTS.md)

App lives in `/app` (Expo + TypeScript + Expo Router, iOS/Android/web). Read `docs/08_FRONTEND_GUIDE.md` before any UI work.

Rules:
1. All colors/spacing/radius/font sizes from `src/theme/tokens.ts` via `useTheme()`. No hex values in components.
2. The only network code is `src/api/client.ts`; types in `src/api/types.ts` mirror `docs/07_API_CONTRACT.md`. Change both sides together.
3. Every screen has loading, empty, error (+Retry), offline, and (for chat) not-found states.
4. Backend `route` → badge via `routeBadge()`; `no_answer` is never styled like a normal answer.
5. Student IDs are never persisted, logged or put in screenshots.
6. Native libs only via `npx expo install`; avoid new dependencies unless the guide lists them.
7. Phones can't use `localhost`; API URL comes from `EXPO_PUBLIC_API_URL`.
8. Definition of done: `npx tsc --noEmit` clean, lint clean, tests pass, checked at 360px and ≥1280px, light and dark.
