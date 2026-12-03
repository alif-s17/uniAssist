// Mirrors docs/07_API_CONTRACT.md. Change the backend and this file together.

export type Route = 'id_lookup' | 'typed' | 'extractive' | 'llm' | 'no_answer';

export interface Source {
  id: string;
  title: string;
  text: string;
  type?: string;
  score?: number;
}

export interface AskResponse {
  id: string;
  answer: string;
  route: Route;
  confidence?: number; // 0..1
  notes?: string[];
  sources: Source[];
}

export interface HistoryTurn {
  role: 'user' | 'assistant';
  text: string;
}

export interface AskRequest {
  question: string;
  history?: HistoryTurn[];
}

export interface AdvisorMatch {
  role: string;
  name: string;
  email?: string;
  room?: string;
  initial?: string;
}

export interface AdvisorResponse {
  found: boolean;
  matches: AdvisorMatch[];
}

export interface HealthResponse {
  status: 'ok';
  chunks: number;
  records?: number;
  dense_retrieval?: boolean;
  llm?: string | null;
  corpus_updated?: string | null;
}

export interface FeedbackRequest {
  answer_id: string;
  rating: 'up' | 'down';
  comment?: string;
}

export interface ApiErrorBody {
  error: { code: string; message: string };
}
