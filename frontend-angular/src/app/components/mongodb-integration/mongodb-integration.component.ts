import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';

interface MongoDBConfig {
  connection_string: string;
  database_name: string;
  collections_count: number;
  configured_at: string;
  status: string;
}

interface MongoDBCollection {
  name: string;
  document_count: number;
  size_bytes: number;
  size_mb: number;
}

interface MongoDBDatabase {
  name: string;
  collections_count: number;
  document_count: number;
  size_bytes: number;
  size_mb: number;
  is_current: boolean;
}

@Component({
  selector: 'app-mongodb-integration',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './mongodb-integration.component.html',
  styleUrls: ['./mongodb-integration.component.css']
})
export class MongoDBIntegrationComponent implements OnInit {
  config: MongoDBConfig | null = null;
  collections: MongoDBCollection[] = [];
  databases: MongoDBDatabase[] = [];
  isLoading = false;
  error = '';
  success = '';
  
  // Configuration form
  connectionString = '';
  isConfiguring = false;
  
  // Database switching
  isSwitchingDatabase = false;
  selectedDatabase = '';
  
  // Collections
  selectedCollection = '';
  isIndexing = false;
  indexingProgress = 0;
  indexingStatus = '';
  indexingCollection = ''; // Track which collection is currently being indexed
  indexedCollections = new Set<string>(); // Track which collections have been indexed
  
  // Sample documents
  sampleDocuments: any[] = [];
  showSampleDocuments = false;
  isLoadingSamples = false;
  
  // UI state
  isCollectionsExpanded = false;
  
  // MongoDB Configuration
  mongodbConfig: any = null;
  isConfigExpanded = false;
  isSavingConfig = false;
  configForm = {
    max_documents: 1000,
    batch_size: 100,
    auto_index: false,
    indexing_timeout: 300
  };

  constructor(private apiService: ApiService) {}

  ngOnInit() {
    this.loadConfig();
    this.loadMongoDBConfiguration();
  }

  async loadConfig() {
    this.isLoading = true;
    this.error = '';
    
    try {
      const result = await this.apiService.getMongoDBConfig().toPromise();
      
      if (result.success) {
        this.config = result.config;
        this.connectionString = result.config.connection_string;
        this.selectedDatabase = result.config.database_name;
        await this.loadCollections();
        await this.loadDatabases();
        await this.loadIndexingStatus();
      } else {
        this.config = null;
      }
    } catch (error) {
      console.error('Error loading MongoDB config:', error);
      this.error = 'Failed to load MongoDB configuration';
    } finally {
      this.isLoading = false;
    }
  }

  async testConnection() {
    if (!this.connectionString.trim()) {
      this.error = 'Please enter a MongoDB connection string';
      return;
    }

    this.isLoading = true;
    this.error = '';
    this.success = '';

    try {
      const result = await this.apiService.testMongoDBConnection(this.connectionString).toPromise();
      
      if (result.success) {
        this.success = `Connection successful! Found ${result.collections_count} collections in database "${result.database_name}"`;
      } else {
        this.error = result.message || 'Connection failed';
      }
    } catch (error) {
      console.error('Error testing MongoDB connection:', error);
      this.error = 'Failed to test MongoDB connection';
    } finally {
      this.isLoading = false;
    }
  }

  async configureMongoDB() {
    if (!this.connectionString.trim()) {
      this.error = 'Please enter a MongoDB connection string';
      return;
    }

    this.isConfiguring = true;
    this.error = '';
    this.success = '';

    try {
      const result = await this.apiService.configureMongoDB(this.connectionString).toPromise();
      
      if (result.success) {
        this.success = result.message;
        await this.loadConfig();
      } else {
        this.error = result.message || 'Configuration failed';
      }
    } catch (error) {
      console.error('Error configuring MongoDB:', error);
      this.error = 'Failed to configure MongoDB';
    } finally {
      this.isConfiguring = false;
    }
  }

  async loadCollections() {
    if (!this.config) return;

    this.isLoading = true;
    this.error = '';

    try {
      // Connect to MongoDB first
      const connectResult = await this.apiService.connectMongoDB().toPromise();
      
      if (connectResult.success) {
        const result = await this.apiService.getMongoDBCollections().toPromise();
        
        if (result.success) {
          this.collections = result.collections;
        } else {
          this.error = 'Failed to load collections';
        }
      } else {
        this.error = 'Failed to connect to MongoDB';
      }
    } catch (error) {
      console.error('Error loading collections:', error);
      this.error = 'Failed to load MongoDB collections';
    } finally {
      this.isLoading = false;
    }
  }

  async loadDatabases() {
    if (!this.config) return;

    try {
      console.log('Loading databases...');
      const result = await this.apiService.getMongoDBDatabases().toPromise();
      
      if (result.success) {
        this.databases = result.databases;
        console.log('Loaded databases:', this.databases.length);
      } else {
        console.error('Failed to load databases:', result);
      }
    } catch (error) {
      console.error('Error loading databases:', error);
      // Don't show error for database loading as it's not critical
    }
  }

  async loadIndexingStatus() {
    if (!this.config) return;

    try {
      console.log('Loading indexing status...');
      const result = await this.apiService.getMongoDBCollectionsIndexingStatus().toPromise();
      
      if (result.success) {
        // Clear existing indexed collections
        this.indexedCollections.clear();
        
        // Update indexed collections based on actual status
        // Backend returns result.collections array with status field
        if (result.collections && Array.isArray(result.collections)) {
          for (const collection of result.collections) {
            if (collection.status === 'indexed') {
              this.indexedCollections.add(collection.collection_name);
            }
          }
        }
        
        console.log('Loaded indexing status:', result.collections);
        console.log('Indexed collections:', Array.from(this.indexedCollections));
      } else {
        console.error('Failed to load indexing status:', result);
      }
    } catch (error) {
      console.error('Error loading indexing status:', error);
      // Don't show error for indexing status loading as it's not critical
    }
  }

  async switchDatabase() {
    if (!this.selectedDatabase) {
      this.error = 'Please select a database to switch to';
      return;
    }

    this.isSwitchingDatabase = true;
    this.error = '';
    this.success = '';

    try {
      const result = await this.apiService.switchMongoDBDatabase(this.selectedDatabase).toPromise();
      
      if (result.success) {
        this.success = result.message;
        // Reload configuration and collections
        await this.loadConfig();
      } else {
        this.error = result.error || 'Failed to switch database';
      }
    } catch (error) {
      console.error('Error switching database:', error);
      this.error = 'Failed to switch database';
    } finally {
      this.isSwitchingDatabase = false;
    }
  }

  async loadSampleDocuments(collectionName: string) {
    this.isLoadingSamples = true;
    this.error = '';

    try {
      const result = await this.apiService.getMongoDBSampleDocuments(collectionName, 5).toPromise();
      
      if (result.success) {
        this.sampleDocuments = result.documents;
        this.showSampleDocuments = true;
      } else {
        this.error = 'Failed to load sample documents';
      }
    } catch (error) {
      console.error('Error loading sample documents:', error);
      this.error = 'Failed to load sample documents';
    } finally {
      this.isLoadingSamples = false;
    }
  }

  async indexCollection(collectionName: string) {
    // Prevent multiple indexing operations
    if (this.isIndexing && this.indexingCollection) {
      return;
    }

    this.isIndexing = true;
    this.indexingCollection = collectionName;
    this.indexingProgress = 0;
    this.indexingStatus = `Starting indexing for ${collectionName}...`;
    this.error = '';

    // Generate unique session ID
    const sessionId = `mongodb_${collectionName}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    try {
      // Start MongoDB indexing with configuration values
      const result = await this.apiService.indexMongoDBCollection({
        collection_name: collectionName,
        batch_size: this.configForm.batch_size,
        max_documents: this.configForm.max_documents,
        session_id: sessionId
      }).toPromise();
      
      if (result.message && result.session_id) {
        this.indexingStatus = result.message;
        
        // Start polling for progress updates
        this.startMongoDBProgressPolling(sessionId, collectionName);
      } else {
        this.error = result.error || 'Failed to start indexing';
        this.indexingStatus = `Indexing failed for ${collectionName}`;
        this.isIndexing = false;
        this.indexingCollection = '';
      }
    } catch (error) {
      console.error('Error indexing collection:', error);
      this.error = 'Failed to index collection';
      this.indexingStatus = `Indexing failed for ${collectionName}`;
      this.isIndexing = false;
      this.indexingCollection = '';
    }
  }

  private startMongoDBProgressPolling(sessionId: string, collectionName: string) {
    const pollInterval = setInterval(async () => {
      try {
        const progress = await this.apiService.getProgress(sessionId).toPromise();
        
        if (progress.status === 'completed') {
          // Indexing completed
          this.indexingProgress = 100;
          this.indexingStatus = progress.message;
          this.success = `Indexed ${progress.indexed_documents || 0} documents from ${collectionName}`;
          this.isIndexing = false;
          this.indexingCollection = '';
          clearInterval(pollInterval);
          
          // Mark this collection as indexed
          this.indexedCollections.add(collectionName);
          
          // Refresh collections to update counts
          await this.loadCollections();
          
          // Refresh indexing status to get accurate counts
          await this.loadIndexingStatus();
          
          // Show completion message
          console.log('✅ MongoDB indexing completed:', progress);
        } else if (progress.status === 'error') {
          // Indexing failed
          this.error = progress.message || 'Indexing failed';
          this.isIndexing = false;
          this.indexingCollection = '';
          clearInterval(pollInterval);
        } else if (progress.status === 'processing' || progress.status === 'starting') {
          // Update progress
          this.indexingProgress = progress.overall_progress || 0;
          this.indexingStatus = progress.message || 'Processing...';
          
          if (progress.current_document) {
            this.indexingStatus += ` (Document: ${progress.current_document})`;
          }
        }
      } catch (error) {
        console.error('Error polling MongoDB progress:', error);
        // Continue polling even if there's an error
      }
    }, 1000); // Poll every second

    // Stop polling after 10 minutes to prevent infinite polling
    setTimeout(() => {
      clearInterval(pollInterval);
      if (this.isIndexing && this.indexingCollection === collectionName) {
        this.error = 'Indexing timed out';
        this.isIndexing = false;
        this.indexingCollection = '';
      }
    }, 600000); // 10 minutes
  }

  // Helper methods for button states
  isCollectionIndexing(collectionName: string): boolean {
    return this.isIndexing && this.indexingCollection === collectionName;
  }

  isCollectionIndexed(collectionName: string): boolean {
    return this.indexedCollections.has(collectionName);
  }

  toggleCollectionsExpanded(): void {
    this.isCollectionsExpanded = !this.isCollectionsExpanded;
    console.log('📁 Collections expanded:', this.isCollectionsExpanded);
  }

  async deleteConfig() {
    if (!confirm('Are you sure you want to delete the MongoDB configuration? This will disconnect from MongoDB.')) {
      return;
    }

    this.isLoading = true;
    this.error = '';

    try {
      const result = await this.apiService.deleteMongoDBConfig().toPromise();
      
      this.success = result.message;
      this.config = null;
      this.collections = [];
      this.connectionString = '';
    } catch (error) {
      console.error('Error deleting MongoDB config:', error);
      this.error = 'Failed to delete MongoDB configuration';
    } finally {
      this.isLoading = false;
    }
  }

  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  formatPercentage(percentage: number): string {
    // Format percentage to show 1 decimal place, but show 0 decimal places if it's a whole number
    if (percentage % 1 === 0) {
      return percentage.toFixed(0) + '%';
    } else {
      return percentage.toFixed(1) + '%';
    }
  }

  closeSampleDocuments() {
    this.showSampleDocuments = false;
    this.sampleDocuments = [];
  }

  formatJson(obj: any): string {
    return JSON.stringify(obj, null, 2);
  }

  // MongoDB Configuration Methods
  async loadMongoDBConfiguration() {
    try {
      const result = await this.apiService.getMongoDBConfiguration().toPromise();
      
      if (result && !result.error) {
        this.mongodbConfig = result;
        this.configForm = {
          max_documents: result.max_documents || 1000,
          batch_size: result.batch_size || 100,
          auto_index: result.auto_index || false,
          indexing_timeout: result.indexing_timeout || 300
        };
        console.log('✅ MongoDB configuration loaded:', this.mongodbConfig);
      } else {
        console.log('ℹ️ No MongoDB configuration found, using defaults');
        this.mongodbConfig = null;
      }
    } catch (error) {
      console.error('Error loading MongoDB configuration:', error);
      this.mongodbConfig = null;
    }
  }

  async saveMongoDBConfiguration() {
    this.isSavingConfig = true;
    this.error = '';
    this.success = '';

    try {
      const result = await this.apiService.setMongoDBConfiguration(this.configForm).toPromise();
      
      if (result.message) {
        this.success = result.message;
        this.mongodbConfig = result.config;
        console.log('✅ MongoDB configuration saved:', this.mongodbConfig);
      } else {
        this.error = result.error || 'Failed to save configuration';
      }
    } catch (error) {
      console.error('Error saving MongoDB configuration:', error);
      this.error = 'Failed to save MongoDB configuration';
    } finally {
      this.isSavingConfig = false;
    }
  }

  async deleteMongoDBConfiguration() {
    if (!confirm('Are you sure you want to delete the MongoDB indexing configuration? This will reset all settings to defaults.')) {
      return;
    }

    this.isSavingConfig = true;
    this.error = '';
    this.success = '';

    try {
      const result = await this.apiService.deleteMongoDBConfiguration().toPromise();
      
      if (result.message) {
        this.success = result.message;
        this.mongodbConfig = null;
        this.configForm = {
          max_documents: 1000,
          batch_size: 100,
          auto_index: false,
          indexing_timeout: 300
        };
        console.log('✅ MongoDB configuration deleted');
      } else {
        this.error = result.error || 'Failed to delete configuration';
      }
    } catch (error) {
      console.error('Error deleting MongoDB configuration:', error);
      this.error = 'Failed to delete MongoDB configuration';
    } finally {
      this.isSavingConfig = false;
    }
  }

  toggleConfigExpanded(): void {
    this.isConfigExpanded = !this.isConfigExpanded;
    console.log('⚙️ MongoDB config expanded:', this.isConfigExpanded);
  }
}
