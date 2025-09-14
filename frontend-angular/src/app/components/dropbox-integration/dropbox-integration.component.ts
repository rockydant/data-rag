import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { ModalComponent } from '../modal/modal.component';
import { WebSocketService, ProgressUpdate } from '../../services/websocket.service';
import { FileTreeComponent } from '../file-tree/file-tree.component';
import { FileNode } from '../file-tree/file-tree-node.component';
import { Subscription } from 'rxjs';

@Component({
  selector: 'app-dropbox-integration',
  standalone: true,
  imports: [CommonModule, FormsModule, ModalComponent, FileTreeComponent],
  template: `
    <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div class="flex items-center justify-between mb-6">
        <h2 class="text-lg font-semibold text-gray-900">Dropbox Integration</h2>
        <div class="flex items-center space-x-2">
          <div [ngClass]="dropboxStatus?.connected ? 'w-2 h-2 bg-green-500' : 'w-2 h-2 bg-red-500'" class="rounded-full"></div>
          <span class="text-sm text-gray-600">
            {{ dropboxStatus?.connected ? 'Connected' : 'Not Connected' }}
          </span>
        </div>
      </div>

      <!-- Connection Status -->
      <div *ngIf="!dropboxStatus?.connected" class="mb-6 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
        <div class="flex items-center space-x-3">
          <div class="w-8 h-8 bg-yellow-100 rounded-lg flex items-center justify-center">
            <svg class="w-4 h-4 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
            </svg>
          </div>
          <div>
            <h3 class="text-sm font-medium text-yellow-800">Dropbox Not Connected</h3>
            <p class="text-sm text-yellow-700">Connect your Dropbox account to automatically sync and index files.</p>
          </div>
        </div>
        <div class="mt-4">
          <button
            (click)="connectDropbox()"
            [disabled]="isConnecting"
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {{ isConnecting ? 'Connecting...' : 'Connect Dropbox' }}
          </button>
        </div>
      </div>

      <!-- Connected State -->
      <div *ngIf="dropboxStatus?.connected" class="space-y-6">
        <!-- Navigation Tabs -->
        <div class="flex space-x-1 bg-gray-100 p-1 rounded-lg">
          <button
            (click)="switchToPersonal()"
            [class]="currentView === 'personal' ? 'bg-white text-blue-600 shadow-sm' : 'text-gray-600 hover:text-gray-900'"
            class="flex-1 px-3 py-2 text-sm font-medium rounded-md transition-colors"
          >
            📁 Personal Files
          </button>
          <button
            (click)="switchToShared()"
            [class]="currentView === 'shared' ? 'bg-white text-blue-600 shadow-sm' : 'text-gray-600 hover:text-gray-900'"
            class="flex-1 px-3 py-2 text-sm font-medium rounded-md transition-colors"
          >
            👥 Shared Folders
          </button>
        </div>

        <!-- Quick Actions -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <button
          (click)="listFiles()"
          [disabled]="isLoadingFiles"
          class="p-4 bg-gray-50 hover:bg-gray-100 rounded-lg border border-gray-200 transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <div class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg *ngIf="!isLoadingFiles" class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5a2 2 0 012-2h4a2 2 0 012 2v2H8V5z"></path>
              </svg>
              <svg *ngIf="isLoadingFiles" class="w-4 h-4 text-blue-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
              </svg>
            </div>
            <div class="text-left">
              <h3 class="text-sm font-medium text-gray-900">{{ isLoadingFiles ? 'Loading Files...' : 'Browse Files' }}</h3>
              <p class="text-xs text-gray-500">{{ isLoadingFiles ? 'Fetching files from Dropbox...' : 'View files in your Dropbox' }}</p>
            </div>
          </div>
        </button>

          <button
            (click)="scanAndIndex()"
            [disabled]="isLoading || isLoadingFiles"
            class="p-4 bg-gray-50 hover:bg-gray-100 rounded-lg border border-gray-200 transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <div class="flex items-center space-x-3">
              <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
                <svg *ngIf="!isLoading" class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"></path>
                </svg>
                <svg *ngIf="isLoading" class="w-4 h-4 text-green-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
                </svg>
              </div>
              <div class="text-left">
                <h3 class="text-sm font-medium text-gray-900">{{ isLoading ? 'Scanning...' : 'Index Files' }}</h3>
                <p class="text-xs text-gray-500">{{ isLoading ? 'Scanning files for indexing...' : 'Scan and index for search' }}</p>
              </div>
            </div>
          </button>
        </div>

        <!-- Configuration -->
        <div class="bg-gray-50 rounded-lg p-4">
          <h3 class="text-sm font-medium text-gray-900 mb-3">Indexing Configuration</h3>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm text-gray-600 mb-1">Folder Path</label>
              <input
                [(ngModel)]="folderPath"
                type="text"
                placeholder="/ (root folder)"
                class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">Max Files</label>
              <input
                [(ngModel)]="maxFiles"
                type="number"
                min="1"
                max="1000"
                class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
        </div>

        <!-- Loading Files State -->
        <div *ngIf="isLoadingFiles" class="bg-blue-50 border border-blue-200 rounded-lg p-6">
          <div class="flex items-center space-x-4">
            <div class="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-5 h-5 text-blue-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-lg font-medium text-blue-800">Loading Dropbox Files</h3>
              <p class="text-sm text-blue-700">Fetching files from your Dropbox account...</p>
              <div class="mt-2">
                <div class="w-full bg-blue-200 rounded-full h-2">
                  <div class="bg-blue-600 h-2 rounded-full animate-pulse" style="width: 60%"></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- File Tree View -->
        <div *ngIf="showFileTree && files.length > 0 && !isLoadingFiles" class="space-y-4">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="text-sm font-medium text-gray-900">File Structure</h3>
              <p class="text-xs text-gray-500">{{ filteredFiles.length }} supported files for indexing</p>
            </div>
            <button
              (click)="indexAllFiles()"
              [disabled]="isIndexing || filteredFiles.length === 0"
              class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {{ isIndexing ? 'Indexing...' : 'Index Supported Files' }}
            </button>
          </div>
          
          <!-- File Tree Component -->
          <app-file-tree
            [files]="files"
            [supportedFileTypes]="supportedFileTypes"
            (fileSelected)="onFileSelected($event)"
            (folderSelected)="onFolderSelected($event)"
          ></app-file-tree>
        </div>

        <!-- No Files State -->
        <div *ngIf="files.length === 0 && !isLoadingFiles && !error" class="bg-gray-50 border border-gray-200 rounded-lg p-6 text-center">
          <div class="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center mx-auto mb-4">
            <svg class="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5a2 2 0 012-2h4a2 2 0 012 2v2H8V5z"></path>
            </svg>
          </div>
          <h3 class="text-lg font-medium text-gray-900 mb-2">No Files Found</h3>
          <p class="text-sm text-gray-500 mb-4">Click "Browse Files" to load files from your Dropbox account.</p>
          <button
            (click)="listFiles()"
            [disabled]="isLoadingFiles"
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Browse Files
          </button>
        </div>

        <!-- Real-time Progress Indicator -->
        <div *ngIf="isWebSocketConnected" class="mb-2">
          <div class="flex items-center space-x-2 text-xs text-green-600">
            <div class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
            <span>Real-time progress enabled</span>
          </div>
        </div>

        <!-- Indexing Progress -->
        <div *ngIf="isIndexing" class="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div class="flex items-center space-x-3 mb-4">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-blue-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-sm font-medium text-blue-800">Real-time Batch Processing</h3>
              <p class="text-xs text-blue-700">{{ indexingStatus }}</p>
              <p *ngIf="currentFile" class="text-xs text-blue-600 mt-1">
                📄 {{ currentFile }} - {{ currentFileStatus }}
              </p>
            </div>
            <div class="text-sm font-medium text-blue-800">
              {{ indexedFilesCount }} / {{ totalFilesToIndex }}
            </div>
          </div>
          
          <!-- Overall Progress Bar -->
          <div class="mb-3">
            <div class="flex justify-between text-xs text-blue-700 mb-1">
              <span>Overall Progress</span>
              <span>{{ indexingProgress | number:'1.0-0' }}%</span>
            </div>
            <div class="w-full bg-blue-200 rounded-full h-2">
              <div 
                class="bg-blue-600 h-2 rounded-full transition-all duration-300 ease-out"
                [style.width.%]="indexingProgress">
              </div>
            </div>
          </div>
          
          <!-- Batch Progress -->
          <div *ngIf="isBatchProcessing" class="mb-3">
            <div class="flex justify-between text-xs text-blue-700 mb-1">
              <span>Batch {{ currentBatch }} / {{ totalBatches }}</span>
              <span>{{ batchProgress | number:'1.0-0' }}%</span>
            </div>
            <div class="w-full bg-blue-100 rounded-full h-1.5">
              <div 
                class="bg-blue-500 h-1.5 rounded-full transition-all duration-200 ease-out"
                [style.width.%]="batchProgress">
              </div>
            </div>
          </div>
          
          <!-- File Type Info -->
          <div class="text-xs text-blue-600 bg-blue-100 rounded px-2 py-1 inline-block">
            📄 Processing: PDF, DOCX, TXT, MD, HTML, CSV, JSON, XML files only
          </div>
        </div>

        <!-- Indexing Results -->
        <div *ngIf="indexingResults" class="bg-green-50 border border-green-200 rounded-lg p-4">
          <div class="flex items-center space-x-3 mb-3">
            <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
              </svg>
            </div>
            <h3 class="text-sm font-medium text-green-800">Indexing Complete</h3>
          </div>
          <div class="text-sm text-green-700">
            <p>Successfully indexed {{ indexingResults.indexed_files }} of {{ indexingResults.total_files }} files</p>
            <p *ngIf="indexingResults.errors?.length > 0" class="mt-2">
              {{ indexingResults.errors.length }} errors occurred during indexing
            </p>
          </div>
        </div>

        <!-- Error Display -->
        <div *ngIf="error" class="bg-red-50 border border-red-200 rounded-lg p-4">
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
            <div *ngIf="error.includes('expired') || error.includes('invalid')" class="ml-4">
              <button
                (click)="connectDropbox()"
                class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
              >
                Reconnect Dropbox
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Shared Folders View -->
    <div *ngIf="currentView === 'shared'" class="space-y-4">
      <!-- Shared Folders List -->
      <div *ngIf="showSharedFolders && sharedFolders.length > 0" class="space-y-4">
        <div class="flex items-center justify-between">
          <div>
            <h3 class="text-sm font-medium text-gray-900">Shared Folders</h3>
            <p class="text-xs text-gray-500">{{ sharedFolders.length }} shared folders available</p>
          </div>
        </div>
        
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div 
            *ngFor="let folder of sharedFolders" 
            (click)="browseSharedFolder(folder)"
            class="p-4 bg-white border border-gray-200 rounded-lg hover:border-blue-300 hover:shadow-md transition-all cursor-pointer"
          >
            <div class="flex items-center space-x-3">
              <div class="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <svg class="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
                </svg>
              </div>
              <div class="flex-1 min-w-0">
                <h4 class="text-sm font-medium text-gray-900 truncate">{{ folder.name }}</h4>
                <p class="text-xs text-gray-500">{{ folder.access_type }}</p>
                <p *ngIf="folder.owner_display_names?.length > 0" class="text-xs text-gray-400">
                  Shared by: {{ folder.owner_display_names.join(', ') }}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- No Shared Folders State -->
      <div *ngIf="showSharedFolders && sharedFolders.length === 0 && !isLoadingFiles" class="bg-gray-50 border border-gray-200 rounded-lg p-6 text-center">
        <div class="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center mx-auto mb-4">
          <svg class="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path>
          </svg>
        </div>
        <h3 class="text-lg font-medium text-gray-900 mb-2">No Shared Folders</h3>
        <p class="text-sm text-gray-500 mb-4">You don't have access to any shared folders yet.</p>
      </div>

      <!-- Loading Shared Folders State -->
      <div *ngIf="isLoadingFiles && currentView === 'shared'" class="bg-blue-50 border border-blue-200 rounded-lg p-6 text-center">
        <div class="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mx-auto mb-4">
          <svg class="w-6 h-6 text-blue-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
          </svg>
        </div>
        <h3 class="text-lg font-medium text-blue-900 mb-2">Loading Shared Folders</h3>
        <p class="text-sm text-blue-700">Fetching shared folders from Dropbox...</p>
      </div>
    </div>

    <!-- Modal for Dropbox Authorization -->
    <app-modal
      [isVisible]="showAuthModal"
      title="Dropbox Authorization Required"
      message="Please complete the Dropbox authorization in the new window, then refresh this page."
      confirmText="OK"
      [showCancel]="false"
      (confirm)="onModalConfirm()"
      (close)="onModalClose()">
    </app-modal>

    <!-- Modal for File Indexing -->
    <app-modal
      [isVisible]="showIndexModal"
      title="File Indexing"
        [message]="'Indexing ' + (selectedFileForModal?.name || 'file') + '... (Feature coming soon)'"
      confirmText="OK"
      [showCancel]="false"
      (confirm)="onIndexModalConfirm()"
      (close)="onIndexModalClose()">
    </app-modal>
  `
})
export class DropboxIntegrationComponent implements OnInit, OnDestroy {
  dropboxStatus: any = null;
  files: any[] = [];
  indexingResults: any = null;
  error: string = '';
  
  // Configuration
  folderPath: string = '';
  maxFiles: number = 100;
  
  // Loading states
  isConnecting: boolean = false;
  isLoading: boolean = false;
  isIndexing: boolean = false;
  isLoadingFiles: boolean = false;
  
  // Progress tracking
  indexingProgress: number = 0;
  indexingStatus: string = '';
  totalFilesToIndex: number = 0;
  indexedFilesCount: number = 0;
  
  // Batch processing
  currentBatch: number = 0;
  totalBatches: number = 0;
  batchSize: number = 10; // Process 10 files at a time
  isBatchProcessing: boolean = false;
  batchProgress: number = 0;
  
  // File filtering
  supportedFileTypes: string[] = ['pdf', 'docx', 'txt', 'md', 'html', 'csv', 'json', 'xml'];
  filteredFiles: any[] = [];
  
  // Modal state
  showAuthModal: boolean = false;
  showIndexModal: boolean = false;
  selectedFileForModal: any = null;

  // WebSocket and real-time progress
  private websocketSubscription: Subscription | null = null;
  private connectionStatusSubscription: Subscription | null = null;
  realTimeProgress: ProgressUpdate | null = null;
  isWebSocketConnected: boolean = false;
  currentFile: string = '';
  currentFileStatus: string = '';

  // File tree
  selectedFile: FileNode | null = null;
  selectedFolder: FileNode | null = null;
  showFileTree: boolean = false;

  // Shared folders
  sharedFolders: any[] = [];
  selectedSharedFolder: any = null;
  showSharedFolders: boolean = false;
  currentView: 'personal' | 'shared' = 'personal';

  constructor(
    private apiService: ApiService,
    private websocketService: WebSocketService
  ) {}

  ngOnInit() {
    this.checkDropboxStatus();
    this.initializeWebSocket();
  }

  ngOnDestroy() {
    if (this.websocketSubscription) {
      this.websocketSubscription.unsubscribe();
    }
    if (this.connectionStatusSubscription) {
      this.connectionStatusSubscription.unsubscribe();
    }
  }

  private async initializeWebSocket() {
    try {
      // Connect to WebSocket
      const connected = await this.websocketService.connect();
      if (connected) {
        // Subscribe to progress updates
        this.websocketSubscription = this.websocketService.progress$.subscribe(
          (progress: ProgressUpdate | null) => {
            if (progress) {
              this.handleProgressUpdate(progress);
            }
          }
        );

        // Subscribe to connection status
        this.connectionStatusSubscription = this.websocketService.connectionStatus$.subscribe(
          (status: boolean) => {
            this.isWebSocketConnected = status;
          }
        );
      }
    } catch (error) {
      console.error('Failed to initialize WebSocket:', error);
    }
  }

  private handleProgressUpdate(progress: ProgressUpdate) {
    this.realTimeProgress = progress;
    
    switch (progress.type) {
      case 'progress_update':
        this.indexingProgress = progress.overall_progress || 0;
        this.indexedFilesCount = progress.processed_items || 0;
        this.totalFilesToIndex = progress.total_items || 0;
        this.indexingStatus = progress.status_message || '';
        break;
        
      case 'batch_progress':
        this.currentBatch = progress.current_batch || 0;
        this.totalBatches = progress.total_batches || 0;
        this.batchProgress = progress.batch_progress || 0;
        this.indexingStatus = progress.status_message || '';
        break;
        
      case 'file_progress':
        this.currentFile = progress.file_name || '';
        this.currentFileStatus = progress.file_status || '';
        break;
        
      case 'completion':
        this.indexingProgress = 100;
        this.indexingStatus = progress.final_message || 'Completed';
        this.isIndexing = false;
        this.isBatchProcessing = false;
        break;
        
      case 'error':
        this.error = progress.error?.message || 'An error occurred';
        this.indexingStatus = 'Error occurred';
        break;
    }
  }

  async checkDropboxStatus() {
    try {
      this.dropboxStatus = await this.apiService.getDropboxStatus().toPromise();
    } catch (error) {
      console.error('Error checking Dropbox status:', error);
      this.error = 'Failed to check Dropbox status';
    }
  }

  async connectDropbox() {
    this.isConnecting = true;
    this.error = '';
    
    try {
      const authInfo = await this.apiService.getDropboxAuthUrl().toPromise();
      if (authInfo.auth_url) {
        // Open Dropbox auth URL in new window
        window.open(authInfo.auth_url, '_blank');
        // Show modal instead of browser alert
        this.showAuthModal = true;
      }
    } catch (error) {
      console.error('Error connecting to Dropbox:', error);
      this.error = 'Failed to connect to Dropbox';
    } finally {
      this.isConnecting = false;
    }
  }

  async listFiles() {
    console.log('listFiles() method called');
    this.isLoadingFiles = true;
    this.error = '';
    this.files = [];
    this.filteredFiles = [];
    
    try {
      console.log('Calling API with path:', this.folderPath);
      const result = await this.apiService.listDropboxFiles(this.folderPath, true).toPromise();
      console.log('Dropbox list files result:', result);
      
      if (result && result.files) {
        this.files = result.files;
        this.filteredFiles = this.filterSupportedFiles(this.files);
        this.showFileTree = true; // Show file tree when files are loaded
        console.log('Total files loaded:', this.files.length);
        console.log('Supported files for indexing:', this.filteredFiles.length);
      } else if (result && result.error) {
        this.error = result.error;
        console.error('Dropbox API error:', result.error);
      } else {
        console.log('No files found or unexpected response format:', result);
        this.files = [];
        this.filteredFiles = [];
        this.showFileTree = false;
      }
    } catch (error) {
      console.error('Error listing files:', error);
      this.error = 'Failed to list Dropbox files';
    } finally {
      this.isLoadingFiles = false;
    }
  }

  async scanAndIndex() {
    this.isLoading = true;
    this.error = '';
    this.files = [];
    
    try {
      const result = await this.apiService.scanAndIndexDropboxFiles(this.folderPath, this.maxFiles).toPromise();
      console.log('Dropbox scan and index result:', result);
      
      if (result && result.files) {
        this.files = result.files;
        console.log('Files scanned:', this.files.length);
      } else if (result && result.error) {
        this.error = result.error;
        console.error('Dropbox scan error:', result.error);
      } else {
        console.log('No files found or unexpected response format:', result);
        this.files = [];
      }
    } catch (error) {
      console.error('Error scanning files:', error);
      this.error = 'Failed to scan Dropbox files';
    } finally {
      this.isLoading = false;
    }
  }

  async indexAllFiles() {
    this.isIndexing = true;
    this.isBatchProcessing = true;
    this.error = '';
    this.indexingResults = null;
    this.indexingProgress = 0;
    this.indexedFilesCount = 0;
    this.currentBatch = 0;
    this.batchProgress = 0;
    
    // Use filtered files instead of all files
    const filesToProcess = this.filteredFiles.slice(0, this.maxFiles);
    this.totalFilesToIndex = filesToProcess.length;
    this.totalBatches = Math.ceil(filesToProcess.length / this.batchSize);
    
    this.indexingStatus = `Starting batch processing: ${this.totalFilesToIndex} supported files in ${this.totalBatches} batches...`;
    
    try {
      // Get WebSocket session ID for real-time progress
      const sessionId = this.websocketService.getSessionId();
      
      // Call the backend batch processing API with session ID
      const result = await this.apiService.indexDropboxFilesToElasticsearch(
        this.folderPath, 
        this.maxFiles, 
        this.batchSize, 
        this.supportedFileTypes,
        sessionId
      ).toPromise();
      
      this.indexingResults = result;
      
      // Complete the progress
      this.indexingProgress = 100;
      this.indexedFilesCount = this.totalFilesToIndex;
      this.indexingStatus = 'Batch indexing completed successfully!';
      
      if (result.error) {
        this.error = result.error;
        this.indexingStatus = 'Batch indexing completed with errors';
      }
      
    } catch (error) {
      console.error('Error in batch indexing:', error);
      this.error = 'Failed to complete batch indexing';
      this.indexingStatus = 'Batch indexing failed';
    } finally {
      this.isBatchProcessing = false;
      // Keep the progress bar visible for a moment to show completion
      setTimeout(() => {
        this.isIndexing = false;
      }, 3000);
    }
  }



  async indexFile(file: any) {
    // For individual file indexing, we'd need a separate endpoint
    // For now, we'll just show a message
    this.showIndexModal = true;
    this.selectedFileForModal = file;
  }

  onFileSelected(file: FileNode) {
    this.selectedFile = file;
    this.selectedFolder = null;
    console.log('File selected:', file);
  }

  onFolderSelected(folder: FileNode) {
    this.selectedFolder = folder;
    this.selectedFile = null;
    console.log('Folder selected:', folder);
    
    // Update folder path for indexing
    this.folderPath = folder.path;
  }

  async loadSharedFolders() {
    try {
      this.isLoadingFiles = true;
      this.error = '';
      
      const result = await this.apiService.getSharedFolders().toPromise();
      console.log('Shared folders result:', result);
      
      if (result && result.shared_folders) {
        this.sharedFolders = result.shared_folders;
        this.showSharedFolders = true;
        this.currentView = 'shared';
        console.log('Shared folders loaded:', this.sharedFolders.length);
      } else if (result && result.error) {
        this.error = result.error;
        console.error('Error loading shared folders:', result.error);
        
        // Check if it's a token expiration error
        if (result.error.includes('expired_access_token') || result.error.includes('invalid_access_token')) {
          this.error = 'Your Dropbox access token has expired. Please reconnect to Dropbox to continue.';
        }
      } else {
        console.log('No shared folders found');
        this.sharedFolders = [];
        this.showSharedFolders = false;
      }
    } catch (error) {
      console.error('Error loading shared folders:', error);
      this.error = 'Failed to load shared folders';
    } finally {
      this.isLoadingFiles = false;
    }
  }

  async browseSharedFolder(sharedFolder: any) {
    try {
      this.isLoadingFiles = true;
      this.error = '';
      this.selectedSharedFolder = sharedFolder;
      
      const result = await this.apiService.listSharedFolderFiles(sharedFolder.id, '/').toPromise();
      console.log('Shared folder files result:', result);
      
      if (result && result.files) {
        this.files = result.files;
        this.filteredFiles = this.filterSupportedFiles(this.files);
        this.showFileTree = true;
        console.log('Shared folder files loaded:', this.files.length);
        console.log('Supported files for indexing:', this.filteredFiles.length);
      } else if (result && result.error) {
        this.error = result.error;
        console.error('Error loading shared folder files:', result.error);
      } else {
        console.log('No files found in shared folder');
        this.files = [];
        this.filteredFiles = [];
        this.showFileTree = false;
      }
    } catch (error) {
      console.error('Error loading shared folder files:', error);
      this.error = 'Failed to load shared folder files';
    } finally {
      this.isLoadingFiles = false;
    }
  }

  switchToPersonal() {
    this.currentView = 'personal';
    this.showSharedFolders = false;
    this.selectedSharedFolder = null;
    this.files = [];
    this.filteredFiles = [];
    this.showFileTree = false;
  }

  switchToShared() {
    this.currentView = 'shared';
    this.loadSharedFolders();
  }

  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  filterSupportedFiles(files: any[]): any[] {
    return files.filter(file => {
      const extension = file.name.split('.').pop()?.toLowerCase();
      return extension && this.supportedFileTypes.includes(extension);
    });
  }

  getFileTypeIcon(fileType: string): string {
    const type = fileType?.toLowerCase();
    switch (type) {
      case 'pdf': return '📄';
      case 'docx': return '📝';
      case 'txt': return '📄';
      case 'md': return '📝';
      case 'html': return '🌐';
      case 'csv': return '📊';
      case 'json': return '🔧';
      case 'xml': return '🔧';
      default: return '📄';
    }
  }

  onModalConfirm() {
    this.showAuthModal = false;
    // Optionally refresh the page or check status
    this.checkDropboxStatus();
  }

  onModalClose() {
    this.showAuthModal = false;
  }

  onIndexModalConfirm() {
    this.showIndexModal = false;
    this.selectedFileForModal = null;
  }

  onIndexModalClose() {
    this.showIndexModal = false;
    this.selectedFileForModal = null;
  }
}

