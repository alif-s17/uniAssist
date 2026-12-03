import type { Route } from '../api/types';

export type BadgeTone = 'success' | 'primary' | 'warning';

export interface Badge {
  label: string;
  tone: BadgeTone;
}

/** Maps the backend `route` to the badge shown on an answer card (see 04_UIUX_DESIGN_PLAN.md). */
export function routeBadge(route: Route): Badge {
  switch (route) {
    case 'id_lookup':
    case 'typed':
      return { label: 'Direct answer', tone: 'success' };
    case 'extractive':
    case 'llm':
      return { label: 'From documents', tone: 'primary' };
    case 'no_answer':
    default:
      return { label: 'Not found', tone: 'warning' };
  }
}

/** Student IDs: digits only, 6-12 long (matches backend idlookup). */
export function isValidStudentId(value: string): boolean {
  return /^\d{6,12}$/.test(value.trim());
}
