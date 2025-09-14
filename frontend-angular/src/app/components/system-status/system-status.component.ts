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
    <div class="flex items-center justify-between">
      <!-- Left side - Overall status -->
      <div class="flex items-center space-x-3">
        <div class="flex items-center space-x-2">
          <div [ngClass]="getOverallStatusClass()" class="w-2 h-2 rounded-full"></div>
          <span class="text-sm font-semibold text-gray-700">System Status:</span>
          <span class="text-sm font-medium" [ngClass]="getOverallStatusTextClass()">
            {{ getOverallStatus() }}
          </span>
        </div>
      </div>

      <!-- Right side - Service indicators -->
      <div class="flex items-center space-x-6">
        <!-- Backend API -->
        <div class="flex items-center space-x-2" title="Backend API - FastAPI Service">
          <div [ngClass]="getStatusClass(systemStatus?.backend)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">API</span>
        </div>

        <!-- LiteLLM -->
        <div class="flex items-center space-x-2" title="LiteLLM - AI Gateway">
          <div [ngClass]="getStatusClass(systemStatus?.litellm)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">AI</span>
        </div>

        <!-- Elasticsearch -->
        <div class="flex items-center space-x-2" title="Elasticsearch - Search Engine">
          <div [ngClass]="getStatusClass(systemStatus?.elasticsearch)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">Search</span>
        </div>

        <!-- Database -->
        <div class="flex items-center space-x-2" title="Database - PostgreSQL">
          <div [ngClass]="getStatusClass(systemStatus?.database)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">DB</span>
        </div>

        <!-- LangChain -->
        <div class="flex items-center space-x-2" title="LangChain - Semantic Search">
          <div [ngClass]="getStatusClass(systemStatus?.langchain)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">LangChain</span>
        </div>

        <!-- LangGraph -->
        <div class="flex items-center space-x-2" title="LangGraph - Advanced Workflows">
          <div [ngClass]="getStatusClass(systemStatus?.langgraph)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">LangGraph</span>
        </div>

        <!-- Internet Search -->
        <div class="flex items-center space-x-2" title="Internet Search - Web Search & Hybrid">
          <div [ngClass]="getStatusClass(systemStatus?.internetSearch)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">Web</span>
        </div>

        <!-- MongoDB -->
        <div class="flex items-center space-x-2" title="MongoDB - Document Database">
          <div [ngClass]="getStatusClass(systemStatus?.mongodb)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">MongoDB</span>
        </div>

        <!-- Dropbox -->
        <div class="flex items-center space-x-2" title="Dropbox - Cloud File Sync">
          <div [ngClass]="getStatusClass(systemStatus?.dropbox)" class="w-2 h-2 rounded-full"></div>
          <span class="text-xs font-medium text-gray-600">Dropbox</span>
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
        this.systemStatus = status;
        this.lastUpdated = new Date();
        this.errorMessage = '';
      },
      error: (error) => {
        console.error('Error checking system status:', error);
        this.errorMessage = 'Failed to check system status';
      }
    });
  }

  getOverallStatus(): string {
    if (!this.systemStatus) return 'Checking...';
    
    const services = [
      this.systemStatus.backend,
      this.systemStatus.litellm,
      this.systemStatus.elasticsearch,
      this.systemStatus.database,
      this.systemStatus.langchain,
      this.systemStatus.langgraph,
      this.systemStatus.internetSearch,
      this.systemStatus.dropbox,
      this.systemStatus.mongodb
    ];
    
    const onlineCount = services.filter(status => status).length;
    const totalCount = services.length;
    
    if (onlineCount === totalCount) return 'All Systems Online';
    if (onlineCount > totalCount / 2) return 'Mostly Online';
    if (onlineCount > 0) return 'Some Systems Offline';
    return 'All Systems Offline';
  }

  getOverallStatusClass(): string {
    if (!this.systemStatus) return 'bg-yellow-400';
    
    const services = [
      this.systemStatus.backend,
      this.systemStatus.litellm,
      this.systemStatus.elasticsearch,
      this.systemStatus.database,
      this.systemStatus.langchain,
      this.systemStatus.langgraph,
      this.systemStatus.internetSearch,
      this.systemStatus.dropbox
    ];
    
    const onlineCount = services.filter(status => status).length;
    const totalCount = services.length;
    
    if (onlineCount === totalCount) return 'bg-green-500';
    if (onlineCount > totalCount / 2) return 'bg-yellow-500';
    return 'bg-red-500';
  }

  getOverallStatusTextClass(): string {
    if (!this.systemStatus) return 'text-yellow-600';
    
    const services = [
      this.systemStatus.backend,
      this.systemStatus.litellm,
      this.systemStatus.elasticsearch,
      this.systemStatus.database,
      this.systemStatus.langchain,
      this.systemStatus.langgraph,
      this.systemStatus.internetSearch,
      this.systemStatus.dropbox
    ];
    
    const onlineCount = services.filter(status => status).length;
    const totalCount = services.length;
    
    if (onlineCount === totalCount) return 'text-green-600';
    if (onlineCount > totalCount / 2) return 'text-yellow-600';
    return 'text-red-600';
  }

  getStatusClass(status: boolean | undefined): string {
    if (status === undefined) return 'bg-gray-400';
    return status ? 'bg-green-500' : 'bg-red-500';
  }

  getStatusTextClass(status: boolean | undefined): string {
    if (status === undefined) return 'text-gray-500';
    return status ? 'text-green-600' : 'text-red-600';
  }
}