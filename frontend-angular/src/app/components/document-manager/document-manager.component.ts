import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ApiService } from '../../services/api.service';
import { Document } from '../../models/document.model';
import { DocumentPreviewComponent } from '../document-preview/document-preview.component';
import { SearchHighlightComponent } from '../search-highlight/search-highlight.component';
import { BulkOperationsComponent } from '../bulk-operations/bulk-operations.component';

@Component({
  selector: 'app-document-manager',
  standalone: true,
  imports: [CommonModule, DocumentPreviewComponent, SearchHighlightComponent, BulkOperationsComponent],
  template: `
    <div class="p-6">
      <!-- Header -->
      <div class="flex items-center justify-between mb-6">
        <div class="flex items-center space-x-3">
          <div class="p-2 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg">
            <svg class="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
          </div>
          <div>
            <h2 class="text-lg font-bold text-gray-900">Documents</h2>
            <p class="text-sm text-gray-600">Manage your document library</p>
          </div>
        </div>
        <span class="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-sm font-medium">{{ documents.length }} files</span>
      </div>

      <!-- Upload Section -->
      <div class="mb-6">
        <div class="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center hover:border-blue-400 hover:bg-blue-50/50 transition-all duration-200 group">
          <input
            type="file"
            #fileInput
            (change)="onFileSelected($event)"
            accept=".pdf,.docx,.doc,.txt,.md,.rtf,.html,.htm,.csv,.xlsx,.xls,.json,.xml,.yaml,.yml,.png,.jpg,.jpeg,.gif,.bmp,.tiff,.webp,.py,.js,.ts,.css,.scss,.sql,.sh,.bash,.cpp,.c,.java,.php,.rb,.go,.rs,.swift,.kt,.scala,.r,.matlab,.m"
            class="hidden"
            multiple>
          
          <div class="space-y-4">
            <div class="mx-auto w-16 h-16 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-2xl flex items-center justify-center group-hover:from-blue-100 group-hover:to-indigo-100 transition-all duration-200">
              <svg class="w-8 h-8 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
              </svg>
            </div>
            <div class="space-y-2">
              <div class="text-sm text-gray-600">
                <button
                  (click)="fileInput.click()"
                  class="font-semibold text-blue-600 hover:text-blue-700 transition-colors duration-200">
                  Click to upload
                </button>
                <span class="text-gray-500"> or drag and drop</span>
              </div>
              <p class="text-xs text-gray-500 font-medium">PDF, TXT, DOCX, MD, HTML files</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Loading State -->
      <div *ngIf="isLoading" class="flex items-center justify-center py-8">
        <div class="flex items-center space-x-2 text-gray-500">
          <svg class="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
          <span>Loading documents...</span>
        </div>
      </div>

      <!-- Documents List -->
      <div *ngIf="!isLoading" class="space-y-3 max-h-96 overflow-y-auto">
        <div *ngIf="documents.length === 0" class="text-center py-12 text-gray-500">
          <div class="mx-auto w-16 h-16 bg-gray-100 rounded-2xl flex items-center justify-center mb-4">
            <svg class="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
          </div>
          <p class="text-sm font-medium">No documents uploaded yet</p>
          <p class="text-xs text-gray-400 mt-1">Upload your first document to get started</p>
        </div>

        <div *ngFor="let doc of documents" class="group bg-white border border-gray-200 rounded-xl p-4 hover:shadow-md hover:border-blue-200 transition-all duration-200">
          <div class="flex items-start justify-between">
            <div class="flex-1 min-w-0">
              <div class="flex items-center space-x-3 mb-3">
                <div class="flex-shrink-0">
                  <div [ngClass]="getFileIconClass(doc.title)" class="w-8 h-8 rounded-lg flex items-center justify-center">
                    <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                      <path [attr.d]="getFileIconPath(doc.title)"></path>
                    </svg>
                  </div>
                </div>
                <div class="flex-1 min-w-0">
                  <h3 class="text-sm font-semibold text-gray-900 truncate" [title]="doc.title">
                    {{ doc.title }}
                  </h3>
                  <div class="flex items-center space-x-3 mt-1">
                    <span class="flex items-center space-x-1.5 text-xs">
                      <div [ngClass]="getStatusClass(doc.status)" class="w-2 h-2 rounded-full"></div>
                      <span class="font-medium text-gray-600">{{ doc.status | titlecase }}</span>
                    </span>
                    <span class="text-xs text-gray-500">{{ formatFileSize(doc.size) }}</span>
                    <span class="text-xs text-gray-500">{{ formatDate(doc.created_at) }}</span>
                  </div>
                </div>
              </div>
            </div>
            
            <div class="flex items-center space-x-2 ml-4">
              <button
                (click)="deleteDocument(doc)"
                class="opacity-0 group-hover:opacity-100 p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-200"
                title="Delete document">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Upload Progress -->
      <div *ngIf="uploadingFiles.length > 0" class="mt-4 space-y-2">
        <h4 class="text-sm font-medium text-gray-700">Uploading...</h4>
        <div *ngFor="let file of uploadingFiles" class="flex items-center space-x-3 text-sm">
          <div class="flex-1">
            <div class="flex items-center justify-between">
              <span class="text-gray-600">{{ file.name }}</span>
              <span class="text-gray-500">{{ file.status }}</span>
            </div>
            <div class="w-full bg-gray-200 rounded-full h-2 mt-1">
              <div class="bg-primary-600 h-2 rounded-full transition-all duration-300" [style.width.%]="file.progress"></div>
            </div>
          </div>
        </div>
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
export class DocumentManagerComponent implements OnInit {
  documents: Document[] = [];
  isLoading = false;
  errorMessage = '';
  uploadingFiles: Array<{name: string, progress: number, status: string}> = [];
  
  // New properties for enhanced UX
  selectedDocuments: Document[] = [];
  searchQuery: string = '';
  previewDocument: Document | null = null;
  previewContent: string = '';
  showPreview: boolean = false;

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    this.loadDocuments();
  }

  loadDocuments(): void {
    this.isLoading = true;
    this.errorMessage = '';

    this.apiService.getDocuments().subscribe({
      next: (response) => {
        this.documents = response.documents;
        this.isLoading = false;
      },
      error: (error) => {
        this.errorMessage = error.message || 'Failed to load documents.';
        this.isLoading = false;
        console.error('Error loading documents:', error);
      }
    });
  }

  onFileSelected(event: any): void {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    Array.from(files).forEach((file: any) => {
      this.uploadFile(file as File);
    });

    // Reset the input
    event.target.value = '';
  }

  uploadFile(file: File): void {
    const uploadItem = {
      name: file.name,
      progress: 0,
      status: 'Uploading...'
    };
    this.uploadingFiles.push(uploadItem);

    this.apiService.uploadDocument(file).subscribe({
      next: (response) => {
        uploadItem.progress = 100;
        uploadItem.status = 'Complete';
        
        setTimeout(() => {
          this.uploadingFiles = this.uploadingFiles.filter(f => f !== uploadItem);
          this.loadDocuments(); // Refresh the documents list
        }, 1000);
      },
      error: (error) => {
        uploadItem.status = 'Failed';
        this.errorMessage = error.message || 'Failed to upload document.';
        console.error('Upload error:', error);
        
        setTimeout(() => {
          this.uploadingFiles = this.uploadingFiles.filter(f => f !== uploadItem);
        }, 3000);
      }
    });
  }

  deleteDocument(document: Document): void {
    if (!confirm(`Are you sure you want to delete "${document.title}"? This action cannot be undone.`)) {
      return;
    }

    this.apiService.deleteDocument(document.id).subscribe({
      next: (response) => {
        this.loadDocuments(); // Refresh the documents list
      },
      error: (error) => {
        this.errorMessage = error.message || 'Failed to delete document.';
        console.error('Delete error:', error);
      }
    });
  }

  getFileIconClass(filename: string): string {
    const ext = filename.split('.').pop()?.toLowerCase();
    switch (ext) {
      case 'pdf':
        return 'w-8 h-8 bg-red-100 text-red-600 rounded-lg flex items-center justify-center';
      case 'txt':
        return 'w-8 h-8 bg-blue-100 text-blue-600 rounded-lg flex items-center justify-center';
      case 'docx':
        return 'w-8 h-8 bg-blue-100 text-blue-600 rounded-lg flex items-center justify-center';
      case 'md':
        return 'w-8 h-8 bg-gray-100 text-gray-600 rounded-lg flex items-center justify-center';
      case 'html':
        return 'w-8 h-8 bg-orange-100 text-orange-600 rounded-lg flex items-center justify-center';
      default:
        return 'w-8 h-8 bg-gray-100 text-gray-600 rounded-lg flex items-center justify-center';
    }
  }

  getFileIconPath(filename: string): string {
    const ext = filename.split('.').pop()?.toLowerCase();
    switch (ext) {
      case 'pdf':
        return 'M4 3h8l4 4v9a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2z';
      case 'txt':
      case 'md':
        return 'M4 3h8l4 4v9a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2z';
      case 'docx':
        return 'M4 3h8l4 4v9a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2z';
      case 'html':
        return 'M4 3h8l4 4v9a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2z';
      default:
        return 'M4 3h8l4 4v9a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2z';
    }
  }

  getStatusClass(status: string): string {
    switch (status) {
      case 'indexed':
        return 'w-2 h-2 bg-green-400 rounded-full';
      case 'processing':
        return 'w-2 h-2 bg-yellow-400 rounded-full animate-pulse';
      case 'error':
        return 'w-2 h-2 bg-red-400 rounded-full';
      default:
        return 'w-2 h-2 bg-gray-400 rounded-full';
    }
  }

  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString();
  }

  // New methods for enhanced UX
  toggleDocumentSelection(document: Document): void {
    const index = this.selectedDocuments.findIndex(doc => doc.id === document.id);
    if (index > -1) {
      this.selectedDocuments.splice(index, 1);
    } else {
      this.selectedDocuments.push(document);
    }
  }

  isDocumentSelected(document: Document): boolean {
    return this.selectedDocuments.some(doc => doc.id === document.id);
  }

  clearSelection(): void {
    this.selectedDocuments = [];
  }

  previewDocumentContent(document: Document): void {
    this.previewDocument = document;
    this.previewContent = document.full_content || 'No content available';
    this.showPreview = true;
  }

  closePreview(): void {
    this.showPreview = false;
    this.previewDocument = null;
    this.previewContent = '';
  }

  bulkDelete(documents: Document[]): void {
    if (confirm(`Are you sure you want to delete ${documents.length} documents?`)) {
      let completed = 0;
      documents.forEach(doc => {
        this.apiService.deleteDocument(doc.id).subscribe({
          next: () => {
            completed++;
            if (completed === documents.length) {
              this.loadDocuments();
              this.clearSelection();
            }
          },
          error: (error) => {
            console.error('Error deleting document:', error);
            completed++;
            if (completed === documents.length) {
              this.loadDocuments();
              this.clearSelection();
            }
          }
        });
      });
    }
  }

  bulkDownload(documents: Document[]): void {
    documents.forEach(doc => {
      const blob = new Blob([doc.full_content || ''], { type: 'text/plain' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = doc.title;
      link.click();
      window.URL.revokeObjectURL(url);
    });
  }

  bulkExport(documents: Document[]): void {
    const exportData = {
      exported_at: new Date().toISOString(),
      documents: documents.map(doc => ({
        id: doc.id,
        title: doc.title,
        status: doc.status,
        created_at: doc.created_at,
        size: doc.size,
        content: doc.full_content
      }))
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `documents_export_${new Date().toISOString().split('T')[0]}.json`;
    link.click();
    window.URL.revokeObjectURL(url);
  }

  get filteredDocuments(): Document[] {
    if (!this.searchQuery.trim()) {
      return this.documents;
    }
    
    const query = this.searchQuery.toLowerCase();
    return this.documents.filter(doc => 
      doc.title.toLowerCase().includes(query) ||
      (doc.full_content && doc.full_content.toLowerCase().includes(query))
    );
  }
}
