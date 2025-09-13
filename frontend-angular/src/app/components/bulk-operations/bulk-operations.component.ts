import { Component, Input, Output, EventEmitter, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Document } from '../../models/document.model';

@Component({
  selector: 'app-bulk-operations',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="bg-blue-50 border border-blue-200 rounded-lg p-4" *ngIf="selectedDocuments.length > 0">
      <div class="flex items-center justify-between">
        <div class="flex items-center space-x-4">
          <span class="text-sm font-medium text-blue-900">
            {{ selectedDocuments.length }} document(s) selected
          </span>
          <button 
            (click)="clearSelection()"
            class="text-sm text-blue-600 hover:text-blue-800 underline"
          >
            Clear selection
          </button>
        </div>
        
        <div class="flex items-center space-x-2">
          <button 
            (click)="bulkDelete()"
            class="bg-red-600 text-white px-3 py-1 rounded text-sm hover:bg-red-700 transition-colors"
            [disabled]="isProcessing"
          >
            <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
            </svg>
            Delete
          </button>
          
          <button 
            (click)="bulkDownload()"
            class="bg-blue-600 text-white px-3 py-1 rounded text-sm hover:bg-blue-700 transition-colors"
            [disabled]="isProcessing"
          >
            <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
            Download
          </button>
          
          <button 
            (click)="bulkExport()"
            class="bg-green-600 text-white px-3 py-1 rounded text-sm hover:bg-green-700 transition-colors"
            [disabled]="isProcessing"
          >
            <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"></path>
            </svg>
            Export
          </button>
        </div>
      </div>
      
      <!-- Processing indicator -->
      <div *ngIf="isProcessing" class="mt-3 flex items-center text-sm text-blue-600">
        <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-blue-600" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        Processing {{ selectedDocuments.length }} documents...
      </div>
    </div>
  `,
  styles: []
})
export class BulkOperationsComponent implements OnInit {
  @Input() selectedDocuments: Document[] = [];
  @Output() clearSelectionEvent = new EventEmitter<void>();
  @Output() bulkDeleteEvent = new EventEmitter<Document[]>();
  @Output() bulkDownloadEvent = new EventEmitter<Document[]>();
  @Output() bulkExportEvent = new EventEmitter<Document[]>();
  
  isProcessing: boolean = false;

  ngOnInit(): void {
    // Component initialization
  }

  clearSelection(): void {
    this.clearSelectionEvent.emit();
  }

  bulkDelete(): void {
    if (this.selectedDocuments.length === 0) return;
    
    const count = this.selectedDocuments.length;
    const message = `Are you sure you want to delete ${count} document(s)? This action cannot be undone.`;
    
    if (confirm(message)) {
      this.isProcessing = true;
      this.bulkDeleteEvent.emit(this.selectedDocuments);
      
      // Reset processing state after a delay
      setTimeout(() => {
        this.isProcessing = false;
      }, 2000);
    }
  }

  bulkDownload(): void {
    if (this.selectedDocuments.length === 0) return;
    
    this.isProcessing = true;
    this.bulkDownloadEvent.emit(this.selectedDocuments);
    
    // Reset processing state after a delay
    setTimeout(() => {
      this.isProcessing = false;
    }, 2000);
  }

  bulkExport(): void {
    if (this.selectedDocuments.length === 0) return;
    
    this.isProcessing = true;
    this.bulkExportEvent.emit(this.selectedDocuments);
    
    // Reset processing state after a delay
    setTimeout(() => {
      this.isProcessing = false;
    }, 2000);
  }
}
