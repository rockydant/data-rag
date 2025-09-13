import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';

@Component({
  selector: 'app-dropbox-settings',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div class="flex items-center justify-between mb-6">
        <h2 class="text-lg font-semibold text-gray-900">Dropbox Settings</h2>
        <div class="flex items-center space-x-2">
          <div [ngClass]="dropboxConfig?.is_active ? 'w-2 h-2 bg-green-500' : 'w-2 h-2 bg-red-500'" class="rounded-full"></div>
          <span class="text-sm text-gray-600">
            {{ dropboxConfig?.is_active ? 'Configured' : 'Not Configured' }}
          </span>
        </div>
      </div>

      <!-- Configuration Form -->
      <div class="space-y-6">
        <!-- App Key -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">
            Dropbox App Key
          </label>
          <input
            [(ngModel)]="configForm.app_key"
            type="text"
            placeholder="Enter your Dropbox App Key"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            [disabled]="isLoading"
          />
          <p class="text-xs text-gray-500 mt-1">
            Get this from your Dropbox App Console
          </p>
        </div>

        <!-- App Secret -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">
            Dropbox App Secret
          </label>
          <input
            [(ngModel)]="configForm.app_secret"
            type="password"
            placeholder="Enter your Dropbox App Secret"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            [disabled]="isLoading"
          />
          <p class="text-xs text-gray-500 mt-1">
            Keep this secret secure
          </p>
        </div>

        <!-- Redirect URI -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">
            Redirect URI
          </label>
          <input
            [(ngModel)]="configForm.redirect_uri"
            type="text"
            placeholder="http://localhost:8081/api/dropbox/callback"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            [disabled]="isLoading"
          />
          <p class="text-xs text-gray-500 mt-1">
            Must match the redirect URI in your Dropbox app settings
          </p>
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center space-x-4">
          <button
            (click)="saveConfig()"
            [disabled]="!configForm.app_key || !configForm.app_secret || isLoading"
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {{ isLoading ? 'Saving...' : 'Save Configuration' }}
          </button>
          
          <button
            (click)="loadConfig()"
            [disabled]="isLoading"
            class="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-500 disabled:opacity-50"
          >
            Load Current
          </button>
          
          <button
            (click)="deleteConfig()"
            [disabled]="isLoading"
            class="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 disabled:opacity-50"
          >
            Delete Config
          </button>
        </div>
      </div>

      <!-- Current Configuration Info -->
      <div *ngIf="dropboxConfig?.is_active" class="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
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

      <!-- Instructions -->
      <div class="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <h3 class="text-sm font-medium text-blue-800 mb-2">Setup Instructions</h3>
        <div class="text-sm text-blue-700 space-y-2">
          <p>1. Go to <a href="https://www.dropbox.com/developers/apps" target="_blank" class="underline">Dropbox App Console</a></p>
          <p>2. Create a new app with "Scoped access" and "Full Dropbox" permissions</p>
          <p>3. Copy your App Key and App Secret to the fields above</p>
          <p>4. Set the Redirect URI in your Dropbox app settings to: <code class="bg-blue-100 px-1 rounded">http://localhost:8081/api/dropbox/callback</code></p>
          <p>5. Save the configuration and then use the "Connect Dropbox" button in the main integration</p>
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
          <div>
            <h3 class="text-sm font-medium text-red-800">Error</h3>
            <p class="text-sm text-red-700">{{ error }}</p>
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
  `,
  styles: []
})
export class DropboxSettingsComponent implements OnInit {
  dropboxConfig: any = null;
  configForm = {
    app_key: '',
    app_secret: '',
    redirect_uri: 'http://localhost:8081/api/dropbox/callback'
  };
  
  isLoading = false;
  error = '';
  successMessage = '';

  constructor(private apiService: ApiService) {}

  ngOnInit() {
    this.loadConfig();
  }

  async loadConfig() {
    this.isLoading = true;
    this.error = '';
    this.successMessage = '';
    
    try {
      const config = await this.apiService.getDropboxConfig().toPromise();
      if (config.app_key) {
        this.dropboxConfig = config;
        this.configForm.app_key = config.app_key;
        this.configForm.redirect_uri = config.redirect_uri || 'http://localhost:8081/api/dropbox/callback';
        // Don't load app_secret for security
      } else {
        this.dropboxConfig = null;
      }
    } catch (error) {
      console.error('Error loading Dropbox config:', error);
      this.error = 'Failed to load Dropbox configuration';
    } finally {
      this.isLoading = false;
    }
  }

  async saveConfig() {
    this.isLoading = true;
    this.error = '';
    this.successMessage = '';
    
    try {
      const result = await this.apiService.saveDropboxConfig(this.configForm).toPromise();
      if (result.message) {
        this.successMessage = result.message;
        await this.loadConfig(); // Reload to get updated config
      } else if (result.error) {
        this.error = result.error;
      }
    } catch (error) {
      console.error('Error saving Dropbox config:', error);
      this.error = 'Failed to save Dropbox configuration';
    } finally {
      this.isLoading = false;
    }
  }

  async deleteConfig() {
    if (!confirm('Are you sure you want to delete the Dropbox configuration? This will disconnect any active connections.')) {
      return;
    }
    
    this.isLoading = true;
    this.error = '';
    this.successMessage = '';
    
    try {
      const result = await this.apiService.deleteDropboxConfig().toPromise();
      if (result.message) {
        this.successMessage = result.message;
        this.dropboxConfig = null;
        this.configForm.app_key = '';
        this.configForm.app_secret = '';
      } else if (result.error) {
        this.error = result.error;
      }
    } catch (error) {
      console.error('Error deleting Dropbox config:', error);
      this.error = 'Failed to delete Dropbox configuration';
    } finally {
      this.isLoading = false;
    }
  }
}
