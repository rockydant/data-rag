import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable, Subject } from 'rxjs';
import { HubConnection, HubConnectionBuilder, LogLevel } from '@microsoft/signalr';

export interface ProgressUpdate {
  type: 'progress_update' | 'batch_progress' | 'file_progress' | 'completion' | 'error' | 'connection_established';
  timestamp: string;
  operation_type?: string;
  overall_progress?: number;
  processed_items?: number;
  total_items?: number;
  current_batch?: number;
  total_batches?: number;
  batch_progress?: number;
  status_message?: string;
  file_name?: string;
  file_status?: string;
  file_progress?: number;
  success?: boolean;
  final_message?: string;
  total_errors?: number;
  errors?: any[];
  error?: any;
  elapsed_time?: number;
  session_id?: string;
  message?: string;
}

@Injectable({
  providedIn: 'root'
})
export class WebSocketService {
  private connection: HubConnection | null = null;
  private sessionId: string = '';
  private isConnected: boolean = false;
  
  // Progress tracking subjects
  private progressSubject = new BehaviorSubject<ProgressUpdate | null>(null);
  private connectionStatusSubject = new BehaviorSubject<boolean>(false);
  private errorSubject = new Subject<string>();
  
  // Public observables
  public progress$ = this.progressSubject.asObservable();
  public connectionStatus$ = this.connectionStatusSubject.asObservable();
  public error$ = this.errorSubject.asObservable();

  constructor() {
    this.generateSessionId();
  }

  private generateSessionId(): void {
    // Generate a unique session ID
    this.sessionId = 'session_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now();
  }

  async connect(): Promise<boolean> {
    try {
      // For now, we'll use a simple WebSocket connection since we're using FastAPI WebSockets
      // In a real SignalR implementation, you would use HubConnectionBuilder
      const wsUrl = `ws://localhost:8081/ws/progress/${this.sessionId}`;
      
      // Create a simple WebSocket connection
      const ws = new WebSocket(wsUrl);
      
      ws.onopen = () => {
        console.log('WebSocket connected');
        this.isConnected = true;
        this.connectionStatusSubject.next(true);
        
        // Send initial connection message
        this.sendMessage({
          type: 'ping',
          timestamp: new Date().toISOString()
        });
      };

      ws.onmessage = (event) => {
        try {
          const data: ProgressUpdate = JSON.parse(event.data);
          console.log('WebSocket message received:', data);
          this.progressSubject.next(data);
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
        this.isConnected = false;
        this.connectionStatusSubject.next(false);
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        this.errorSubject.next('WebSocket connection error');
        this.isConnected = false;
        this.connectionStatusSubject.next(false);
      };

      // Store the WebSocket connection
      (this as any).ws = ws;
      
      return true;
    } catch (error) {
      console.error('Failed to connect to WebSocket:', error);
      this.errorSubject.next('Failed to connect to WebSocket');
      return false;
    }
  }

  async disconnect(): Promise<void> {
    if ((this as any).ws) {
      (this as any).ws.close();
      (this as any).ws = null;
    }
    this.isConnected = false;
    this.connectionStatusSubject.next(false);
  }

  private sendMessage(message: any): void {
    if ((this as any).ws && this.isConnected) {
      (this as any).ws.send(JSON.stringify(message));
    }
  }

  getSessionId(): string {
    return this.sessionId;
  }

  getConnectionStatus(): boolean {
    return this.isConnected;
  }

  // Method to start a new indexing operation
  startIndexingOperation(operationData: any): void {
    this.sendMessage({
      type: 'start_operation',
      operation_data: operationData,
      timestamp: new Date().toISOString()
    });
  }

  // Method to ping the server
  ping(): void {
    this.sendMessage({
      type: 'ping',
      timestamp: new Date().toISOString()
    });
  }

  // Method to get current status
  getStatus(): void {
    this.sendMessage({
      type: 'get_status',
      timestamp: new Date().toISOString()
    });
  }
}
