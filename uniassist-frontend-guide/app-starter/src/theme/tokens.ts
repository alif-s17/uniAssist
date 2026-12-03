// Design tokens: the ONLY place colors, spacing, radius and type sizes live.
// Contrast pairs below were checked against WCAG AA (>= 4.5:1 for text).

export type ThemeName = 'light' | 'dark';

export interface Colors {
  bg: string;
  surface: string;
  surfaceAlt: string;
  border: string;
  text: string;
  muted: string;
  primary: string;
  onPrimary: string;
  success: string;
  warning: string;
  danger: string;
  userBubble: string;
  onUserBubble: string;
}

export const colors: Record<ThemeName, Colors> = {
  light: {
    bg: '#F7F8FA',
    surface: '#FFFFFF',
    surfaceAlt: '#EEF1F6',
    border: '#D9DEE7',
    text: '#14181F',
    muted: '#5B6472',
    primary: '#2457D6',
    onPrimary: '#FFFFFF',
    success: '#17744A',
    warning: '#8A5A00',
    danger: '#B42318',
    userBubble: '#2457D6',
    onUserBubble: '#FFFFFF',
  },
  dark: {
    bg: '#0E1116',
    surface: '#171B22',
    surfaceAlt: '#1F2530',
    border: '#2C3442',
    text: '#E8EBF0',
    muted: '#9AA3B2',
    primary: '#6C95FF',
    onPrimary: '#0E1116',
    success: '#4CC38A',
    warning: '#E5B450',
    danger: '#FF8A80',
    userBubble: '#6C95FF',
    onUserBubble: '#0E1116',
  },
};

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;
export const radius = { card: 12, bubble: 20, chip: 999, input: 12 } as const;
export const font = { caption: 14, body: 16, title: 20, heading: 24 } as const;

// Layout breakpoints (px)
export const breakpoints = { tablet: 600, desktop: 900 } as const;
export const maxContentWidth = { chat: 760, tablet: 680 } as const;
export const minTouchTarget = 44;
