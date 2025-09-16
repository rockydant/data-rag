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
  selector: 'app-dropbox-unified',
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

      <!-- Configuration Section -->
      <div class="mb-8">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-md font-medium text-gray-900">Configuration</h3>
          <div class="flex items-center space-x-2">
            <div [ngClass]="dropboxConfig?.is_active ? 'w-2 h-2 bg-green-500' : 'w-2 h-2 bg-red-500'" class="rounded-full"></div>
            <span class="text-xs text-gray-600">
              {{ dropboxConfig?.is_active ? 'Configured' : 'Not Configured' }}
            </span>
          </div>
        </div>

        <!-- Loading Indicator -->
        <div *ngIf="isLoadingConfig" class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
          <div class="flex items-center space-x-3">
            <div class="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600"></div>
            <span class="text-blue-700 text-sm font-medium">Loading Dropbox configuration...</span>
          </div>
        </div>

        <!-- Configuration Form -->
        <div class="bg-gray-50 rounded-lg p-4 space-y-4" [class.opacity-50]="isLoadingConfig">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-2">
                Dropbox App Key
              </label>
              <input
                [(ngModel)]="configForm.app_key"
                type="text"
                placeholder="Enter your Dropbox App Key"
                class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                [disabled]="isLoading || isLoadingConfig"
              />
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-2">
                Dropbox App Secret
              </label>
              <input
                [(ngModel)]="configForm.app_secret"
                type="password"
                placeholder="Enter your Dropbox App Secret"
                class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                [disabled]="isLoading || isLoadingConfig"
              />
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">
              Redirect URI
            </label>
            <input
              [(ngModel)]="configForm.redirect_uri"
              type="text"
              placeholder="http://localhost:8081/api/dropbox/callback"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
              [disabled]="isLoading || isLoadingConfig"
            />
          </div>

          <div class="flex items-center space-x-3">
            <button
              (click)="saveConfig()"
              [disabled]="!configForm.app_key || !configForm.app_secret || isLoading || isLoadingConfig"
              class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
            >
              {{ isLoading ? 'Saving...' : 'Save Configuration' }}
            </button>
            
            <button
              (click)="loadConfig()"
              [disabled]="isLoading || isLoadingConfig"
              class="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 disabled:opacity-50 text-sm"
            >
              Load Current
            </button>
            
            <button
              (click)="deleteConfig()"
              [disabled]="isLoading || isLoadingConfig"
              class="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 disabled:opacity-50 text-sm"
            >
              Delete Config
            </button>
          </div>
        </div>

        <!-- Current Configuration Info -->
        <div *ngIf="dropboxConfig?.is_active" class="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
          <div class="flex items-center space-x-3 mb-3">
            <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
              </svg>
            </div>
            <h3 class="text-sm font-medium text-green-800">Configuration Active</h3>
          </div>
          <div class="text-sm text-green-700 space-y-1">
            <p><strong>App Key:</strong> {{ dropboxConfig.app_key }}</p>
            <p *ngIf="dropboxConfig.account_name"><strong>Connected Account:</strong> {{ dropboxConfig.account_name }}</p>
            <p *ngIf="dropboxConfig.account_email"><strong>Email:</strong> {{ dropboxConfig.account_email }}</p>
            <p *ngIf="dropboxConfig.updated_at"><strong>Last Updated:</strong> {{ dropboxConfig.updated_at | date:'medium' }}</p>
          </div>
        </div>
      </div>

      <!-- Connection Section -->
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
            [disabled]="isConnecting || isLoadingConfig"
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {{ isConnecting ? 'Connecting...' : 'Connect Dropbox' }}
          </button>
        </div>
      </div>

      <!-- Connected State - Operations -->
      <div *ngIf="dropboxStatus?.connected" class="space-y-6">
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

        <!-- Indexing Configuration -->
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
            📄 Processing: Documents (PDF, DOCX, DOC, TXT, MD, HTML, RTF), Spreadsheets (CSV, XLSX, XLS), Data (JSON, XML, YAML), Code (PY, JS, TS, CSS, SQL, JAVA, PHP, GO, etc.) - 40+ file types supported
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
      </div>

      <!-- Setup Instructions -->
      <div class="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <h3 class="text-sm font-medium text-blue-800 mb-2">Setup Instructions</h3>
        <div class="text-sm text-blue-700 space-y-2">
          <p>1. Go to <a href="https://www.dropbox.com/developers/apps" target="_blank" class="underline">Dropbox App Console</a></p>
          <p>2. Create a new app with "Scoped access" and "Full Dropbox" permissions</p>
          <p>3. Copy your App Key and App Secret to the configuration fields above</p>
          <p>4. Set the Redirect URI in your Dropbox app settings to: <code class="bg-blue-100 px-1 rounded">http://localhost:8081/api/dropbox/callback</code></p>
          <p>5. Save the configuration and then use the "Connect Dropbox" button to authorize</p>
        </div>
      </div>

      <!-- Error Display -->
      <div *ngIf="error" class="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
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

      <!-- Success Message -->
      <div *ngIf="successMessage" class="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
        <div class="flex items-center space-x-3">
          <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
            <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
            </svg>
          </div>
          <div>
            <h3 class="text-sm font-medium text-green-800">Success</h3>
            <p class="text-sm text-green-700">{{ successMessage }}</p>
          </div>
        </div>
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
      [message]="getIndexingModalMessage()"
      [confirmText]="isLoading ? 'Indexing...' : (selectedFileForModal?.isIndexed ? 'Re-index File' : 'Index File')"
      [showCancel]="!isLoading"
      cancelText="Cancel"
      (confirm)="indexSingleFile(selectedFileForModal!)"
      (close)="onIndexModalClose()">
    </app-modal>
  `,
  styles: []
})
export class DropboxUnifiedComponent implements OnInit, OnDestroy {
  // Configuration properties
  dropboxConfig: any = null;
  configForm = {
    app_key: '',
    app_secret: '',
    redirect_uri: 'http://localhost:8081/api/dropbox/callback'
  };
  
  // Status properties
  dropboxStatus: any = null;
  isLoading = false;
  isLoadingConfig = true; // Loading state for initial configuration load
  error = '';
  successMessage = '';
  
  // File operations properties
  files: FileNode[] = [];
  filteredFiles: FileNode[] = [];
  showFileTree = false;
  isLoadingFiles = false;
  isIndexing = false;
  isConnecting = false;
  indexedFiles: Set<string> = new Set(); // Track which files are already indexed
  
  // Indexing configuration
  folderPath = '/';
  maxFiles = 100;
  
  // Progress tracking
  indexingProgress = 0;
  indexingStatus = '';
  currentFile = '';
  currentFileStatus = '';
  indexedFilesCount = 0;
  totalFilesToIndex = 0;
  isBatchProcessing = false;
  currentBatch = 0;
  totalBatches = 0;
  batchProgress = 0;
  indexingResults: any = null;
  
  // WebSocket
  isWebSocketConnected = false;
  private websocketSubscription: Subscription | null = null;
  
  // Modals
  showAuthModal = false;
  showIndexModal = false;
  selectedFileForModal: FileNode | null = null;
  
  // File types - expanded list to match backend capabilities
  supportedFileTypes = [
    '.pdf', '.txt', '.md', '.docx', '.doc', '.html', '.htm', '.csv', '.xlsx', '.xls', 
    '.json', '.xml', '.yaml', '.yml', '.rtf', '.py', '.js', '.ts', '.css', '.scss',
    '.sql', '.sh', '.bash', '.cpp', '.c', '.java', '.php', '.rb', '.go', '.rs',
    '.swift', '.kt', '.scala', '.r', '.m', '.png', '.jpg', '.jpeg', '.gif', '.bmp', 
    '.tiff', '.webp'
  ];

  constructor(
    private apiService: ApiService,
    private websocketService: WebSocketService
  ) {}

  async ngOnInit() {
    console.log('🚀 DropboxUnifiedComponent ngOnInit started');
    
    this.loadConfig();
    await this.loadDropboxStatus();
    this.setupWebSocket();
    
    console.log('🔍 Dropbox status after load:', this.dropboxStatus);
    
    // Try to restore file tree state first
    const stateRestored = this.restoreFileTreeState();
    console.log('🔍 State restored:', stateRestored);
    
    // Auto-load files and check indexing status if Dropbox is connected
    if (!stateRestored) {
      console.log('🔄 Calling autoLoadFilesIfConnected...');
      await this.autoLoadFilesIfConnected();
    } else {
      console.log('✅ Using restored state, skipping auto-load');
    }
    
    console.log('🏁 DropboxUnifiedComponent ngOnInit completed');
  }

  ngOnDestroy() {
    if (this.websocketSubscription) {
      this.websocketSubscription.unsubscribe();
    }
  }

  // Configuration methods
  async loadConfig() {
    this.isLoadingConfig = true;
    try {
      const result = await this.apiService.getDropboxConfig().toPromise();
      // The API returns the config directly, not wrapped in a success object
      this.dropboxConfig = result;
      this.configForm = {
        app_key: result?.app_key || '',
        app_secret: result?.app_secret || '',
        redirect_uri: result?.redirect_uri || 'http://localhost:8081/api/dropbox/callback'
      };
      console.log('Dropbox config loaded:', result);
      
      // Also check the connection status
      await this.checkConnectionStatus();
    } catch (error) {
      console.error('Error loading Dropbox config:', error);
    } finally {
      this.isLoadingConfig = false;
    }
  }

  async checkConnectionStatus() {
    try {
      const statusResult = await this.apiService.getDropboxStatus().toPromise();
      console.log('Dropbox status loaded:', statusResult);
      
      // Update the UI based on the status
      if (statusResult.status) {
        this.dropboxStatus = statusResult.status;
        // Update the config to reflect the connection status
        if (this.dropboxConfig) {
          this.dropboxConfig.is_active = statusResult.status.connected;
        }
        
        // Auto-load files if connected
        if (statusResult.status.connected && this.files.length === 0) {
          await this.autoLoadFilesIfConnected();
        }
      }
    } catch (error) {
      console.error('Error checking Dropbox status:', error);
    }
  }

  async autoLoadFilesIfConnected() {
    console.log('🔍 autoLoadFilesIfConnected called:', {
      connected: this.dropboxStatus?.connected,
      filesLength: this.files.length,
      isLoadingFiles: this.isLoadingFiles
    });
    
    // Only auto-load if Dropbox is connected and we don't have files loaded yet
    if (this.dropboxStatus?.connected && this.files.length === 0 && !this.isLoadingFiles) {
      console.log('🔄 Auto-loading Dropbox files on page load...');
      await this.listFiles();
    } else if (this.dropboxStatus?.connected && this.files.length > 0) {
      // If files are already loaded, just refresh the indexing status
      console.log('🔄 Refreshing indexing status on page load...');
      await this.checkIndexingStatus();
    } else {
      console.log('❌ Not auto-loading files:', {
        reason: !this.dropboxStatus?.connected ? 'Dropbox not connected' : 
                this.files.length > 0 ? 'Files already loaded' : 
                this.isLoadingFiles ? 'Already loading' : 'Unknown'
      });
    }
  }

  private saveFileTreeState() {
    if (this.files.length > 0) {
      localStorage.setItem('dropbox_files_state', JSON.stringify({
        files: this.files,
        filteredFiles: this.filteredFiles,
        showFileTree: this.showFileTree,
        indexedFiles: Array.from(this.indexedFiles)
      }));
    }
  }

  private restoreFileTreeState() {
    try {
      const savedState = localStorage.getItem('dropbox_files_state');
      console.log('🔍 Checking localStorage for saved state:', savedState ? 'Found' : 'Not found');
      
      if (savedState) {
        const state = JSON.parse(savedState);
        this.files = state.files || [];
        this.filteredFiles = state.filteredFiles || [];
        this.showFileTree = state.showFileTree || false;
        this.indexedFiles = new Set(state.indexedFiles || []);
        
        // Update file nodes with indexing status
        this.updateFileNodesWithIndexingStatus();
        
        console.log('✅ Restored file tree state from localStorage:', {
          filesCount: this.files.length,
          filteredCount: this.filteredFiles.length,
          showFileTree: this.showFileTree,
          indexedCount: this.indexedFiles.size
        });
        return true;
      }
    } catch (error) {
      console.error('Error restoring file tree state:', error);
    }
    console.log('❌ No saved state found in localStorage');
    return false;
  }

  async saveConfig() {
    console.log('🔄 Starting saveConfig...', this.configForm);
    this.isLoading = true;
    this.error = '';
    this.successMessage = '';

    try {
      const result = await this.apiService.saveDropboxConfig(this.configForm).toPromise();
      console.log('📥 Save config API response:', result);
      
      if (result.message) {
        console.log('✅ Success - message found:', result.message);
        this.successMessage = 'Configuration saved successfully!';
        await this.loadConfig();
      } else {
        console.log('❌ No message in response:', result);
        this.error = result.message || 'Failed to save configuration';
      }
    } catch (error) {
      console.error('💥 Error saving Dropbox config:', error);
      this.error = 'Error saving configuration';
    } finally {
      this.isLoading = false;
      console.log('🏁 Save config completed');
    }
  }

  async deleteConfig() {
    if (!confirm('Are you sure you want to delete the Dropbox configuration?')) {
      return;
    }

    this.isLoading = true;
    this.error = '';
    this.successMessage = '';

    try {
      const result = await this.apiService.deleteDropboxConfig().toPromise();
      if (result.message) {
        this.successMessage = 'Configuration deleted successfully!';
        this.dropboxConfig = null;
        this.configForm = {
          app_key: '',
          app_secret: '',
          redirect_uri: 'http://localhost:8081/api/dropbox/callback'
        };
      } else {
        this.error = result.message || 'Failed to delete configuration';
      }
    } catch (error) {
      this.error = 'Error deleting configuration';
      console.error('Error deleting Dropbox config:', error);
    } finally {
      this.isLoading = false;
    }
  }

  // Dropbox status methods
  async loadDropboxStatus() {
    try {
      console.log('🔄 Loading Dropbox status...');
      const result = await this.apiService.getDropboxStatus().toPromise();
      // The API returns the status directly, not wrapped in a success object
      this.dropboxStatus = result;
      console.log('📥 Dropbox status API response:', result);
      console.log('✅ Dropbox status set:', this.dropboxStatus);
    } catch (error) {
      console.error('💥 Error loading Dropbox status:', error);
      this.dropboxStatus = null;
    }
  }

  // Connection methods
  async connectDropbox() {
    console.log('🔗 Starting connectDropbox...');
    this.isConnecting = true;
    this.error = '';

    try {
      const result = await this.apiService.getDropboxAuthUrl().toPromise();
      console.log('📥 Connect Dropbox API response:', result);
      
      if (result.auth_url && result.auth_url.auth_url) {
        console.log('✅ Auth URL found, opening window:', result.auth_url.auth_url);
        this.showAuthModal = true;
        const authWindow = window.open(result.auth_url.auth_url, '_blank');
        
        // Start polling for status updates after OAuth window opens
        this.startStatusPolling();
      } else {
        console.log('❌ No auth_url in response:', result);
        this.error = result.message || 'Failed to initiate Dropbox connection';
      }
    } catch (error) {
      console.error('💥 Error connecting to Dropbox:', error);
      this.error = 'Error connecting to Dropbox';
    } finally {
      this.isConnecting = false;
      console.log('🏁 Connect Dropbox completed');
    }
  }

  startStatusPolling() {
    // Poll for status updates every 2 seconds for up to 2 minutes
    let pollCount = 0;
    const maxPolls = 60; // 2 minutes at 2-second intervals
    
    const pollInterval = setInterval(async () => {
      pollCount++;
      console.log(`🔄 Polling for Dropbox status update (${pollCount}/${maxPolls})`);
      
      try {
        await this.checkConnectionStatus();
        
        // If connected, stop polling
        if (this.dropboxStatus?.connected) {
          console.log('✅ Dropbox connected! Stopping polling.');
          clearInterval(pollInterval);
          this.showAuthModal = false;
          return;
        }
        
        // Stop polling after max attempts
        if (pollCount >= maxPolls) {
          console.log('⏰ Polling timeout reached. Stopping.');
          clearInterval(pollInterval);
          this.showAuthModal = false;
        }
      } catch (error) {
        console.error('Error during status polling:', error);
      }
    }, 2000); // Poll every 2 seconds
  }

  // File operations methods
  async listFiles() {
    console.log('📁 Starting listFiles...');
    this.isLoadingFiles = true;
    this.error = '';

    try {
      const result = await this.apiService.listDropboxFiles().toPromise();
      console.log('📥 List files API response:', result);
      
      // The API returns an object with a 'files' property containing the array
      if (result && result.files && Array.isArray(result.files)) {
        console.log('✅ Files found, converting to file nodes');
        this.files = this.convertToFileNodes(result.files);
        this.filteredFiles = this.filterSupportedFiles(this.files);
        this.showFileTree = true;
        console.log('📊 Converted files:', this.files.length, 'Filtered files:', this.filteredFiles.length);
        
        // Check indexing status for all filtered files
        await this.checkIndexingStatus();
        
        // Save the file tree state to localStorage
        this.saveFileTreeState();
      } else {
        console.log('❌ No files array in response:', result);
        this.error = 'No files found';
      }
    } catch (error) {
      console.error('💥 Error loading Dropbox files:', error);
      this.error = 'Error loading files';
    } finally {
      this.isLoadingFiles = false;
      console.log('🏁 List files completed');
    }
  }

  async checkIndexingStatus() {
    if (this.filteredFiles.length === 0) return;
    
    try {
      console.log('🔍 Checking indexing status for', this.filteredFiles.length, 'files');
      
      // Get all file paths from filtered files
      const filePaths = this.getAllFilePaths(this.filteredFiles);
      
      if (filePaths.length === 0) return;
      
      // Check which files are already indexed
      const result = await this.apiService.checkDropboxIndexedFiles(filePaths).toPromise();
      
      if (result.success) {
        // Update the indexed files set
        this.indexedFiles.clear();
        result.indexed_files.forEach((path: string) => {
          this.indexedFiles.add(path);
        });
        
        console.log('✅ Indexing status updated:', result.total_indexed, 'of', result.total_checked, 'files indexed');
        
        // Update file nodes with indexing status
        this.updateFileNodesWithIndexingStatus();
        
        // Save the updated state
        this.saveFileTreeState();
      } else {
        console.log('❌ Failed to check indexing status:', result.error);
      }
    } catch (error) {
      console.error('💥 Error checking indexing status:', error);
    }
  }

  private getAllFilePaths(files: FileNode[]): string[] {
    const paths: string[] = [];
    
    for (const file of files) {
      if (file.type === 'file' && file.path) {
        paths.push(file.path);
      } else if (file.type === 'folder' && file.children) {
        paths.push(...this.getAllFilePaths(file.children));
      }
    }
    
    return paths;
  }

  private updateFileNodesWithIndexingStatus() {
    this.updateFileNodeIndexingStatus(this.files);
    this.updateFileNodeIndexingStatus(this.filteredFiles);
  }

  private updateFileNodeIndexingStatus(files: FileNode[]) {
    for (const file of files) {
      if (file.type === 'file') {
        file.isIndexed = this.indexedFiles.has(file.path);
      } else if (file.type === 'folder' && file.children) {
        this.updateFileNodeIndexingStatus(file.children);
      }
    }
  }

  async scanAndIndex() {
    this.isLoading = true;
    this.error = '';
    this.indexingProgress = 0;
    this.indexingStatus = 'Starting scan...';

    try {
      const result = await this.apiService.scanAndIndexDropboxFiles(this.folderPath, this.maxFiles).toPromise();

      if (result.success) {
        this.indexingStatus = 'Scan initiated successfully';
        this.isLoading = false;
      } else {
        this.error = result.message || 'Failed to start scan';
        this.isLoading = false;
      }
    } catch (error) {
      this.error = 'Error starting scan';
      this.isLoading = false;
      console.error('Error scanning Dropbox:', error);
    }
  }

  async indexAllFiles() {
    if (this.filteredFiles.length === 0) {
      this.error = 'No files to index';
      return;
    }

    this.isIndexing = true;
    this.error = '';
    this.indexingProgress = 0;
    this.indexedFilesCount = 0;
    this.totalFilesToIndex = this.filteredFiles.length;
    this.indexingStatus = 'Starting batch indexing...';

    // Generate unique session ID
    const sessionId = `dropbox_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    try {
      // Start batch indexing
      const result = await this.apiService.indexDropboxBatch(
        this.filteredFiles.map(file => file.path),
        Math.floor(Math.random() * 10000),
        sessionId
      ).toPromise();

      if (result.message && result.session_id) {
        this.indexingStatus = result.message;
        
        // Start polling for progress updates
        this.startProgressPolling(sessionId);
      } else {
        this.error = result.error || 'Failed to start batch indexing';
        this.isIndexing = false;
      }
    } catch (error) {
      this.error = 'Error starting batch indexing';
      this.isIndexing = false;
      console.error('Error indexing Dropbox files:', error);
    }
  }

  private startProgressPolling(sessionId: string) {
    const pollInterval = setInterval(async () => {
      try {
        const progress = await this.apiService.getProgress(sessionId).toPromise();
        
        if (progress.status === 'completed') {
          // Indexing completed
          this.indexingProgress = 100;
          this.indexedFilesCount = progress.indexed_files || this.totalFilesToIndex;
          this.indexingStatus = progress.message;
          this.isIndexing = false;
          clearInterval(pollInterval);
          
          // Show completion message
          console.log('✅ Dropbox indexing completed:', progress);
        } else if (progress.status === 'error') {
          // Indexing failed
          this.error = progress.message || 'Indexing failed';
          this.isIndexing = false;
          clearInterval(pollInterval);
        } else if (progress.status === 'processing' || progress.status === 'starting') {
          // Update progress
          this.indexingProgress = progress.overall_progress || 0;
          this.indexedFilesCount = progress.processed_items || 0;
          this.indexingStatus = progress.message || 'Processing...';
          
          if (progress.current_file) {
            this.indexingStatus += ` (${progress.current_file})`;
          }
        }
      } catch (error) {
        console.error('Error polling progress:', error);
        // Continue polling even if there's an error
      }
    }, 1000); // Poll every second

    // Stop polling after 10 minutes to prevent infinite polling
    setTimeout(() => {
      clearInterval(pollInterval);
      if (this.isIndexing) {
        this.error = 'Indexing timed out';
        this.isIndexing = false;
      }
    }, 600000); // 10 minutes
  }

  // WebSocket setup
  private setupWebSocket() {
    this.websocketSubscription = this.websocketService.progress$.subscribe({
      next: (update: ProgressUpdate | null) => {
        if (update) {
          this.handleProgressUpdate(update);
        }
      },
      error: (error: any) => {
        console.error('WebSocket error:', error);
      }
    });

    this.isWebSocketConnected = this.websocketService.getConnectionStatus();
  }

  private handleProgressUpdate(update: ProgressUpdate) {
    if (update.type === 'progress_update' || update.type === 'batch_progress' || update.type === 'file_progress') {
      this.indexingProgress = update.overall_progress || 0;
      this.indexingStatus = update.message || 'Processing...';
      
      if (update.processed_items !== undefined) {
        this.indexedFilesCount = update.processed_items;
      }
      
      if (update.total_items !== undefined) {
        this.totalFilesToIndex = update.total_items;
      }
      
      if (update.type === 'batch_progress') {
        this.isBatchProcessing = true;
        this.currentBatch = update.current_batch || 0;
        this.totalBatches = update.total_batches || 0;
        this.batchProgress = update.batch_progress || 0;
      }
      
      if (update.file_name) {
        this.currentFile = update.file_name;
        this.currentFileStatus = update.file_status || 'Processing';
      }
    } else if (update.type === 'completion') {
      this.isIndexing = false;
      this.indexingResults = {
        indexed_files: this.indexedFilesCount,
        total_files: this.totalFilesToIndex
      };
    }
  }

  // File tree methods
  private convertToFileNodes(files: any[]): FileNode[] {
    return files.map(file => ({
      id: file.path || file.name,
      name: file.name,
      path: file.path,
      type: file.file_type === 'folder' ? 'folder' : 'file',
      size: file.size,
      modified: file.modified,
      fileType: file.file_type, // Preserve the file_type from API
      children: file.children ? this.convertToFileNodes(file.children) : []
    }));
  }

  private filterSupportedFiles(files: FileNode[]): FileNode[] {
    const filtered: FileNode[] = [];
    
    for (const file of files) {
      if (file.type === 'folder') {
        const filteredChildren = this.filterSupportedFiles(file.children || []);
        if (filteredChildren.length > 0) {
          filtered.push({
            ...file,
            children: filteredChildren
          });
        }
      } else {
        // Try both fileType from API and extension from filename
        const apiFileType = file.fileType ? `.${file.fileType.toLowerCase()}` : null;
        const extension = '.' + file.name.split('.').pop()?.toLowerCase();
        
        const isSupported = this.supportedFileTypes.includes(extension) || 
                           (apiFileType && this.supportedFileTypes.includes(apiFileType));
        
        if (isSupported) {
          console.log('✅ Supported file:', file.name, 'Type:', file.fileType, 'Extension:', extension);
          filtered.push(file);
        } else {
          console.log('❌ Unsupported file:', file.name, 'Type:', file.fileType, 'Extension:', extension);
        }
      }
    }
    
    return filtered;
  }

  onFileSelected(file: FileNode) {
    this.selectedFileForModal = file;
    this.showIndexModal = true;
  }

  async indexSingleFile(file: FileNode) {
    if (!file || !file.path) {
      this.error = 'Invalid file selected';
      return;
    }

    this.isLoading = true;
    this.error = '';
    this.successMessage = '';

    try {
      console.log('🔄 Indexing single file:', file.name, file.path);
      
      const result = await this.apiService.indexSingleDropboxFile(file.path).toPromise();
      console.log('📥 Single file indexing result:', result);
      
      if (result.success) {
        this.successMessage = `Successfully indexed "${file.name}"`;
        console.log('✅ File indexed successfully:', result);
        
        // Mark the file as indexed
        this.indexedFiles.add(file.path);
        file.isIndexed = true;
        
        // Close the modal
        this.showIndexModal = false;
        this.selectedFileForModal = null;
        
        // Update the file tree to show the new indexing status
        this.updateFileNodesWithIndexingStatus();
      } else {
        this.error = result.error || `Failed to index "${file.name}"`;
        console.log('❌ File indexing failed:', result);
      }
    } catch (error) {
      this.error = `Error indexing "${file.name}": ${error}`;
      console.error('💥 Error indexing single file:', error);
    } finally {
      this.isLoading = false;
    }
  }

  onFolderSelected(folder: FileNode) {
    console.log('Folder selected:', folder);
  }

  // Modal methods
  onModalConfirm() {
    this.showAuthModal = false;
    // Refresh status after authorization
    setTimeout(() => {
      this.loadDropboxStatus();
    }, 1000);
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

  getIndexingModalMessage(): string {
    if (!this.selectedFileForModal) return 'Do you want to index this file?';
    
    const fileName = this.selectedFileForModal.name;
    if (this.selectedFileForModal.isIndexed) {
      return `"${fileName}" is already indexed. Do you want to re-index it to update the content?`;
    } else {
      return `Do you want to index "${fileName}" to make it searchable?`;
    }
  }
}
