# Frontend Prompts (build order)

Start every session with:
```
Read AGENTS.md, docs/08_FRONTEND_GUIDE.md and docs/07_API_CONTRACT.md. Work ONLY on the task below inside /app.
Use tokens/useTheme (no hard-coded colors), TypeScript strict, and the existing src/api/types.ts + client.ts.
Show files changed and the commands to verify. Run `npx tsc --noEmit` before saying done.
```

## FE0 — Scaffold (20 min)
```
Task FE0. Create the Expo app in /app (npx create-expo-app@latest app), remove unused demo screens, install:
@react-native-async-storage/async-storage expo-clipboard expo-linking (via `npx expo install`), @tanstack/react-query and zustand (npm).
Copy src/theme, src/api, src/lib from uniassist-frontend-guide/app-starter. Create .env and .env.example with EXPO_PUBLIC_API_URL.
Set up app/_layout.tsx with QueryClientProvider and StatusBar, and (tabs) with 3 tabs: Chat, My Advisor, More (placeholder screens).
Verify: npx expo start -> web opens, tabs switch.
```

## FE1 — API hooks + shared UI (30 min)
```
Task FE1. Write src/api/hooks.ts (useAsk, useAdvisor, useHealth per guide section 4).
Build components using useTheme/tokens: Screen (safe area + max-width container via useLayout), Badge (tone from routeBadge),
Chip, Skeleton, ErrorState (message + Retry), EmptyState, OfflineBanner (shown when useHealth fails).
Add unit tests for routeBadge and isValidStudentId.
```

## FE2 — Chat screen (60 min)
```
Task FE2. Implement the Chat screen per guide 5.1: FlatList of messages, MessageBubble (user) and AnswerCard (assistant) with
badge, notes, Copy, thumbs (call api.feedback; ignore failures silently), and a Not-found variant for route "no_answer".
ChatInput: Enter sends on web, disabled when empty/loading, 500-char limit. Suggested chips on the empty state.
Zustand store (useChatStore) persisted with AsyncStorage: current thread + last 20 chats; "New chat" button.
Auto-scroll unless the user scrolled up. KeyboardAvoidingView for iOS. Handle ApiError (network/timeout/429) inline with Retry.
```

## FE3 — Sources sheet (30 min)
```
Task FE3. Add SourcesSheet: on phones a bottom sheet using React Native Modal (slide animation, rounded top, backdrop tap closes,
Android back closes); on desktop (useLayout().isDesktop) a right-side panel 380px wide. Show each source's title and text with the
text selectable. Escape closes on web. Accessible labels on open/close controls.
```

## FE4 — My Advisor (30 min)
```
Task FE4. Implement My Advisor per guide 5.2: numeric input (digits only), isValidStudentId validation message, Find button + submit,
useAdvisor with enabled flag, result cards (email -> mailto via expo-linking, room -> copy via expo-clipboard with a small toast),
not-found and network-error states, clears stale result on input change. Do not log or persist student IDs.
```

## FE5 — Responsive shell + More (30 min)
```
Task FE5. Responsive shell: bottom tabs under 900px; at >= 900px a left sidebar (check whether the installed React Navigation supports
tabBarPosition "left"; otherwise render a custom sidebar in (tabs)/_layout.tsx and hide the tab bar). Chat content centered at 760px.
Build More: theme override (system/light/dark, persisted), clear history, backend status from /health, disclaimer text.
```

## FE6 — States, a11y, polish (30 min)
```
Task FE6. Walk guide section 7 (states) and section 9 (accessibility) for Chat and Advisor and fix every gap:
labels/roles, live-region/announce for new answers, 44px touch targets, font-scaling-safe layouts, focus ring + Tab order on web,
dark-mode check of every screen. Output a checklist with pass/fail and what you changed.
```

## FE7 — Tests + docs (30 min)
```
Task FE7. Add jest-expo + React Native Testing Library tests: AnswerCard (badge, notes, no_answer variant), chat store (persist, new chat),
Advisor validation, ApiError network vs HTTP. Add `npm test` script. Write app/README.md (run backend + app, phone setup with LAN IP, build web)
and update the root README with 3 screenshots taken with the FICTIONAL sample corpus.
```

## FE8 — Build web (15 min)
```
Task FE8. Run `npx expo export -p web`, serve app/dist locally, confirm the app works against the backend with CORS.
Add a short "Deploy" section to app/README.md (static hosting + HTTPS API + UNIASSIST_CORS_ORIGINS). Report any web-only issues found.
```

## Fix-it prompts
**Cannot reach server**
```
The app shows "Cannot reach the server". Check in order: EXPO_PUBLIC_API_URL value and whether Expo was restarted, localhost vs LAN IP,
backend started with --host 0.0.0.0, CORS headers on /api/v1/*, firewall. Add a debug line on the error screen showing API_URL and the failing path.
```
**Layout review**
```
Review all screens at 360px, 768px and 1280px widths and in dark mode. List overflow, clipped text, tiny touch targets, missing states, hard-coded colors; fix them.
```
