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
    <div class="card">
      <div class="flex items-center justify-between mb-6">
        <h2 class="text-lg font-semibold text-gray-900">Internet Search</h2>
        <div class="flex items-center space-x-2">
          <div class="w-2 h-2 bg-green-500 rounded-full"></div>
          <span class="text-sm text-gray-600">Hybrid Search Available</span>
        </div>
      </div>

      <!-- Search Form -->
      <div class="mb-6">
        <div class="flex space-x-4 mb-4">
          <div class="flex-1">
            <input
              type="text"
              [(ngModel)]="searchQuery"
              placeholder="Search local documents and the web..."
              class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              (keyup.enter)="performSearch()"
            />
          </div>
          <button
            (click)="performSearch()"
            [disabled]="isSearching || !searchQuery.trim()"
            class="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span *ngIf="!isSearching">Search</span>
            <span *ngIf="isSearching" class="flex items-center">
              <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              Searching...
            </span>
          </button>
        </div>

        <!-- Search Options -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <div class="flex items-center space-x-2">
            <label class="text-gray-600 whitespace-nowrap">Local Weight:</label>
            <input
              type="range"
              [(ngModel)]="localWeight"
              min="0"
              max="1"
              step="0.1"
              class="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
            />
            <span class="text-gray-800 font-medium w-12 text-right">{{ (localWeight * 100).toFixed(0) }}%</span>
          </div>
          <div class="flex items-center space-x-2">
            <label class="text-gray-600 whitespace-nowrap">Web Weight:</label>
            <input
              type="range"
              [(ngModel)]="webWeight"
              min="0"
              max="1"
              step="0.1"
              class="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
            />
            <span class="text-gray-800 font-medium w-12 text-right">{{ (webWeight * 100).toFixed(0) }}%</span>
          </div>
          <div class="flex items-center space-x-2">
            <label class="text-gray-600 whitespace-nowrap">Search Engine:</label>
            <select [(ngModel)]="searchEngine" class="px-2 py-1 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent">
              <option value="duckduckgo">DuckDuckGo</option>
              <option value="google">Google</option>
              <option value="both">Both</option>
            </select>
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
    
    /* Custom range slider styling */
    input[type="range"] {
      -webkit-appearance: none;
      appearance: none;
      background: transparent;
      cursor: pointer;
    }
    
    input[type="range"]::-webkit-slider-track {
      background: #e5e7eb;
      height: 8px;
      border-radius: 4px;
    }
    
    input[type="range"]::-webkit-slider-thumb {
      -webkit-appearance: none;
      appearance: none;
      background: #3b82f6;
      height: 20px;
      width: 20px;
      border-radius: 50%;
      cursor: pointer;
    }
    
    input[type="range"]::-moz-range-track {
      background: #e5e7eb;
      height: 8px;
      border-radius: 4px;
      border: none;
    }
    
    input[type="range"]::-moz-range-thumb {
      background: #3b82f6;
      height: 20px;
      width: 20px;
      border-radius: 50%;
      cursor: pointer;
      border: none;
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
}
