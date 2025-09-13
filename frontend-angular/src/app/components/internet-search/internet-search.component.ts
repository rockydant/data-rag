import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';

interface SearchResult {
  title: string;
  url: string;
  snippet: string;
  source: string;
  timestamp: string;
  source_type?: 'local' | 'web';
}

interface HybridSearchResponse {
  query: string;
  total_results: number;
  local_results_count: number;
  web_results_count: number;
  results: SearchResult[];
  search_metadata: {
    local_weight: number;
    web_weight: number;
    timestamp: string;
    search_type: string;
  };
  processing_time: number;
}

@Component({
  selector: 'app-internet-search',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="bg-white rounded-2xl shadow-lg border border-gray-100 p-8">
      <!-- Header -->
      <div class="flex items-center justify-between mb-8">
        <div class="flex items-center space-x-3">
          <div class="p-2 bg-blue-50 rounded-xl">
            <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
            </svg>
          </div>
          <div>
            <h2 class="text-xl font-bold text-gray-900">Internet Search</h2>
            <p class="text-sm text-gray-500">Hybrid search across local documents and web</p>
          </div>
        </div>
        <div class="flex items-center space-x-2 px-3 py-1 bg-green-50 rounded-full">
          <div class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
          <span class="text-sm font-medium text-green-700">Active</span>
        </div>
      </div>

      <!-- Search Form -->
      <div class="mb-8">
        <div class="flex space-x-3 mb-6">
          <div class="flex-1 relative">
            <div class="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
              <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
            </div>
            <input
              type="text"
              [(ngModel)]="searchQuery"
              placeholder="Search local documents and the web..."
              class="w-full pl-12 pr-4 py-4 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 text-gray-900 placeholder-gray-500 bg-gray-50 focus:bg-white"
              (keyup.enter)="performSearch()"
            />
          </div>
          <button
            (click)="performSearch()"
            [disabled]="isSearching || !searchQuery.trim()"
            class="px-8 py-4 bg-gradient-to-r from-blue-600 to-blue-700 text-white rounded-xl hover:from-blue-700 hover:to-blue-800 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg hover:shadow-xl"
          >
            <span *ngIf="!isSearching" class="flex items-center space-x-2">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
              <span>Search</span>
            </span>
            <span *ngIf="isSearching" class="flex items-center space-x-2">
              <svg class="animate-spin h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <span>Searching...</span>
            </span>
          </button>
        </div>

        <!-- Search Options -->
        <div class="bg-gray-50 rounded-xl p-6">
          <h3 class="text-sm font-semibold text-gray-700 mb-4 uppercase tracking-wide">Search Configuration</h3>
          <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div class="space-y-3">
              <label class="block text-sm font-semibold text-gray-700">Local Weight</label>
              <select [(ngModel)]="localWeight" (ngModelChange)="onLocalWeightChange($event)" class="w-full px-4 py-3 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white transition-all duration-200">
                <option [value]="0.9">90% - Mostly Local</option>
                <option [value]="0.8">80% - Primarily Local</option>
                <option [value]="0.7">70% - Local Focused</option>
                <option [value]="0.6">60% - Balanced Local</option>
                <option [value]="0.5">50% - Equal Weight</option>
              </select>
            </div>
            <div class="space-y-3">
              <label class="block text-sm font-semibold text-gray-700">Web Weight</label>
              <select [(ngModel)]="webWeight" (ngModelChange)="onWebWeightChange($event)" class="w-full px-4 py-3 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white transition-all duration-200">
                <option [value]="0.1">10% - Minimal Web</option>
                <option [value]="0.2">20% - Light Web</option>
                <option [value]="0.3">30% - Moderate Web</option>
                <option [value]="0.4">40% - Strong Web</option>
                <option [value]="0.5">50% - Equal Weight</option>
              </select>
            </div>
            <div class="space-y-3">
              <label class="block text-sm font-semibold text-gray-700">Search Engine</label>
              <select [(ngModel)]="searchEngine" class="w-full px-4 py-3 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white transition-all duration-200">
                <option value="duckduckgo">DuckDuckGo - Privacy Focused</option>
                <option value="google">Google - Comprehensive</option>
                <option value="both">Both - Maximum Coverage</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      <!-- Search Results -->
      <div *ngIf="searchResults" class="space-y-4">
        <!-- Search Summary -->
        <div class="bg-gray-50 rounded-lg p-4">
          <div class="flex items-center justify-between mb-2">
            <h3 class="text-sm font-medium text-gray-900">Search Results for "{{ searchResults.query }}"</h3>
            <span class="text-xs text-gray-500">{{ searchResults.processing_time.toFixed(2) }}s</span>
          </div>
          <div class="flex items-center space-x-4 text-sm text-gray-600">
            <span>Total: {{ searchResults.total_results }} results</span>
            <span>Local: {{ searchResults.local_results_count }} documents</span>
            <span>Web: {{ searchResults.web_results_count }} pages</span>
          </div>
        </div>

        <!-- Results List -->
        <div *ngIf="searchResults.results.length > 0; else noResults" class="space-y-3">
          <div
            *ngFor="let result of searchResults.results; trackBy: trackByResult"
            class="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
          >
            <div class="flex items-start justify-between mb-2">
              <div class="flex-1">
                <h4 class="text-sm font-medium text-gray-900 mb-1 line-clamp-2">
                  {{ result.title }}
                </h4>
                <p class="text-xs text-gray-500 mb-2">
                  <a [href]="result.url" target="_blank" class="text-blue-600 hover:text-blue-700">
                    {{ result.url }}
                  </a>
                </p>
                <p class="text-sm text-gray-700 line-clamp-3">
                  {{ result.snippet }}
                </p>
              </div>
              <div class="ml-4 flex flex-col items-end space-y-1">
                <span
                  [ngClass]="{
                    'bg-blue-100 text-blue-800': result.source_type === 'local',
                    'bg-green-100 text-green-800': result.source_type === 'web'
                  }"
                  class="px-2 py-1 rounded-full text-xs font-medium"
                >
                  {{ result.source_type === 'local' ? 'Local' : 'Web' }}
                </span>
                <span class="text-xs text-gray-400">{{ result.source }}</span>
              </div>
            </div>
            
            <!-- Action Buttons -->
            <div class="flex items-center space-x-2 mt-3">
              <button
                (click)="extractContent(result.url)"
                [disabled]="isExtracting"
                class="px-3 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-gray-500 disabled:opacity-50"
              >
                Extract Content
              </button>
              <button
                (click)="openInNewTab(result.url)"
                class="px-3 py-1 text-xs bg-blue-100 text-blue-700 rounded hover:bg-blue-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                Open Link
              </button>
            </div>
          </div>
        </div>

        <ng-template #noResults>
          <div class="text-center py-8">
            <svg class="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
            </svg>
            <h3 class="mt-2 text-sm font-medium text-gray-900">No results found</h3>
            <p class="mt-1 text-sm text-gray-500">Try adjusting your search terms or weights.</p>
          </div>
        </ng-template>
      </div>

      <!-- Content Extraction Modal -->
      <div *ngIf="extractedContent" class="fixed inset-0 bg-gray-900 bg-opacity-75 flex items-center justify-center z-50 p-4">
        <div class="bg-white rounded-lg shadow-xl w-full max-w-4xl h-full max-h-[90vh] flex flex-col">
          <div class="flex items-center justify-between p-4 border-b border-gray-200">
            <h3 class="text-lg font-semibold text-gray-900">{{ extractedContent.title }}</h3>
            <button
              (click)="closeContentModal()"
              class="p-2 rounded-full text-gray-400 hover:bg-gray-100 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <svg class="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
              </svg>
            </button>
          </div>
          <div class="flex-grow overflow-y-auto p-6 bg-gray-50">
            <div class="prose max-w-none">
              <p class="text-sm text-gray-600 mb-4">
                <strong>URL:</strong> 
                <a [href]="extractedContent.url" target="_blank" class="text-blue-600 hover:text-blue-700">
                  {{ extractedContent.url }}
                </a>
              </p>
              <div *ngIf="extractedContent.authors && extractedContent.authors.length > 0" class="text-sm text-gray-600 mb-4">
                <strong>Authors:</strong> {{ extractedContent.authors.join(', ') }}
              </div>
              <div *ngIf="extractedContent.summary" class="text-sm text-gray-600 mb-4">
                <strong>Summary:</strong> {{ extractedContent.summary }}
              </div>
              <div class="text-sm text-gray-600 mb-4">
                <strong>Word Count:</strong> {{ extractedContent.word_count }}
              </div>
              <div class="bg-white p-4 rounded border">
                <pre class="whitespace-pre-wrap text-sm">{{ extractedContent.content }}</pre>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .line-clamp-2 {
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .line-clamp-3 {
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    
  `]
})
export class InternetSearchComponent implements OnInit {
  searchQuery: string = '';
  isSearching: boolean = false;
  isExtracting: boolean = false;
  searchResults: HybridSearchResponse | null = null;
  extractedContent: any = null;
  
  // Search options
  localWeight: number = 0.7;
  webWeight: number = 0.3;
  searchEngine: string = 'duckduckgo';

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    // Initialize component
  }

  performSearch(): void {
    if (!this.searchQuery.trim() || this.isSearching) return;

    this.isSearching = true;
    this.searchResults = null;

    this.apiService.hybridInternetSearch(
      this.searchQuery,
      5, // numWebResults
      5, // numLocalResults
      this.localWeight,
      this.webWeight,
      this.searchEngine
    ).subscribe({
      next: (response) => {
        this.searchResults = response;
        this.isSearching = false;
      },
      error: (error) => {
        console.error('Search error:', error);
        this.isSearching = false;
        // Handle error - could show a toast notification
      }
    });
  }

  extractContent(url: string): void {
    this.isExtracting = true;
    
    this.apiService.extractWebContent(url).subscribe({
      next: (content) => {
        this.extractedContent = content;
        this.isExtracting = false;
      },
      error: (error) => {
        console.error('Content extraction error:', error);
        this.isExtracting = false;
        // Handle error
      }
    });
  }

  closeContentModal(): void {
    this.extractedContent = null;
  }

  openInNewTab(url: string): void {
    window.open(url, '_blank');
  }

  trackByResult(index: number, result: SearchResult): string {
    return result.url;
  }

  onLocalWeightChange(value: number): void {
    this.localWeight = value;
    this.webWeight = 1 - value; // Ensure they add up to 1
  }

  onWebWeightChange(value: number): void {
    this.webWeight = value;
    this.localWeight = 1 - value; // Ensure they add up to 1
  }
}
