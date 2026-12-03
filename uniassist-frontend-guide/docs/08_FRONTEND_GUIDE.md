# Frontend Guide — UniAssist app (React Native with Expo: iOS + Android + Web)

Goal of the MVP: a clean app with **Chat** (answer card + sources) and **My Advisor** (student-ID lookup), working on web and phone, backed by the Flask API in `docs/07_API_CONTRACT.md`.
Design rules live in `04_UIUX_DESIGN_PLAN.md` (from the first kit). This guide says **how to build it**.

## 1. Decisions for a short build (and why)
| Topic | Choice | Reason |
|---|---|---|
| Framework | Expo + TypeScript + Expo Router | One codebase for web and phones; file-based routes |
| Styling | **Plain `StyleSheet` + `tokens.ts`** | Zero setup risk. NativeWind/Tamagui are optional later (the first kit suggested NativeWind; for 3–5 h, StyleSheet is safer) |
| Server data | `@tanstack/react-query` | Loading/error/retry for free |
| Local state | `zustand` + AsyncStorage persist | Chat history + settings |
| Sources panel | RN `Modal` (sheet on phone, side panel on web) | Avoids bottom-sheet library setup problems; swap later |
| Lists | `FlatList` | Good enough; FlashList later if slow |
| Streaming | **Not in MVP** | Needs backend SSE; add after core works |
| Icons | `@expo/vector-icons` (ships with Expo) | No extra install |

## 2. Setup (≈ 20 min)
```bash
# from the repo root (next to uniassist/)
npx create-expo-app@latest app          # default template includes TypeScript + Expo Router
cd app
npx expo install @react-native-async-storage/async-storage expo-clipboard expo-linking
npm install @tanstack/react-query zustand
# copy starter files from the pack:
mkdir -p src/theme src/api src/lib
cp ../uniassist-frontend-guide/app-starter/src/theme/*  src/theme/
cp ../uniassist-frontend-guide/app-starter/src/api/*    src/api/
cp ../uniassist-frontend-guide/app-starter/src/lib/*    src/lib/
echo "EXPO_PUBLIC_API_URL=http://localhost:7860" > .env
npx expo start            # press w = web, scan QR with Expo Go = phone
```
- The template's folders/versions can change; trust what `create-expo-app` generated, and always install native libs with `npx expo install` (it picks compatible versions).
- If the template has demo screens (explore, modal), delete what you don't use.
- Backend must run with CORS on and, for phones, bound to all interfaces: `python -m uniassist serve --host 0.0.0.0`.

### Testing on a phone
1. Phone and laptop on the same Wi-Fi.
2. Find your laptop LAN IP (`ipconfig` / `ifconfig`), set `EXPO_PUBLIC_API_URL=http://<ip>:7860` in `.env`, **restart** `expo start` (env vars are read at start).
3. Allow Python/port 7860 through the laptop firewall.
4. Android emulator: use `http://10.0.2.2:7860`. iOS simulator: `http://localhost:7860` works.
5. `localhost` on a physical phone points to the phone itself — the most common "Cannot reach server" cause.

## 3. Folder structure
```
app/
  app/                          # Expo Router routes
    _layout.tsx                 # QueryClientProvider, theme, StatusBar, shell
    (tabs)/
      _layout.tsx               # tabs (phone) / sidebar (desktop)
      index.tsx                 # Chat
      advisor.tsx               # My Advisor
      more.tsx                  # History, theme, about/disclaimer, clear data
  src/
    api/        types.ts client.ts hooks.ts          # hooks.ts = useAsk, useAdvisor, useHealth
    components/ AnswerCard.tsx Badge.tsx ChatInput.tsx Chip.tsx MessageBubble.tsx
                SourcesSheet.tsx Skeleton.tsx ErrorState.tsx EmptyState.tsx OfflineBanner.tsx Screen.tsx
    features/chat/    useChatStore.ts   suggestions.ts
    lib/        routeBadge.ts useLayout.ts format.ts
    theme/      tokens.ts useTheme.ts
```
`api/types.ts`, `api/client.ts`, `lib/routeBadge.ts`, `theme/tokens.ts` are provided (the first four were type-checked in strict mode; `useTheme.ts` and `useLayout.ts` were not, since they import react-native).

## 4. Data layer
```ts
// src/api/hooks.ts  (write this)
export const useAsk = () => useMutation({ mutationFn: api.ask });
export const useAdvisor = (id: string, enabled: boolean) =>
  useQuery({ queryKey: ['advisor', id], queryFn: () => api.advisor(id), enabled, retry: false });
export const useHealth = () => useQuery({ queryKey: ['health'], queryFn: api.health, retry: 1, refetchInterval: 30000 });
```
- Send the last 3 turns as `history` (once the backend supports it). Ignore the field if the backend doesn't.
- `ApiError.isNetwork` → show the "Cannot reach server" screen with Retry and the configured URL (helps debugging); other errors → inline message on the answer.
- Never show raw error text from the server without a fallback sentence.

## 5. Screen specs

### 5.1 Chat (`(tabs)/index.tsx`)
- Layout: header (title, New chat) · message list · input bar. Content centered, `maxWidth = useLayout().contentMaxWidth`.
- Empty state: greeting + 4–6 suggestion chips (e.g., "Tuition fee per credit?", "Prerequisites of CSE 4509", "Who is the Dean of SoBE?", "Last date of admission", "Find my advisor"). Chip tap sends the question.
- Send: disabled when empty/loading; trim; max 500 chars (show counter near the limit); Enter sends on web, Shift+Enter newline.
- While waiting: assistant bubble with a skeleton/typing indicator.
- **AnswerCard** (assistant message):
  - Badge from `routeBadge(route)`.
  - Answer text (selectable); `notes[]` as small muted lines (freshness warnings, ambiguity hints).
  - Actions: Copy · 👍 · 👎 · "Sources (n)".
  - `no_answer` → "Not found" state: message + 3 suggested questions + "Contact the university office" hint. Never style it as a normal answer.
  - Low `confidence` (< 0.4, if provided) → subtle "Please verify" tag.
- **SourcesSheet**: list of `{title, text}`; phones: bottom sheet via `Modal` (`animationType="slide"`, transparent, rounded top); desktop: right-side panel (width 380).
- Auto-scroll to the newest message unless the user has scrolled up.
- Persist the last 20 chats (zustand persist → AsyncStorage). "New chat" clears the current thread.

### 5.2 My Advisor (`(tabs)/advisor.tsx`)
- Numeric input (`keyboardType="number-pad"`, `inputMode="numeric"`), strip non-digits, validate with `isValidStudentId` (6–12 digits) before calling.
- Button "Find advisor" (also on submit). Loading → skeleton card.
- Result card per match: role + name (title), email (tap → `Linking.openURL('mailto:…')`), room (tap → copy with toast), initial.
- `found:false` → "No advisor found for this ID. Check the number or contact your department."
- Clear stale result when the input changes. Don't store IDs in history/analytics.

### 5.3 More (`(tabs)/more.tsx`)
Theme (system/light/dark), clear history, backend status (`/health`: chunks, corpus_updated), disclaimer: "Answers come from university documents and may be out of date. Check with the office for important decisions."

## 6. Responsive shell
| Width | Navigation | Chat width | Sources |
|---|---|---|---|
| < 600 | bottom tabs | full | bottom sheet |
| 600–899 | bottom tabs | max 680 | bottom sheet |
| ≥ 900 (web) | left sidebar (nav + recent chats) | max 760, centered | right panel |
Expo Router's `Tabs` is built on React Navigation; recent versions support `tabBarPosition: 'left'` for a sidebar-style bar — **verify in the version you installed**; if unavailable, render your own sidebar `View` in `(tabs)/_layout.tsx` when `useLayout().isDesktop` and hide the tab bar.

## 7. Required states (every screen)
| State | Behavior |
|---|---|
| Loading | skeleton/typing indicator, no layout jump |
| Empty | helpful text + actions (chips) |
| Error | message + **Retry** button |
| Offline / API down | top banner (`OfflineBanner`) when `useHealth` fails; full-screen ErrorState on first load |
| Rate limited (429) | "Too many questions — try again in a minute." |
| Not found | see 5.1 |

## 8. Styling rules
- Import colors from `useTheme()`; **no hex strings in components**. Spacing/radius/font from `tokens.ts`.
- Touch targets ≥ 44×44 (`minTouchTarget`); use `hitSlop` for small icons.
- Body 16, caption 14. System fonts only (no font loading in MVP).
- Dark mode follows system (`useColorScheme`); user override in More.
- Contrast: all token pairs in `tokens.ts` were computed at ≥ 4.5:1 (light and dark). Re-check if you change colors.
- Shadows differ per platform; prefer borders + `surface` colors for elevation.

## 9. Accessibility checklist
- [ ] `accessibilityRole` + `accessibilityLabel` on icon buttons, chips, tabs
- [ ] New assistant answer is announced (`accessibilityLiveRegion="polite"` on Android; on iOS use `AccessibilityInfo.announceForAccessibility`)
- [ ] Inputs have labels; errors are text, not color only
- [ ] Layout survives system font scaling (no fixed heights on text containers)
- [ ] Web: visible focus ring, logical Tab order, Enter/Escape work in the sheet/panel
- [ ] Sheet closes with hardware back (Android) and Escape (web)

## 10. Testing
| Level | Tool | What |
|---|---|---|
| Types | `npx tsc --noEmit` | must be clean |
| Lint | `npx expo lint` | no warnings in changed files |
| Unit | Jest + `@testing-library/react-native` | `routeBadge`, `isValidStudentId`, chat store, AnswerCard renders badge/notes |
| API mocks | `msw` or `jest.fn` fetch | `ApiError` network vs HTTP |
| Manual smoke (10 min) | web + phone | ask 5 questions, open sources, thumbs, advisor valid/invalid ID, kill backend → banner → restart → recover |
Jest setup for Expo: use the `jest-expo` preset (`npx expo install jest-expo jest @types/jest --dev` and follow Expo's testing docs for the installed SDK).

## 11. Build & ship
```bash
cd app
npx expo export -p web         # static site in app/dist  (host on Netlify / Vercel / Cloudflare Pages / GitHub Pages)
npx eas build -p android --profile preview    # needs a free Expo account; installable APK
```
- Production API must be **HTTPS**; set `EXPO_PUBLIC_API_URL` at build time.
- Backend `UNIASSIST_CORS_ORIGINS` must include the deployed web origin.
- GitHub Pages/subfolder hosting may need `experiments.baseUrl` in `app.json`; check Expo's web docs for your SDK.

## 12. Common pitfalls
| Symptom | Cause / fix |
|---|---|
| "Cannot reach server" on phone only | `localhost` in `.env`; use LAN IP, restart Expo, open firewall |
| Works on phone, fails in browser | CORS missing on the Flask server |
| `.env` change ignored | Restart `expo start` (add `--clear` if needed) |
| Layout broken at wide widths | Content not wrapped in max-width container |
| Keyboard covers input on phone | wrap chat in `KeyboardAvoidingView` (behavior `padding` on iOS) |
| `Modal` sheet won't close on web | handle Escape key + backdrop press |
| Package version warnings | reinstall with `npx expo install <pkg>` |
| Text vanishes in dark mode | hard-coded colors; use `useTheme()` |

## 13. Definition of done (frontend MVP)
- [ ] Chat works on web **and** a real phone against the real backend
- [ ] AnswerCard: badge, notes, copy, thumbs, sources sheet/panel
- [ ] Advisor screen: valid, invalid, not-found, network error
- [ ] Light + dark; 360 px phone and ≥ 1280 px web layouts
- [ ] All 6 states exist for Chat and Advisor
- [ ] `tsc` and lint clean; unit tests pass
- [ ] README: how to run backend + app, screenshots, `.env.example`
- [ ] No real student IDs, emails or corpus data in screenshots or the repo
