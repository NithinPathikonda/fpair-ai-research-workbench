// Shapes returned by the FastAPI JSON API (/api/v1, see brain/web/app.py).

export interface Paper {
  id: string;
  title: string;
  authors: string | null;
  published: string | null;
  source: string | null;
  url: string | null;
  pdf_url: string | null;
  abstract: string | null;
  categories: string | null;
  code_repo: string | null;
  citations: number;
  hf_upvotes: number;
  score: number;
  reasons: string;
  status: 'new' | 'skim' | 'skip' | 'deep';
  note_path: string | null;
}

export interface Review {
  due: string;
  step: number;
  concept: string;
  question: string;
  answer: string;
}

export interface MasteryRow {
  concept: string;
  level: number;
  evidence: string;
  touched: string;
  papers: string;
}

export interface Today {
  top: Paper[];
  skim: Paper[];
  due: Review[];
  due_count: number;
  last_fetch: string;
  n_papers: number;
  n_notes: number;
  roadmap: { overall_pct: number; mastered: number; total: number };
  fetching: boolean;
}

export interface FetchState {
  fetching: boolean;
  log: string[];
}

export interface PaperDetail {
  paper: Paper;
  note_html: string;
  fm: Record<string, unknown>;
  related: (Paper & { score: number })[];
  links: { src: string; dst: string; kind: string }[];
  concepts: { key: string; name: string; level: number }[];
}

export interface PromptResult {
  title: string;
  hint: string;
  full: string;
  parts: string[];
}

export interface IngestResult {
  ok: boolean;
  type?: string;
  path?: string | null;
  messages?: string[];
  problems?: string[];
}

export interface TutorData {
  due_now: Review[];
  upcoming: Review[];
  mastery: MasteryRow[];
  done: string[];
}

export interface Resource {
  title: string;
  url: string;
  channel?: string;
  author?: string;
  type?: string;
}

export interface RoadmapNode {
  slug: string;
  concept: string;
  prereqs: string[];
  why_papers: string;
  intuition: string;
  search_query: string;
  target_level: number;
  video?: Resource;
  blog?: Resource;
  level: number;
  evidence: string;
  status: 'mastered' | 'learning' | 'ready' | 'locked';
  prereq_missing: string[];
}

export interface RoadmapStage {
  id: string;
  title: string;
  subtitle: string;
  goal: string;
  pct: number;
  nodes: RoadmapNode[];
}

export interface Roadmap {
  stages: RoadmapStage[];
  total: number;
  started: number;
  mastered: number;
  overall_pct: number;
}

export interface TrendItem extends Paper {
  trend_score: number;
  finding: string;
  signals: string[];
  is_breakthrough: boolean;
}

export interface Trends {
  query: string;
  items: TrendItem[];
  themes: [string, number][];
  errors: string[];
  stats: { total?: number; breakthroughs?: number; with_code?: number };
  suggestions: string[];
}

export interface Idea {
  date: string;
  name: string;
  knowledge: string;
  tech: string;
  money: string;
  verdict: string;
  test: string;
  why: string;
}

export interface SynthData {
  noted: Paper[];
  candidates: Paper[];
  syntheses: { id: string; title: string; path: string; verdict: string }[];
}

export interface Note {
  path: string;
  fm: Record<string, unknown>;
  html: string;
}

export interface SearchResult {
  notes: { path: string; title: string; snip: string }[];
  papers: Paper[];
}
