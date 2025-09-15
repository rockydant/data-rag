import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ApiService } from '../../services/api.service';

interface CleanupResult {
  success: boolean;
  message: string;
  docker_images_removed: number;
  docker_containers_removed: number;
  docker_volumes_removed: number;
  docker_networks_removed: number;
  temp_files_removed: number;
  temp_directories_removed: number;
  space_freed_mb: number;
  errors: string[];
}

interface SearchCacheCleanupResult {
  elasticsearch_cleared: boolean;
  vespa_cleared: boolean;
  redis_cleared: boolean;
  langchain_cleared: boolean;
  message: string;
  errors: string[];
}

@Component({
  selector: 'app-system-cleanup',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="p-8">
      <!-- Header -->
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-2xl font-bold text-gray-900">System Cleanup</h2>
          <p class="text-gray-600 mt-1">Clean up temporary files, Docker images, and containers to free disk space</p>
        </div>
        <div class="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
          <svg class="w-6 h-6 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
          </svg>
        </div>
      </div>

      <!-- Cleanup Actions -->
      <div class="space-y-6">
        <!-- Main Cleanup Button -->
        <div class="bg-gradient-to-r from-orange-50 to-red-50 border border-orange-200 rounded-xl p-6">
          <div class="flex items-center justify-between">
            <div class="flex-1">
              <h3 class="text-lg font-semibold text-gray-900 mb-2">🧹 Complete System Cleanup</h3>
              <p class="text-gray-600 text-sm mb-4">
                Removes unused Docker images, containers, volumes, and temporary files. This operation may take a few minutes.
              </p>
              <div class="flex flex-wrap gap-2 text-xs text-gray-500">
                <span class="bg-white px-2 py-1 rounded-full">🐳 Docker Images</span>
                <span class="bg-white px-2 py-1 rounded-full">📦 Containers</span>
                <span class="bg-white px-2 py-1 rounded-full">💾 Volumes</span>
                <span class="bg-white px-2 py-1 rounded-full">🗂️ Temp Files</span>
                <span class="bg-white px-2 py-1 rounded-full">📝 Log Files</span>
              </div>
            </div>
            <button
              (click)="performCleanup()"
              [disabled]="isCleaning"
              class="ml-6 px-6 py-3 bg-orange-600 text-white rounded-lg hover:bg-orange-700 focus:outline-none focus:ring-2 focus:ring-orange-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
              <div class="flex items-center space-x-2">
                <svg *ngIf="!isCleaning" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                </svg>
                <svg *ngIf="isCleaning" class="w-5 h-5 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
                </svg>
                <span>{{ isCleaning ? 'Cleaning...' : 'Start Cleanup' }}</span>
              </div>
            </button>
          </div>
        </div>

        <!-- Search and Cache Cleanup Button -->
        <div class="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-6">
          <div class="flex items-center justify-between">
            <div class="flex-1">
              <h3 class="text-lg font-semibold text-gray-900 mb-2">🔍 Search & Cache Cleanup</h3>
              <p class="text-gray-600 text-sm mb-4">
                Clears all indexed documents and cached data from Elasticsearch, Vespa, Redis, and LangChain. Perfect for clean testing.
              </p>
              <div class="flex flex-wrap gap-2 text-xs text-gray-500">
                <span class="bg-white px-2 py-1 rounded-full">🔍 Elasticsearch</span>
                <span class="bg-white px-2 py-1 rounded-full">📊 Vespa</span>
                <span class="bg-white px-2 py-1 rounded-full">⚡ Redis</span>
                <span class="bg-white px-2 py-1 rounded-full">🧠 LangChain</span>
              </div>
            </div>
            <button
              (click)="performSearchCacheCleanup()"
              [disabled]="isSearchCacheCleaning"
              class="ml-6 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
              <div class="flex items-center space-x-2">
                <svg *ngIf="!isSearchCacheCleaning" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                </svg>
                <svg *ngIf="isSearchCacheCleaning" class="w-5 h-5 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
                </svg>
                <span>{{ isSearchCacheCleaning ? 'Cleaning...' : 'Clear Search & Cache' }}</span>
              </div>
            </button>
          </div>
        </div>

        <!-- Cleanup Progress -->
        <div *ngIf="isCleaning" class="bg-blue-50 border border-blue-200 rounded-xl p-6">
          <div class="flex items-center space-x-3 mb-4">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-blue-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-sm font-medium text-blue-800">System Cleanup in Progress</h3>
              <p class="text-sm text-blue-600">Please wait while we clean up your system...</p>
            </div>
          </div>
          
          <div class="space-y-2 text-sm text-blue-700">
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
              <span>Cleaning Docker system...</span>
            </div>
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-300 rounded-full"></div>
              <span>Removing temporary files...</span>
            </div>
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-300 rounded-full"></div>
              <span>Cleaning up log files...</span>
            </div>
          </div>
        </div>

        <!-- Search Cache Cleanup Progress -->
        <div *ngIf="isSearchCacheCleaning" class="bg-blue-50 border border-blue-200 rounded-xl p-6">
          <div class="flex items-center space-x-3 mb-4">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-4 h-4 text-blue-600 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-sm font-medium text-blue-800">Search & Cache Cleanup in Progress</h3>
              <p class="text-sm text-blue-600">Clearing indexed documents and cached data...</p>
            </div>
          </div>
          
          <div class="space-y-2 text-sm text-blue-700">
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
              <span>Clearing Elasticsearch indices...</span>
            </div>
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-300 rounded-full"></div>
              <span>Clearing Vespa documents...</span>
            </div>
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-300 rounded-full"></div>
              <span>Clearing Redis cache...</span>
            </div>
            <div class="flex items-center space-x-2">
              <div class="w-2 h-2 bg-blue-300 rounded-full"></div>
              <span>Clearing LangChain vector store...</span>
            </div>
          </div>
        </div>

        <!-- Cleanup Results -->
        <div *ngIf="cleanupResult" class="space-y-4">
          <!-- Success Message -->
          <div *ngIf="cleanupResult.success" class="bg-green-50 border border-green-200 rounded-xl p-6">
            <div class="flex items-center space-x-3 mb-4">
              <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
                <svg class="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
                </svg>
              </div>
              <div>
                <h3 class="text-lg font-semibold text-green-800">Cleanup Completed Successfully!</h3>
                <p class="text-green-600">{{ cleanupResult.message }}</p>
              </div>
            </div>
          </div>

          <!-- Error Message -->
          <div *ngIf="!cleanupResult.success" class="bg-red-50 border border-red-200 rounded-xl p-6">
            <div class="flex items-center space-x-3 mb-4">
              <div class="w-8 h-8 bg-red-100 rounded-lg flex items-center justify-center">
                <svg class="w-5 h-5 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                </svg>
              </div>
              <div>
                <h3 class="text-lg font-semibold text-red-800">Cleanup Failed</h3>
                <p class="text-red-600">{{ cleanupResult.message }}</p>
              </div>
            </div>
          </div>

          <!-- Detailed Results -->
          <div *ngIf="cleanupResult.success" class="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold text-blue-600">{{ cleanupResult.docker_images_removed }}</div>
              <div class="text-sm text-gray-600">Docker Images</div>
            </div>
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold text-green-600">{{ cleanupResult.docker_containers_removed }}</div>
              <div class="text-sm text-gray-600">Containers</div>
            </div>
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold text-purple-600">{{ cleanupResult.temp_files_removed }}</div>
              <div class="text-sm text-gray-600">Temp Files</div>
            </div>
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold text-orange-600">{{ cleanupResult.space_freed_mb }}MB</div>
              <div class="text-sm text-gray-600">Space Freed</div>
            </div>
          </div>

          <!-- Errors -->
          <div *ngIf="cleanupResult.errors && cleanupResult.errors.length > 0" class="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
            <h4 class="text-sm font-medium text-yellow-800 mb-2">⚠️ Information:</h4>
            <ul class="text-sm text-yellow-700 space-y-1">
              <li *ngFor="let error of cleanupResult.errors">• {{ error }}</li>
            </ul>
            <div *ngIf="hasDockerUnavailableError()" class="mt-3 p-3 bg-blue-50 rounded-lg">
              <p class="text-sm text-blue-700">
                <strong>💡 Tip:</strong> For Docker cleanup, use Docker Desktop directly or run 
                <code class="bg-blue-100 px-1 rounded">docker system prune -af --volumes</code> 
                in your terminal to clean up Docker images and containers.
              </p>
            </div>
          </div>
        </div>

        <!-- Search Cache Cleanup Results -->
        <div *ngIf="searchCacheCleanupResult" class="space-y-4">
          <!-- Success Message -->
          <div class="bg-green-50 border border-green-200 rounded-xl p-6">
            <div class="flex items-center space-x-3 mb-4">
              <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
                <svg class="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
                </svg>
              </div>
              <div>
                <h3 class="text-lg font-semibold text-green-800">Search & Cache Cleanup Completed!</h3>
                <p class="text-green-600">{{ searchCacheCleanupResult.message }}</p>
              </div>
            </div>
          </div>

          <!-- Detailed Results -->
          <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold" [class]="searchCacheCleanupResult.elasticsearch_cleared ? 'text-green-600' : 'text-red-600'">
                {{ searchCacheCleanupResult.elasticsearch_cleared ? '✅' : '❌' }}
              </div>
              <div class="text-sm text-gray-600">Elasticsearch</div>
            </div>
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold" [class]="searchCacheCleanupResult.vespa_cleared ? 'text-green-600' : 'text-red-600'">
                {{ searchCacheCleanupResult.vespa_cleared ? '✅' : '❌' }}
              </div>
              <div class="text-sm text-gray-600">Vespa</div>
            </div>
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold" [class]="searchCacheCleanupResult.redis_cleared ? 'text-green-600' : 'text-red-600'">
                {{ searchCacheCleanupResult.redis_cleared ? '✅' : '❌' }}
              </div>
              <div class="text-sm text-gray-600">Redis</div>
            </div>
            <div class="bg-white border border-gray-200 rounded-lg p-4 text-center">
              <div class="text-2xl font-bold" [class]="searchCacheCleanupResult.langchain_cleared ? 'text-green-600' : 'text-red-600'">
                {{ searchCacheCleanupResult.langchain_cleared ? '✅' : '❌' }}
              </div>
              <div class="text-sm text-gray-600">LangChain</div>
            </div>
          </div>

          <!-- Errors -->
          <div *ngIf="searchCacheCleanupResult.errors && searchCacheCleanupResult.errors.length > 0" class="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
            <h4 class="text-sm font-medium text-yellow-800 mb-2">⚠️ Information:</h4>
            <ul class="text-sm text-yellow-700 space-y-1">
              <li *ngFor="let error of searchCacheCleanupResult.errors">• {{ error }}</li>
            </ul>
          </div>
        </div>

        <!-- Docker Cleanup Instructions -->
        <div class="bg-blue-50 border border-blue-200 rounded-xl p-6">
          <div class="flex items-center space-x-3 mb-4">
            <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <svg class="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
              </svg>
            </div>
            <h3 class="text-lg font-semibold text-blue-900">🐳 Docker Cleanup Instructions</h3>
          </div>
          <p class="text-blue-700 mb-4">
            For comprehensive Docker cleanup (images, containers, volumes), run this command in your terminal:
          </p>
          <div class="bg-blue-100 border border-blue-300 rounded-lg p-4 mb-4">
            <code class="text-blue-800 font-mono text-sm">docker system prune -af --volumes</code>
            <button 
              (click)="copyToClipboard('docker system prune -af --volumes')"
              class="ml-3 px-3 py-1 bg-blue-600 text-white text-xs rounded hover:bg-blue-700 transition-colors">
              Copy
            </button>
          </div>
          <div class="text-sm text-blue-600">
            <p class="mb-2"><strong>What this command does:</strong></p>
            <ul class="list-disc list-inside space-y-1">
              <li>Removes all unused containers, networks, images, and build cache</li>
              <li>Removes all unused volumes (use with caution if you have important data)</li>
              <li>Can free up several GB of disk space</li>
            </ul>
          </div>
        </div>

        <!-- Information Panel -->
        <div class="bg-gray-50 border border-gray-200 rounded-xl p-6">
          <h3 class="text-lg font-semibold text-gray-900 mb-4">ℹ️ What gets cleaned up?</h3>
          <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-600">
            <div>
              <h4 class="font-medium text-gray-900 mb-2">🐳 Docker Cleanup:</h4>
              <ul class="space-y-1">
                <li>• Unused images and containers</li>
                <li>• Dangling volumes and networks</li>
                <li>• Build cache and temporary data</li>
              </ul>
            </div>
            <div>
              <h4 class="font-medium text-gray-900 mb-2">🗂️ File Cleanup:</h4>
              <ul class="space-y-1">
                <li>• Temporary upload files</li>
                <li>• Old log files (1+ hours)</li>
                <li>• Application temp files</li>
              </ul>
            </div>
            <div>
              <h4 class="font-medium text-gray-900 mb-2">🔍 Search & Cache Cleanup:</h4>
              <ul class="space-y-1">
                <li>• Elasticsearch indices</li>
                <li>• Vespa documents</li>
                <li>• Redis cache</li>
                <li>• LangChain vector store</li>
              </ul>
            </div>
          </div>
          <div class="mt-4 p-3 bg-blue-50 rounded-lg">
            <p class="text-sm text-blue-700">
              <strong>Note:</strong> System cleanup is safe and only removes temporary/unused files. 
              Your documents, databases, and application data will not be affected.
            </p>
          </div>
          <div class="mt-3 p-3 bg-orange-50 rounded-lg">
            <p class="text-sm text-orange-700">
              <strong>Search & Cache Cleanup:</strong> This will remove ALL indexed documents and cached data. 
              You'll need to re-index your documents after this cleanup. Perfect for clean testing!
            </p>
          </div>
          <div class="mt-3 p-3 bg-yellow-50 rounded-lg">
            <p class="text-sm text-yellow-700">
              <strong>Docker Cleanup:</strong> Docker cleanup requires Docker to be available in the container. 
              For comprehensive Docker cleanup, use Docker Desktop or run cleanup commands directly on your host system.
            </p>
          </div>
        </div>
      </div>
    </div>
  `
})
export class SystemCleanupComponent implements OnInit {
  isCleaning = false;
  cleanupResult: CleanupResult | null = null;
  isSearchCacheCleaning = false;
  searchCacheCleanupResult: SearchCacheCleanupResult | null = null;

  constructor(private apiService: ApiService) {}

  ngOnInit() {
    // Component initialization
  }

  hasDockerUnavailableError(): boolean {
    return this.cleanupResult?.errors?.some(e => e.includes('Docker not available')) || false;
  }

  copyToClipboard(text: string): void {
    navigator.clipboard.writeText(text).then(() => {
      // You could add a toast notification here
      console.log('Command copied to clipboard:', text);
    }).catch(err => {
      console.error('Failed to copy to clipboard:', err);
    });
  }

  async performCleanup() {
    this.isCleaning = true;
    this.cleanupResult = null;

    try {
      console.log('🧹 Starting system cleanup...');
      const result = await this.apiService.performSystemCleanup().toPromise();
      
      this.cleanupResult = result;
      console.log('✅ Cleanup completed:', result);
      
    } catch (error) {
      console.error('❌ Cleanup failed:', error);
      this.cleanupResult = {
        success: false,
        message: 'Cleanup failed. Please check the console for details.',
        docker_images_removed: 0,
        docker_containers_removed: 0,
        docker_volumes_removed: 0,
        docker_networks_removed: 0,
        temp_files_removed: 0,
        temp_directories_removed: 0,
        space_freed_mb: 0,
        errors: [error?.toString() || 'Unknown error']
      };
    } finally {
      this.isCleaning = false;
    }
  }

  async performSearchCacheCleanup() {
    this.isSearchCacheCleaning = true;
    this.searchCacheCleanupResult = null;

    try {
      console.log('🔍 Starting search and cache cleanup...');
      const result = await this.apiService.performSearchCacheCleanup().toPromise();
      
      this.searchCacheCleanupResult = result;
      console.log('✅ Search and cache cleanup completed:', result);
      
    } catch (error) {
      console.error('❌ Search and cache cleanup failed:', error);
      this.searchCacheCleanupResult = {
        elasticsearch_cleared: false,
        vespa_cleared: false,
        redis_cleared: false,
        langchain_cleared: false,
        message: 'Search and cache cleanup failed. Please check the console for details.',
        errors: [error?.toString() || 'Unknown error']
      };
    } finally {
      this.isSearchCacheCleaning = false;
    }
  }
}
