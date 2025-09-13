import { Component, Input, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Document } from '../../models/document.model';

@Component({
  selector: 'app-document-preview',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" *ngIf="isOpen">
      <div class="bg-white rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] flex flex-col">
        <!-- Header -->
        <div class="flex items-center justify-between p-6 border-b border-gray-200">
          <div>
            <h2 class="text-xl font-semibold text-gray-900">{{ document?.title }}</h2>
            <p class="text-sm text-gray-500 mt-1">
              {{ document?.size | number }} bytes • 
              {{ document?.created_at | date:'medium' }}
            </p>
          </div>
          <button 
            (click)="close()"
            class="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
        </div>

        <!-- Content -->
        <div class="flex-1 overflow-hidden flex">
          <!-- Sidebar -->
          <div class="w-64 bg-gray-50 border-r border-gray-200 p-4">
            <h3 class="font-medium text-gray-900 mb-3">Document Info</h3>
            <div class="space-y-2 text-sm">
              <div>
                <span class="font-medium text-gray-700">Status:</span>
                <span [ngClass]="getStatusClass(document?.status)" class="ml-2">
                  {{ document?.status }}
                </span>
              </div>
              <div>
                <span class="font-medium text-gray-700">File Type:</span>
                <span class="ml-2 text-gray-600">{{ getFileType(document?.title) }}</span>
              </div>
              <div>
                <span class="font-medium text-gray-700">Size:</span>
                <span class="ml-2 text-gray-600">{{ formatFileSize(document?.size) }}</span>
              </div>
              <div>
                <span class="font-medium text-gray-700">Created:</span>
                <span class="ml-2 text-gray-600">{{ document?.created_at | date:'short' }}</span>
              </div>
            </div>

            <!-- Actions -->
            <div class="mt-6 space-y-2">
              <button 
                (click)="downloadDocument()"
                class="w-full bg-blue-600 text-white px-3 py-2 rounded-md text-sm hover:bg-blue-700 transition-colors"
              >
                Download
              </button>
              <button 
                (click)="deleteDocument()"
                class="w-full bg-red-600 text-white px-3 py-2 rounded-md text-sm hover:bg-red-700 transition-colors"
              >
                Delete
              </button>
            </div>
          </div>

          <!-- Main Content -->
          <div class="flex-1 overflow-auto p-6">
            <div class="prose max-w-none">
              <div [innerHTML]="getFormattedContent()" class="whitespace-pre-wrap"></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: []
})
export class DocumentPreviewComponent implements OnInit {
  @Input() document: Document | null = null;
  @Input() isOpen: boolean = false;
  @Input() content: string = '';

  ngOnInit(): void {
    // Component initialization
  }

  close(): void {
    this.isOpen = false;
  }

  getStatusClass(status: string | undefined): string {
    switch (status) {
      case 'indexed':
        return 'text-green-600 bg-green-100 px-2 py-1 rounded-full text-xs';
      case 'processing':
        return 'text-yellow-600 bg-yellow-100 px-2 py-1 rounded-full text-xs';
      case 'error':
        return 'text-red-600 bg-red-100 px-2 py-1 rounded-full text-xs';
      default:
        return 'text-gray-600 bg-gray-100 px-2 py-1 rounded-full text-xs';
    }
  }

  getFileType(filename: string | undefined): string {
    if (!filename) return 'Unknown';
    
    const extension = filename.split('.').pop()?.toLowerCase();
    switch (extension) {
      case 'pdf':
        return 'PDF Document';
      case 'md':
        return 'Markdown';
      case 'txt':
        return 'Text File';
      case 'docx':
        return 'Word Document';
      default:
        return 'Unknown';
    }
  }

  formatFileSize(bytes: number | undefined): string {
    if (!bytes) return '0 B';
    
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
  }

  getFormattedContent(): string {
    if (!this.content) return 'No content available';
    
    // Basic formatting for different file types
    const filename = this.document?.title || '';
    const extension = filename.split('.').pop()?.toLowerCase();
    
    if (extension === 'md') {
      // Basic markdown formatting
      return this.content
        .replace(/^# (.*$)/gim, '<h1>$1</h1>')
        .replace(/^## (.*$)/gim, '<h2>$1</h2>')
        .replace(/^### (.*$)/gim, '<h3>$1</h3>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code>$1</code>');
    }
    
    return this.content;
  }

  downloadDocument(): void {
    if (!this.document) return;
    
    // Create a blob and download
    const blob = new Blob([this.content], { type: 'text/plain' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = this.document.title;
    link.click();
    window.URL.revokeObjectURL(url);
  }

  deleteDocument(): void {
    if (!this.document) return;
    
    if (confirm(`Are you sure you want to delete "${this.document.title}"?`)) {
      // Emit delete event or call service
      console.log('Delete document:', this.document.id);
    }
  }
}
