import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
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
          langchain: response.services?.langchain === 'healthy'
        };
        console.log('Mapped status:', status);
        return status;
      }),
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
}
