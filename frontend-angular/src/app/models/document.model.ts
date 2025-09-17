export interface Document {
  id: string;
  title: string;
  status: 'processing' | 'indexed' | 'error';
  created_at: string;
  file_path: string;
  size: number;
  source?: string;
  full_content?: string;
}

export interface DocumentListResponse {
  documents: Document[];
  total: number;
}

export interface QueryRequest {
  query: string;
  model: string;
  max_results?: number;
  search_method?: string;
  include_sources?: boolean;
}

export interface QueryResponse {
  answer: string;
  sources: DocumentSource[];
  model_used: string;
  processing_time: number;
}

export interface DocumentSource {
  title: string;
  content: string;
  score: number;
  full_content: string;
}

export interface SystemStatus {
  backend: boolean;
  litellm: boolean;
  elasticsearch: boolean;
  database: boolean;
  langchain: boolean;
  langgraph: boolean;
  internetSearch: boolean;
  dropbox: boolean;
  mongodb: boolean;
}
