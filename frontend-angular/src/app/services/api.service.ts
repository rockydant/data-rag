import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { Document, DocumentListResponse, QueryRequest, QueryResponse, SystemStatus } from '../models/document.model';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private readonly baseUrl = 'http://localhost:8081';

  constructor(private http: HttpClient) {}

  // Health check
  getHealth(): Observable<any> {
    return this.http.get(`${this.baseUrl}/health`).pipe(
      catchError(this.handleError)
    );
  }

  // Document management
  getDocuments(): Observable<DocumentListResponse> {
    return this.http.get<DocumentListResponse>(`${this.baseUrl}/api/documents`).pipe(
      catchError(this.handleError)
    );
  }

  uploadDocument(file: File): Observable<any> {
    const formData = new FormData();
    formData.append('file', file);
    
    return this.http.post(`${this.baseUrl}/api/documents/upload`, formData).pipe(
      catchError(this.handleError)
    );
  }

  deleteDocument(documentId: string): Observable<any> {
    return this.http.delete(`${this.baseUrl}/api/documents/${documentId}`).pipe(
      catchError(this.handleError)
    );
  }

  // Query functionality
  queryDocuments(request: QueryRequest): Observable<QueryResponse> {
    return this.http.post<QueryResponse>(`${this.baseUrl}/api/query`, request).pipe(
      catchError(this.handleError)
    );
  }

  // System status
  getSystemStatus(): Observable<SystemStatus> {
    return this.http.get<any>(`${this.baseUrl}/health`).pipe(
      map(response => {
        console.log('Health response:', response);
        const status = {
          backend: response.status === 'healthy',
          litellm: response.services?.llm === 'healthy',
          elasticsearch: response.services?.elasticsearch === 'healthy',
          database: response.services?.database === 'healthy',
          langchain: response.services?.langchain === 'healthy',
          langgraph: response.services?.langgraph === 'healthy',
          internetSearch: response.services?.internet_search === 'healthy',
          dropbox: response.services?.dropbox === 'healthy',
          mongodb: response.services?.mongodb === 'healthy'
        };
        console.log('Mapped status:', status);
        return status;
      }),
      catchError(this.handleError)
    );
  }

  // System cleanup
  performSystemCleanup(): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/system/cleanup`, {}).pipe(
      catchError(this.handleError)
    );
  }

  // Search and cache cleanup
  performSearchCacheCleanup(): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/system/cleanup-search-cache`, {}).pipe(
      catchError(this.handleError)
    );
  }

  // Progress tracking
  getProgress(sessionId: string): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/progress/${sessionId}`).pipe(
      catchError(this.handleError)
    );
  }

  // Available models
  getModels(): Observable<string[]> {
    return this.http.get<{models: string[]}>(`${this.baseUrl}/api/models`).pipe(
      map(response => response.models),
      catchError(this.handleError)
    );
  }

  // Internet Search endpoints
  searchInternet(query: string, numResults: number = 10, searchEngine: string = 'duckduckgo'): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/internet/search`, {
      query,
      num_results: numResults,
      search_engine: searchEngine
    }).pipe(
      catchError(this.handleError)
    );
  }

  extractWebContent(url: string): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/internet/extract`, { url }).pipe(
      catchError(this.handleError)
    );
  }

  hybridInternetSearch(query: string, numWebResults: number = 5, numLocalResults: number = 5, 
                      localWeight: number = 0.7, webWeight: number = 0.3, searchEngine: string = 'duckduckgo'): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/internet/hybrid`, {
      query,
      num_web_results: numWebResults,
      num_local_results: numLocalResults,
      local_weight: localWeight,
      web_weight: webWeight,
      search_engine: searchEngine
    }).pipe(
      catchError(this.handleError)
    );
  }

  getSearchSuggestions(query: string): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/internet/suggestions`, {
      params: { query }
    }).pipe(
      catchError(this.handleError)
    );
  }

  getInternetSearchStatus(): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/internet/status`).pipe(
      catchError(this.handleError)
    );
  }

  // Dropbox endpoints
  getDropboxAuthUrl(): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/dropbox/auth-url`).pipe(
      catchError(this.handleError)
    );
  }

  getDropboxStatus(): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/dropbox/status`).pipe(
      catchError(this.handleError)
    );
  }

  getDropboxConfig(): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/dropbox/config`).pipe(
      catchError(this.handleError)
    );
  }

  saveDropboxConfig(config: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/dropbox/config`, config).pipe(
      catchError(this.handleError)
    );
  }

  deleteDropboxConfig(): Observable<any> {
    return this.http.delete(`${this.baseUrl}/api/dropbox/config`).pipe(
      catchError(this.handleError)
    );
  }

  listDropboxFiles(path: string = '', recursive: boolean = true): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/dropbox/list-files`, {
      path,
      recursive
    }).pipe(
      catchError(this.handleError)
    );
  }

  downloadDropboxFile(filePath: string): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/dropbox/download-file`, {
      file_path: filePath
    }).pipe(
      catchError(this.handleError)
    );
  }

  scanAndIndexDropboxFiles(path: string = '', maxFiles: number = 100): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/dropbox/scan-and-index`, {
      path,
      max_files: maxFiles
    }).pipe(
      catchError(this.handleError)
    );
  }

  indexDropboxFilesToElasticsearch(path: string = '', maxFiles: number = 100, batchSize: number = 10, fileTypes: string[] = ['pdf', 'docx', 'txt', 'md', 'html', 'csv', 'json', 'xml'], sessionId: string = ''): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/dropbox/index-to-elasticsearch`, {
      path,
      max_files: maxFiles,
      batch_size: batchSize,
      file_types: fileTypes,
      session_id: sessionId
    }).pipe(
      catchError(this.handleError)
    );
  }

  indexDropboxBatch(filePaths: string[], batchId: number, sessionId?: string): Observable<any> {
    return this.http.post(`${this.baseUrl}/api/dropbox/index-batch`, {
      file_paths: filePaths,
      batch_id: batchId,
      session_id: sessionId
    }).pipe(
      catchError(this.handleError)
    );
  }


  // Document indexing visibility methods
  getIndexedDocuments(source?: string, fileType?: string, limit: number = 100, offset: number = 0): Observable<any> {
    let params = new HttpParams()
      .set('limit', limit.toString())
      .set('offset', offset.toString());
    
    if (source) {
      params = params.set('source', source);
    }
    if (fileType) {
      params = params.set('file_type', fileType);
    }
    
    return this.http.get(`${this.baseUrl}/api/documents/indexed`, { params }).pipe(
      catchError(this.handleError)
    );
  }

  getDocumentDetails(documentId: string): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/documents/${documentId}`).pipe(
      catchError(this.handleError)
    );
  }

  deleteIndexedDocument(documentId: string): Observable<any> {
    return this.http.delete(`${this.baseUrl}/api/documents/${documentId}`).pipe(
      catchError(this.handleError)
    );
  }

  getIndexingStatistics(): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/documents/stats`).pipe(
      catchError(this.handleError)
    );
  }

  private handleError(error: HttpErrorResponse): Observable<never> {
    let errorMessage = 'An unknown error occurred';
    
    if (error.error instanceof ErrorEvent) {
      // Client-side error
      errorMessage = `Error: ${error.error.message}`;
    } else {
      // Server-side error
      errorMessage = `Error Code: ${error.status}\nMessage: ${error.message}`;
      if (error.error && error.error.error) {
        errorMessage = error.error.error;
      }
    }
    
    console.error('API Error:', errorMessage);
    return throwError(() => new Error(errorMessage));
  }

  // LangGraph Workflow Methods
  getLangGraphStatus() {
    return this.http.get<any>(`${this.baseUrl}/api/langgraph/status`);
  }

  getLangGraphWorkflows() {
    return this.http.get<any>(`${this.baseUrl}/api/langgraph/workflows`);
  }

  executeLangGraphWorkflow(request: any) {
    return this.http.post<any>(`${this.baseUrl}/api/langgraph/workflow/execute`, request);
  }

  getWorkflowStatus(threadId: string) {
    return this.http.get<any>(`${this.baseUrl}/api/langgraph/workflow/status/${threadId}`);
  }

  addWorkflowFeedback(threadId: string, feedback: string) {
    return this.http.post<any>(`${this.baseUrl}/api/langgraph/workflow/feedback/${threadId}`, { feedback });
  }

  // MongoDB Integration Methods
  testMongoDBConnection(connectionString: string): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/api/mongodb/test-connection`, {
      connection_string: connectionString
    }).pipe(
      catchError(this.handleError)
    );
  }

  configureMongoDB(connectionString: string): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/api/mongodb/configure`, {
      connection_string: connectionString
    }).pipe(
      catchError(this.handleError)
    );
  }

  getMongoDBConfig(): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/api/mongodb/config`).pipe(
      catchError(this.handleError)
    );
  }

  connectMongoDB(): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/api/mongodb/connect`, {}).pipe(
      catchError(this.handleError)
    );
  }

  getMongoDBCollections(): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/api/mongodb/collections`).pipe(
      catchError(this.handleError)
    );
  }

  getMongoDBSampleDocuments(collectionName: string, limit: number = 5): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/api/mongodb/collections/${collectionName}/sample?limit=${limit}`).pipe(
      catchError(this.handleError)
    );
  }

  indexMongoDBCollection(request: any): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/api/mongodb/index-collection`, request).pipe(
      catchError(this.handleError)
    );
  }

  deleteMongoDBConfig(): Observable<any> {
    return this.http.delete<any>(`${this.baseUrl}/api/mongodb/config`).pipe(
      catchError(this.handleError)
    );
  }

  getMongoDBDatabases(): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/api/mongodb/databases`).pipe(
      catchError(this.handleError)
    );
  }

  switchMongoDBDatabase(databaseName: string): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/api/mongodb/switch-database`, {
      database_name: databaseName
    }).pipe(
      catchError(this.handleError)
    );
  }

  getMongoDBCollectionsIndexingStatus(): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/api/mongodb/collections/indexing-status`).pipe(
      catchError(this.handleError)
    );
  }

  // MongoDB Configuration Methods
  getMongoDBConfiguration(): Observable<any> {
    return this.http.get<any>(`${this.baseUrl}/api/mongodb/indexing-config`).pipe(
      catchError(this.handleError)
    );
  }

  setMongoDBConfiguration(config: any): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/api/mongodb/indexing-config`, { config }).pipe(
      catchError(this.handleError)
    );
  }

  deleteMongoDBConfiguration(): Observable<any> {
    return this.http.delete<any>(`${this.baseUrl}/api/mongodb/indexing-config`).pipe(
      catchError(this.handleError)
    );
  }
}
