import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { QueryRequest, QueryResponse } from '../../models/document.model';

@Component({
  selector: 'app-query-interface',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="card">
      <div class="flex items-center justify-between mb-6">
        <h2 class="text-xl font-semibold text-gray-900">Ask a Question</h2>
        <div class="flex items-center space-x-2 text-sm text-gray-500">
          <div class="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
          <span>AI Ready</span>
        </div>
      </div>
      
      <form (ngSubmit)="onSubmit()" class="space-y-4">
        <!-- Model Selection -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">
            AI Model
          </label>
          <select 
            [(ngModel)]="queryRequest.model" 
            name="model"
            class="select-field"
            [disabled]="isLoading">
            <option value="llama3.1:8b">llama3.1:8b (Recommended)</option>
            <option value="llama3:8b">llama3:8b</option>
            <option value="llama3.1:70b">llama3.1:70b (High Quality)</option>
            <option value="codellama:7b">codellama:7b (Code Focused)</option>
          </select>
        </div>

        <!-- Query Input -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">
            Your Question
          </label>
          <textarea
            [(ngModel)]="queryRequest.query"
            name="query"
            rows="3"
            class="input-field resize-none"
            placeholder="Ask anything about your documents..."
            [disabled]="isLoading"
            required>
          </textarea>
        </div>

        <!-- Submit Button -->
        <div class="flex justify-end">
          <button
            type="submit"
            [disabled]="!queryRequest.query.trim() || isLoading"
            class="btn-primary flex items-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed">
            <svg *ngIf="isLoading" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <svg *ngIf="!isLoading" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
            </svg>
            <span>{{ isLoading ? 'Processing...' : 'Ask Question' }}</span>
          </button>
        </div>
      </form>

      <!-- Answer Section -->
      <div *ngIf="queryResponse" class="mt-8 pt-6 border-t border-gray-200">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-medium text-gray-900">Answer</h3>
          <div class="flex items-center space-x-4 text-sm text-gray-500">
            <span>Model: {{ queryResponse.model_used }}</span>
            <span>Time: {{ queryResponse.processing_time | number:'1.2-2' }}s</span>
          </div>
        </div>
        
        <div class="prose prose-sm max-w-none">
          <div class="bg-gray-50 rounded-lg p-4 border-l-4 border-primary-500">
            <p class="text-gray-800 leading-relaxed whitespace-pre-wrap">{{ queryResponse.answer }}</p>
          </div>
        </div>

        <!-- Sources -->
        <div *ngIf="queryResponse.sources && queryResponse.sources.length > 0" class="mt-6">
          <h4 class="text-sm font-medium text-gray-700 mb-3">Sources:</h4>
          <div class="space-y-2">
            <div 
              *ngFor="let source of queryResponse.sources; let i = index"
              class="bg-white border border-gray-200 rounded-lg p-3 hover:shadow-sm transition-shadow duration-200">
              <div class="flex items-start justify-between">
                <div class="flex-1">
                  <h5 class="text-sm font-medium text-gray-900">{{ source.title }}</h5>
                  <p class="text-xs text-gray-500 mt-1">Relevance: {{ (source.score * 100) | number:'1.0-0' }}%</p>
                  <p class="text-sm text-gray-600 mt-2 line-clamp-2">{{ source.content }}</p>
                </div>
                <div class="ml-3 flex-shrink-0">
                  <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-primary-100 text-primary-800">
                    {{ i + 1 }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Error Message -->
      <div *ngIf="errorMessage" class="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg">
        <div class="flex">
          <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div class="ml-3">
            <h3 class="text-sm font-medium text-red-800">Error</h3>
            <p class="text-sm text-red-700 mt-1">{{ errorMessage }}</p>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: []
})
export class QueryInterfaceComponent implements OnInit {
  queryRequest: QueryRequest = {
    query: '',
    model: 'llama3.1:8b',
    max_results: 5
  };

  queryResponse: QueryResponse | null = null;
  isLoading = false;
  errorMessage = '';

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    // Initialize component
  }

  onSubmit(): void {
    if (!this.queryRequest.query.trim()) {
      return;
    }

    this.isLoading = true;
    this.errorMessage = '';
    this.queryResponse = null;

    this.apiService.queryDocuments(this.queryRequest).subscribe({
      next: (response) => {
        this.queryResponse = response;
        this.isLoading = false;
      },
      error: (error) => {
        this.errorMessage = error.message || 'An error occurred while processing your query.';
        this.isLoading = false;
        console.error('Query error:', error);
      }
    });
  }
}
