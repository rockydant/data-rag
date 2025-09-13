import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { interval, Subscription } from 'rxjs';
import { ApiService } from '../../services/api.service';
import { SystemStatus } from '../../models/document.model';

@Component({
  selector: 'app-system-status',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="card">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-lg font-semibold text-gray-900">System Status</h2>
        <div class="flex items-center space-x-2">
          <div [ngClass]="getOverallStatusClass()"></div>
          <span class="text-sm font-medium" [ngClass]="getOverallStatusTextClass()">
            {{ getOverallStatus() }}
          </span>
        </div>
      </div>

      <div class="space-y-3">
        <!-- Backend API -->
        <div class="flex items-center justify-between py-2">
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01"></path>
              </svg>
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">Backend API</p>
              <p class="text-xs text-gray-500">FastAPI Service</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <div [ngClass]="getStatusClass(systemStatus?.backend)"></div>
            <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.backend)">
              {{ systemStatus?.backend ? 'Online' : 'Offline' }}
            </span>
          </div>
        </div>

        <!-- LiteLLM -->
        <div class="flex items-center justify-between py-2">
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-purple-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"></path>
              </svg>
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">LiteLLM</p>
              <p class="text-xs text-gray-500">AI Gateway</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <div [ngClass]="getStatusClass(systemStatus?.litellm)"></div>
            <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.litellm)">
              {{ systemStatus?.litellm ? 'Online' : 'Offline' }}
            </span>
          </div>
        </div>

        <!-- Elasticsearch -->
        <div class="flex items-center justify-between py-2">
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">Elasticsearch</p>
              <p class="text-xs text-gray-500">Search Engine</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <div [ngClass]="getStatusClass(systemStatus?.elasticsearch)"></div>
            <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.elasticsearch)">
              {{ systemStatus?.elasticsearch ? 'Online' : 'Offline' }}
            </span>
          </div>
        </div>

        <!-- Database -->
        <div class="flex items-center justify-between py-2">
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-orange-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4"></path>
              </svg>
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">Database</p>
              <p class="text-xs text-gray-500">PostgreSQL</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <div [ngClass]="getStatusClass(systemStatus?.database)"></div>
            <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.database)">
              {{ systemStatus?.database ? 'Online' : 'Offline' }}
            </span>
          </div>
        </div>

        <!-- LangChain -->
        <div class="flex items-center justify-between py-2">
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-indigo-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>
              </svg>
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">LangChain</p>
              <p class="text-xs text-gray-500">Semantic Search</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <div [ngClass]="getStatusClass(systemStatus?.langchain)"></div>
            <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.langchain)">
              {{ systemStatus?.langchain ? 'Online' : 'Offline' }}
            </span>
          </div>
        </div>

        <!-- LangGraph -->
        <div class="flex items-center justify-between py-2">
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-purple-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
              </svg>
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">LangGraph</p>
              <p class="text-xs text-gray-500">Advanced Workflows</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <div [ngClass]="getStatusClass(systemStatus?.langgraph)"></div>
            <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.langgraph)">
              {{ systemStatus?.langgraph ? 'Online' : 'Offline' }}
            </span>
          </div>
        </div>

      <!-- Internet Search -->
      <div class="flex items-center justify-between py-2">
        <div class="flex items-center space-x-3">
          <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
            <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9v-9m0-9v9"></path>
            </svg>
          </div>
          <div>
            <p class="text-sm font-medium text-gray-900">Internet Search</p>
            <p class="text-xs text-gray-500">Web Search & Hybrid</p>
          </div>
        </div>
        <div class="flex items-center space-x-2">
          <div [ngClass]="getStatusClass(systemStatus?.internetSearch)"></div>
          <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.internetSearch)">
            {{ systemStatus?.internetSearch ? 'Online' : 'Offline' }}
          </span>
        </div>
      </div>

      <!-- Dropbox -->
      <div class="flex items-center justify-between py-2">
        <div class="flex items-center space-x-3">
          <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
            <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M9 19l3 3m0 0l3-3m-3 3V10"></path>
            </svg>
          </div>
          <div>
            <p class="text-sm font-medium text-gray-900">Dropbox</p>
            <p class="text-xs text-gray-500">Cloud File Sync</p>
          </div>
        </div>
        <div class="flex items-center space-x-2">
          <div [ngClass]="getStatusClass(systemStatus?.dropbox)"></div>
          <span class="text-sm" [ngClass]="getStatusTextClass(systemStatus?.dropbox)">
            {{ systemStatus?.dropbox ? 'Connected' : 'Disconnected' }}
          </span>
        </div>
      </div>
      </div>

      <!-- Last Updated -->
      <div class="mt-4 pt-4 border-t border-gray-200">
        <p class="text-xs text-gray-500 text-center">
          Last updated: {{ lastUpdated | date:'short' }}
        </p>
      </div>

      <!-- Error Message -->
      <div *ngIf="errorMessage" class="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
        <div class="flex">
          <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div class="ml-3">
            <p class="text-sm text-red-700">{{ errorMessage }}</p>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: []
})
export class SystemStatusComponent implements OnInit, OnDestroy {
  systemStatus: SystemStatus | null = null;
  lastUpdated: Date = new Date();
  errorMessage = '';
  private statusSubscription: Subscription | null = null;

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    this.checkSystemStatus();
    
    // Check status every 30 seconds
    this.statusSubscription = interval(30000).subscribe(() => {
      this.checkSystemStatus();
    });
  }

  ngOnDestroy(): void {
    if (this.statusSubscription) {
      this.statusSubscription.unsubscribe();
    }
  }

  checkSystemStatus(): void {
    this.apiService.getSystemStatus().subscribe({
      next: (status) => {
        console.log('Received status:', status);
        this.systemStatus = status;
        this.lastUpdated = new Date();
        this.errorMessage = '';
      },
      error: (error) => {
        this.errorMessage = 'Unable to check system status';
        console.error('System status error:', error);
      }
    });
  }

  getStatusClass(isOnline: boolean | undefined): string {
    if (isOnline === undefined) {
      return 'w-2 h-2 bg-gray-400 rounded-full';
    }
    return isOnline 
      ? 'w-2 h-2 bg-green-400 rounded-full animate-pulse' 
      : 'w-2 h-2 bg-red-400 rounded-full';
  }

  getStatusTextClass(isOnline: boolean | undefined): string {
    if (isOnline === undefined) {
      return 'text-gray-500';
    }
    return isOnline ? 'text-green-600' : 'text-red-600';
  }

  getOverallStatus(): string {
    if (!this.systemStatus) return 'Checking...';
    
    const allOnline = Object.values(this.systemStatus).every(status => status === true);
    return allOnline ? 'All Systems Online' : 'Some Systems Offline';
  }

  getOverallStatusClass(): string {
    if (!this.systemStatus) {
      return 'w-2 h-2 bg-gray-400 rounded-full';
    }
    
    const allOnline = Object.values(this.systemStatus).every(status => status === true);
    return allOnline 
      ? 'w-2 h-2 bg-green-400 rounded-full animate-pulse' 
      : 'w-2 h-2 bg-yellow-400 rounded-full';
  }

  getOverallStatusTextClass(): string {
    if (!this.systemStatus) {
      return 'text-gray-500';
    }
    
    const allOnline = Object.values(this.systemStatus).every(status => status === true);
    return allOnline ? 'text-green-600' : 'text-yellow-600';
  }
}
