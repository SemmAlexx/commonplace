export type Doc = {
  id: string;
  name: string;
  status: "queued" | "indexing" | "ready" | "error";
  pages: number;
  chunks: number;
  bytes: number;
  error: string | null;
  extension: string;
  created_at: string;
};
export type Source = {
  citation: number;
  chunk_id: number;
  document_id: string;
  name: string;
  page: number;
  text: string;
  cosine: number;
  retrieval_score: number;
};
export type Message = {
  id: string;
  conversation_id: string;
  question: string;
  scope: string[];
  mode: "quotes" | "local";
  status:
    | "queued"
    | "answering"
    | "answered"
    | "insufficient"
    | "error"
    | "cancelled"
    | "interrupted";
  answer: string | null;
  sources: Source[];
  error: string | null;
  metrics: {
    elapsed_ms?: number;
    retrieved_chunks?: number;
    generator?: string | null;
  };
  created_at: string;
};
export type Conversation = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  turns: number;
};
export type Health = {
  models: {
    state: "starting" | "ready" | "unavailable";
    error: string | null;
    generator: string | null;
    embedding: string;
    modes: string[];
    pending_jobs: number;
  };
};
