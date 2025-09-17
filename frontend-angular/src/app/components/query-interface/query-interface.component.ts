import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { QueryRequest, QueryResponse, Document } from '../../models/document.model';
import { marked } from 'marked';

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
            [disabled]="isLoading || isLoadingModels">
            <option *ngIf="isLoadingModels" value="" disabled>Loading models...</option>
            <option *ngFor="let model of availableModels" [value]="model.name">
              {{ model.displayName }}
            </option>
          </select>
        </div>

        <!-- Query Input with File Upload -->
        <div class="space-y-3 flex-1 flex flex-col">
          <label class="block text-sm font-semibold text-gray-700">
            Your Question
          </label>
          <div class="relative flex-1 flex flex-col">
            <textarea
              [(ngModel)]="queryRequest.query"
              name="query"
              class="w-full flex-1 px-4 py-4 pr-12 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 resize-none bg-white text-gray-900 placeholder-gray-500 min-h-[120px]"
              placeholder="Ask anything about your documents..."
              [disabled]="isLoading"
              (dragover)="onDragOver($event)"
              (dragleave)="onDragLeave($event)"
              (drop)="onDrop($event)"
              [class.border-blue-400]="isDragOver"
              [class.bg-blue-50]="isDragOver"
              required>
            </textarea>
            
            <!-- Upload Button -->
            <div class="absolute bottom-3 right-3 flex items-center space-x-2">
              <input
                type="file"
                #fileInput
                (change)="onFileSelected($event)"
                accept=".pdf,.docx,.doc,.txt,.md,.rtf,.html,.htm,.csv,.xlsx,.xls,.json,.xml,.yaml,.yml,.png,.jpg,.jpeg,.gif,.bmp,.tiff,.webp,.py,.js,.ts,.css,.scss,.sql,.sh,.bash,.cpp,.c,.java,.php,.rb,.go,.rs,.swift,.kt,.scala,.r,.matlab,.m"
                class="hidden"
                multiple>
              
              <button
                type="button"
                (click)="fileInput.click()"
                class="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-200"
                title="Upload documents">
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
                </svg>
              </button>
            </div>
          </div>
          
          <!-- Drag and Drop Indicator -->
          <div *ngIf="isDragOver" class="absolute inset-0 bg-blue-100 bg-opacity-50 border-2 border-dashed border-blue-400 rounded-xl flex items-center justify-center pointer-events-none">
            <div class="text-center">
              <svg class="mx-auto h-12 w-12 text-blue-500 mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
              </svg>
              <p class="text-blue-600 font-medium">Drop files here to upload</p>
            </div>
          </div>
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

      <!-- Upload Progress -->
      <div *ngIf="uploadingFiles.length > 0" class="mt-4 space-y-2">
        <h4 class="text-sm font-medium text-gray-700">Uploading documents...</h4>
        <div *ngFor="let file of uploadingFiles" class="flex items-center space-x-3 text-sm">
          <div class="flex-1">
            <div class="flex items-center justify-between">
              <span class="text-gray-600">{{ file.name }}</span>
              <span class="text-gray-500">{{ file.status }}</span>
            </div>
            <div class="w-full bg-gray-200 rounded-full h-2 mt-1">
              <div class="bg-blue-600 h-2 rounded-full transition-all duration-300" [style.width.%]="file.progress"></div>
            </div>
          </div>
        </div>
      </div>

      <!-- Upload Error Message -->
      <div *ngIf="uploadErrorMessage" class="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
        <div class="flex">
          <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div class="ml-3">
            <p class="text-sm text-red-700">{{ uploadErrorMessage }}</p>
          </div>
        </div>
      </div>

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
          <div class="text-gray-800 leading-relaxed text-lg prose prose-lg max-w-none" [innerHTML]="renderMarkdown(queryResponse.answer)"></div>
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
    max_results: 5,
    search_method: 'hybrid',
    include_sources: true
  };

  queryResponse: QueryResponse | null = null;
  isLoading = false;
  errorMessage = '';
  
  // Model selection properties
  availableModels: any[] = [];
  isLoadingModels = false;
  
  // File upload properties
  isDragOver = false;
  uploadingFiles: Array<{name: string, progress: number, status: string}> = [];
  uploadErrorMessage = '';

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    // Load available models
    this.loadAvailableModels();
  }
  
  loadAvailableModels(): void {
    this.isLoadingModels = true;
    this.apiService.getModels().subscribe({
      next: (response) => {
        if (response.success && response.models) {
          this.availableModels = response.models.map((model: any) => ({
            name: model.name,
            size: model.size,
            modified_at: model.modified_at,
            displayName: this.getModelDisplayName(model.name)
          }));
          
          // Set default model if current selection is not available
          const currentModelExists = this.availableModels.some(m => m.name === this.queryRequest.model);
          if (!currentModelExists && this.availableModels.length > 0) {
            this.queryRequest.model = this.availableModels[0].name;
          }
        }
        this.isLoadingModels = false;
      },
      error: (error) => {
        console.error('Error loading models:', error);
        this.isLoadingModels = false;
        // Fallback to hardcoded models if API fails
        this.availableModels = [
          { name: 'llama3.1:8b', displayName: 'llama3.1:8b (Recommended)' },
          { name: 'llama3:8b', displayName: 'llama3:8b' },
          { name: 'llama3:70b', displayName: 'llama3:70b (High Quality)' },
          { name: 'codegemma:latest', displayName: 'codegemma:latest (Code Focused)' }
        ];
      }
    });
  }
  
  getModelDisplayName(modelName: string): string {
    const modelInfo: { [key: string]: string } = {
      'llama3.1:8b': 'llama3.1:8b (Recommended)',
      'llama3:8b': 'llama3:8b',
      'llama3:latest': 'llama3:latest',
      'llama3:70b': 'llama3:70b (High Quality)',
      'gpt-oss:20b': 'gpt-oss:20b (Large Model)',
      'mistral-nemo:latest': 'mistral-nemo:latest (Specialized)',
      'codegemma:latest': 'codegemma:latest (Code Focused)',
      'thewindmom/llama3-med42-8b:latest': 'llama3-med42:8b (Medical)'
    };
    return modelInfo[modelName] || modelName;
  }

  renderMarkdown(text: string): string {
    if (!text) return '';
    
    try {
      // Use marked.parse synchronously
      return marked.parse(text) as string;
    } catch (error) {
      console.error('Error parsing markdown:', error);
      return text; // Fallback to plain text if markdown parsing fails
    }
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

  // File upload methods
  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver = true;
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver = false;
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver = false;
    
    const files = event.dataTransfer?.files;
    if (files && files.length > 0) {
      Array.from(files).forEach((file: File) => {
        this.uploadFile(file);
      });
    }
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
    // Validate file type
    const allowedTypes = ['.pdf', '.txt', '.docx', '.md', '.html'];
    const fileExtension = '.' + file.name.split('.').pop()?.toLowerCase();
    
    if (!allowedTypes.includes(fileExtension)) {
      this.uploadErrorMessage = `File type ${fileExtension} is not supported. Please upload PDF, TXT, DOCX, MD, or HTML files.`;
      return;
    }

    const uploadItem = {
      name: file.name,
      progress: 0,
      status: 'Uploading...'
    };
    this.uploadingFiles.push(uploadItem);
    this.uploadErrorMessage = '';

    this.apiService.uploadDocument(file).subscribe({
      next: (response) => {
        uploadItem.progress = 100;
        uploadItem.status = 'Complete';
        
        setTimeout(() => {
          this.uploadingFiles = this.uploadingFiles.filter(f => f !== uploadItem);
        }, 1000);
      },
      error: (error) => {
        uploadItem.status = 'Failed';
        this.uploadErrorMessage = error.message || 'Failed to upload document.';
        console.error('Upload error:', error);
        
        setTimeout(() => {
          this.uploadingFiles = this.uploadingFiles.filter(f => f !== uploadItem);
        }, 3000);
      }
    });
  }
}
