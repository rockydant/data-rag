import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { Subject, takeUntil, debounceTime, distinctUntilChanged } from 'rxjs';

interface IndexedDocument {
  id: string;
  title: string;
  source: string;
  file_type: string;
  file_size: number;
  indexed_at: string;
  chunk_count?: number;
  path?: string;
  url?: string;
  metadata?: any;
}

interface DocumentStatistics {
  by_source: Array<{key: string, doc_count: number}>;
  by_file_type: Array<{key: string, doc_count: number}>;
  by_date: Array<{key_as_string: string, doc_count: number}>;
}

interface IndexedDocumentsResponse {
  documents: IndexedDocument[];
  total_count: number;
  limit: number;
  offset: number;
  statistics: DocumentStatistics;
}

@Component({
  selector: 'app-indexed-documents',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
      <!-- Header -->
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-xl font-semibold text-gray-900">Indexed Documents</h2>
          <p class="text-sm text-gray-600 mt-1">View and manage your indexed documents</p>
        </div>
        <div class="flex items-center space-x-3">
          <button
            (click)="refreshDocuments()"
            [disabled]="loading"
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
          >
            <svg class="w-4 h-4 mr-2 inline" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
            </svg>
            Refresh
          </button>
        </div>
      </div>

      <!-- Statistics Cards -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6" *ngIf="statistics">
        <div class="bg-blue-50 rounded-lg p-4">
          <div class="flex items-center">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
              </svg>
            </div>
            <div class="ml-3">
              <p class="text-sm font-medium text-blue-900">Total Documents</p>
              <p class="text-2xl font-bold text-blue-600">{{ totalCount }}</p>
            </div>
          </div>
        </div>

        <div class="bg-green-50 rounded-lg p-4">
          <div class="flex items-center">
            <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path>
              </svg>
            </div>
            <div class="ml-3">
              <p class="text-sm font-medium text-green-900">Sources</p>
              <p class="text-2xl font-bold text-green-600">{{ statistics?.by_source?.length || 0 }}</p>
            </div>
          </div>
        </div>

        <div class="bg-purple-50 rounded-lg p-4">
          <div class="flex items-center">
            <div class="w-8 h-8 bg-purple-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z"></path>
              </svg>
            </div>
            <div class="ml-3">
              <p class="text-sm font-medium text-purple-900">File Types</p>
              <p class="text-2xl font-bold text-purple-600">{{ statistics?.by_file_type?.length || 0 }}</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Filters -->
      <div class="bg-gray-50 rounded-lg p-4 mb-6">
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">Search Documents</label>
            <input
              type="text"
              [(ngModel)]="searchQuery"
              (input)="onSearchChange()"
              placeholder="Search by title, source, or file type..."
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
          
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">Filter by Source</label>
            <select
              [(ngModel)]="selectedSource"
              (change)="applyFilters()"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">All Sources</option>
              <option *ngFor="let source of statistics?.by_source || []" [value]="source.key">
                {{ source.key }} ({{ source.doc_count }})
              </option>
            </select>
          </div>
          
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">Filter by File Type</label>
            <select
              [(ngModel)]="selectedFileType"
              (change)="applyFilters()"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">All File Types</option>
              <option *ngFor="let fileType of statistics?.by_file_type || []" [value]="fileType.key">
                {{ fileType.key.toUpperCase() }} ({{ fileType.doc_count }})
              </option>
            </select>
          </div>
        </div>
      </div>

      <!-- Loading State -->
      <div *ngIf="loading" class="flex items-center justify-center py-8">
        <div class="flex items-center space-x-3">
          <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
          <span class="text-gray-600">Loading documents...</span>
        </div>
      </div>

      <!-- Error State -->
      <div *ngIf="error && !loading" class="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
        <div class="flex items-center space-x-3">
          <div class="w-8 h-8 bg-red-100 rounded-lg flex items-center justify-center">
            <svg class="w-4 h-4 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div class="flex-1">
            <h3 class="text-sm font-medium text-red-800">Error</h3>
            <p class="text-sm text-red-700">{{ error }}</p>
          </div>
        </div>
      </div>

      <!-- Documents List -->
      <div *ngIf="!loading && !error" class="space-y-4">
        <!-- Results Summary -->
        <div class="flex items-center justify-between text-sm text-gray-600">
          <span>Showing {{ documents?.length || 0 }} of {{ totalCount }} documents</span>
          <div class="flex items-center space-x-2">
            <span class="text-sm text-gray-600">Items per page:</span>
            <select
              [(ngModel)]="pageSize"
              (change)="onPageSizeChange()"
              class="px-2 py-1 border border-gray-300 rounded text-sm bg-white focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="25">25</option>
              <option value="50">50</option>
              <option value="100">100</option>
            </select>
          </div>
        </div>

        <!-- Documents Grid -->
        <div class="grid grid-cols-1 gap-4">
          <div
            *ngFor="let doc of documents || []"
            class="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
          >
            <div class="flex items-start justify-between">
              <div class="flex-1">
                <div class="flex items-center space-x-3 mb-2">
                  <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
                    <span class="text-lg">{{ getFileTypeIcon(doc.file_type) }}</span>
                  </div>
                  <div>
                    <h3 class="font-medium text-gray-900">{{ doc.title }}</h3>
                    <p class="text-sm text-gray-600">{{ doc.source }}</p>
                  </div>
                </div>
                
                <div class="flex items-center space-x-4 text-sm text-gray-500">
                  <span class="flex items-center">
                    <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z"></path>
                    </svg>
                    {{ doc.file_type?.toUpperCase() || 'Unknown' }}
                  </span>
                  <span class="flex items-center">
                    <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                    </svg>
                    {{ formatDate(doc.indexed_at) }}
                  </span>
                  <span *ngIf="doc.chunk_count" class="flex items-center">
                    <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path>
                    </svg>
                    {{ doc.chunk_count }} chunks
                  </span>
                  <span *ngIf="doc.file_size" class="flex items-center">
                    <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 4V2a1 1 0 011-1h8a1 1 0 011 1v2m0 0V1a1 1 0 011-1h2a1 1 0 011 1v18a1 1 0 01-1 1H4a1 1 0 01-1-1V1a1 1 0 011-1h2a1 1 0 011 1v3m0 0h8"></path>
                    </svg>
                    {{ formatFileSize(doc.file_size) }}
                  </span>
                </div>
              </div>
              
              <div class="flex items-center space-x-2">
                <button
                  (click)="viewDocumentDetails(doc)"
                  class="px-3 py-1 bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                >
                  View Details
                </button>
                <button
                  (click)="deleteDocument(doc)"
                  class="px-3 py-1 bg-red-100 text-red-700 rounded-lg hover:bg-red-200 focus:outline-none focus:ring-2 focus:ring-red-500 text-sm"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Pagination -->
        <div *ngIf="totalPages > 1" class="flex items-center justify-between mt-6">
          <div class="flex items-center space-x-2">
            <button
              (click)="goToPage(currentPage - 1)"
              [disabled]="currentPage === 1"
              class="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
            >
              Previous
            </button>
            <span class="text-sm text-gray-600">
              Page {{ currentPage }} of {{ totalPages }}
            </span>
            <button
              (click)="goToPage(currentPage + 1)"
              [disabled]="currentPage === totalPages"
              class="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      <!-- Empty State -->
      <div *ngIf="!loading && !error && (documents?.length || 0) === 0" class="text-center py-12">
        <div class="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg class="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
          </svg>
        </div>
        <h3 class="text-lg font-medium text-gray-900 mb-2">No documents found</h3>
        <p class="text-gray-600">No indexed documents match your current filters.</p>
      </div>
    </div>
  `
})
export class IndexedDocumentsComponent implements OnInit, OnDestroy {
  documents: IndexedDocument[] = [];
  statistics: DocumentStatistics | null = null;
  loading = false;
  error: string | null = null;
  
  // Search and filters
  searchQuery = '';
  selectedSource = '';
  selectedFileType = '';
  
  // Pagination
  currentPage = 1;
  pageSize = 25;
  totalCount = 0;
  totalPages = 0;
  
  private destroy$ = new Subject<void>();
  private searchSubject = new Subject<string>();

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    console.log('IndexedDocumentsComponent initialized with pageSize:', this.pageSize);
    this.loadDocuments();
    
    // Debounce search input
    this.searchSubject.pipe(
      debounceTime(300),
      distinctUntilChanged(),
      takeUntil(this.destroy$)
    ).subscribe(() => {
      this.currentPage = 1;
      this.loadDocuments();
    });
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  onSearchChange(): void {
    this.searchSubject.next(this.searchQuery);
  }

  applyFilters(): void {
    this.currentPage = 1;
    this.loadDocuments();
  }

  onPageSizeChange(): void {
    console.log('Page size changed to:', this.pageSize);
    this.currentPage = 1;
    this.loadDocuments();
  }

  goToPage(page: number): void {
    if (page >= 1 && page <= this.totalPages) {
      this.currentPage = page;
      this.loadDocuments();
    }
  }

  loadDocuments(): void {
    this.loading = true;
    this.error = null;
    
    const offset = (this.currentPage - 1) * this.pageSize;
    
    this.apiService.getIndexedDocuments(
      this.selectedSource || undefined,
      this.selectedFileType || undefined,
      this.pageSize,
      offset
    ).pipe(takeUntil(this.destroy$)).subscribe({
      next: (response: IndexedDocumentsResponse) => {
        this.documents = response.documents;
        this.statistics = response.statistics;
        this.totalCount = response.total_count;
        this.totalPages = Math.ceil(this.totalCount / this.pageSize);
        this.loading = false;
      },
      error: (error) => {
        this.error = error.message || 'Failed to load documents';
        this.loading = false;
      }
    });
  }

  refreshDocuments(): void {
    this.loadDocuments();
  }

  viewDocumentDetails(document: IndexedDocument): void {
    // TODO: Implement document details modal
    console.log('View document details:', document);
  }

  deleteDocument(document: IndexedDocument): void {
    if (confirm(`Are you sure you want to delete "${document.title}"? This action cannot be undone.`)) {
      this.apiService.deleteIndexedDocument(document.id).pipe(
        takeUntil(this.destroy$)
      ).subscribe({
        next: () => {
          this.loadDocuments(); // Refresh the list
        },
        error: (error) => {
          this.error = error.message || 'Failed to delete document';
        }
      });
    }
  }

  formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  getFileTypeIcon(fileType: string): string {
    const iconMap: { [key: string]: string } = {
      // Text files
      'txt': '📄',
      'md': '📝',
      'rtf': '📄',
      
      // Documents
      'pdf': '📄',
      'docx': '📝',
      'doc': '📝',
      
      // Data files
      'csv': '📊',
      'xlsx': '📊',
      'xls': '📊',
      
      // Images
      'png': '🖼️',
      'jpg': '🖼️',
      'jpeg': '🖼️',
      'gif': '🖼️',
      'bmp': '🖼️',
      'tiff': '🖼️',
      'webp': '🖼️',
      
      // Code files
      'py': '🐍',
      'js': '📜',
      'ts': '📜',
      'html': '🌐',
      'css': '🎨',
      'json': '📋',
      'xml': '📋',
      'yaml': '📋',
      'yml': '📋',
      'sql': '🗄️',
      'sh': '⚡',
      'bash': '⚡',
      'cpp': '⚙️',
      'c': '⚙️',
      'java': '☕',
      'php': '🐘',
      'rb': '💎',
      'go': '🐹',
      'rs': '🦀',
      'swift': '🦉',
      'kt': '🟣',
      'scala': '🔴',
      'r': '📊',
      'matlab': '🧮',
      'm': '🧮'
    };
    return iconMap[fileType?.toLowerCase()] || '📄';
  }
}
