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
    <div class="p-8 h-full flex flex-col">
      <!-- Header -->
      <div class="flex items-center justify-between mb-8">
        <div class="flex items-center space-x-4">
          <div class="p-3 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl">
            <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div>
            <h2 class="text-2xl font-bold text-gray-900">Ask a Question</h2>
            <p class="text-sm text-gray-600">Get intelligent answers from your documents</p>
          </div>
        </div>
        <div class="flex items-center space-x-2 px-4 py-2 bg-green-50 rounded-full border border-green-200">
          <div class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
          <span class="text-sm font-medium text-green-700">AI Ready</span>
        </div>
      </div>
      
      <form (ngSubmit)="onSubmit()" class="space-y-6 flex-1 flex flex-col">
        <!-- Model Selection -->
        <div class="space-y-3">
          <label class="block text-sm font-semibold text-gray-700">
            AI Model
          </label>
          <select 
            [(ngModel)]="queryRequest.model" 
            name="model"
            class="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 bg-white text-gray-900"
            [disabled]="isLoading">
            <option value="llama3.1:8b">llama3.1:8b (Recommended)</option>
            <option value="llama3:8b">llama3:8b</option>
            <option value="llama3.1:70b">llama3.1:70b (High Quality)</option>
            <option value="codellama:7b">codellama:7b (Code Focused)</option>
          </select>
        </div>

        <!-- Query Input -->
        <div class="space-y-3 flex-1 flex flex-col">
          <label class="block text-sm font-semibold text-gray-700">
            Your Question
          </label>
          <textarea
            [(ngModel)]="queryRequest.query"
            name="query"
            class="w-full flex-1 px-4 py-4 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 resize-none bg-white text-gray-900 placeholder-gray-500 min-h-[120px]"
            placeholder="Ask anything about your documents..."
            [disabled]="isLoading"
            required>
          </textarea>
        </div>

        <!-- Submit Button -->
        <div class="flex justify-end pt-2">
          <button
            type="submit"
            [disabled]="!queryRequest.query.trim() || isLoading"
            class="px-8 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg hover:shadow-xl flex items-center space-x-3">
            <svg *ngIf="isLoading" class="animate-spin h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <svg *ngIf="!isLoading" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
            </svg>
            <span class="font-semibold">{{ isLoading ? 'Processing...' : 'Ask Question' }}</span>
          </button>
        </div>
      </form>

      <!-- Answer Section -->
      <div *ngIf="queryResponse" class="mt-8 pt-8 border-t border-gray-200">
        <div class="flex items-center justify-between mb-6">
          <div class="flex items-center space-x-3">
            <div class="p-2 bg-green-50 rounded-lg">
              <svg class="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
              </svg>
            </div>
            <h3 class="text-xl font-bold text-gray-900">Answer</h3>
          </div>
          <div class="flex items-center space-x-6 text-sm">
            <div class="flex items-center space-x-2 px-3 py-1.5 bg-blue-50 rounded-lg">
              <span class="font-medium text-blue-700">Model: {{ queryResponse.model_used }}</span>
            </div>
            <div class="flex items-center space-x-2 px-3 py-1.5 bg-gray-50 rounded-lg">
              <span class="font-medium text-gray-700">Time: {{ queryResponse.processing_time | number:'1.2-2' }}s</span>
            </div>
          </div>
        </div>
        
        <div class="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-2xl p-6 border border-blue-100">
          <p class="text-gray-800 leading-relaxed whitespace-pre-wrap text-lg">{{ queryResponse.answer }}</p>
        </div>

        <!-- Sources -->
        <div *ngIf="queryResponse.sources && queryResponse.sources.length > 0" class="mt-8">
          <div class="flex items-center space-x-3 mb-4">
            <div class="p-2 bg-gray-50 rounded-lg">
              <svg class="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
              </svg>
            </div>
            <h4 class="text-lg font-bold text-gray-900">Sources</h4>
            <span class="px-2 py-1 bg-gray-100 text-gray-600 rounded-full text-sm font-medium">{{ queryResponse.sources.length }} documents</span>
          </div>
          <div class="grid gap-4">
            <div 
              *ngFor="let source of queryResponse.sources; let i = index"
              class="bg-white border border-gray-200 rounded-xl p-5 hover:shadow-md transition-all duration-200 hover:border-blue-200">
              <div class="flex items-start justify-between">
                <div class="flex-1">
                  <h5 class="text-base font-semibold text-gray-900 mb-2">{{ source.title }}</h5>
                  <div class="flex items-center space-x-4 mb-3">
                    <span class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      {{ (source.score * 100) | number:'1.0-0' }}% relevance
                    </span>
                  </div>
                  <p class="text-sm text-gray-600 leading-relaxed line-clamp-3">{{ source.content }}</p>
                </div>
                <div class="ml-4 flex-shrink-0">
                  <span class="inline-flex items-center justify-center w-8 h-8 rounded-full text-sm font-bold bg-blue-100 text-blue-800">
                    {{ i + 1 }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Error Message -->
      <div *ngIf="errorMessage" class="mt-8 p-6 bg-red-50 border border-red-200 rounded-2xl">
        <div class="flex items-start space-x-4">
          <div class="flex-shrink-0">
            <div class="p-2 bg-red-100 rounded-lg">
              <svg class="h-6 w-6 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
              </svg>
            </div>
          </div>
          <div class="flex-1">
            <h3 class="text-lg font-semibold text-red-800 mb-2">Error</h3>
            <p class="text-red-700 leading-relaxed">{{ errorMessage }}</p>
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
