import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { QueryInterfaceComponent } from '../query-interface/query-interface.component';
import { DocumentManagerComponent } from '../document-manager/document-manager.component';
import { LangGraphWorkflowsComponent } from '../langgraph-workflows/langgraph-workflows.component';
import { DropboxIntegrationComponent } from '../dropbox-integration/dropbox-integration.component';
import { DropboxSettingsComponent } from '../dropbox-settings/dropbox-settings.component';
import { InternetSearchComponent } from '../internet-search/internet-search.component';
import { SystemStatusComponent } from '../system-status/system-status.component';
import { IndexedDocumentsComponent } from '../indexed-documents/indexed-documents.component';
import { MongoDBIntegrationComponent } from '../mongodb-integration/mongodb-integration.component';

@Component({
  selector: 'app-tab-interface',
  standalone: true,
  imports: [
    CommonModule,
    QueryInterfaceComponent,
    DocumentManagerComponent,
    LangGraphWorkflowsComponent,
    DropboxIntegrationComponent,
    DropboxSettingsComponent,
    InternetSearchComponent,
    SystemStatusComponent,
    IndexedDocumentsComponent,
    MongoDBIntegrationComponent
  ],
  template: `
    <div class="w-full">
      <!-- Tab Navigation -->
      <div class="mb-8">
        <nav class="flex justify-center space-x-1 bg-gray-100 p-1 rounded-xl">
          <button
            *ngFor="let tab of tabs"
            (click)="setActiveTab(tab.id)"
            [class]="getTabClass(tab.id)"
            class="flex items-center justify-center space-x-2 px-6 py-3 rounded-lg font-medium transition-all duration-200 text-center">
            <svg [innerHTML]="tab.icon" class="w-5 h-5"></svg>
            <span class="text-center">{{ tab.name }}</span>
          </button>
        </nav>
      </div>

      <!-- Tab Content -->
      <div class="tab-content">
        <!-- Dashboard Tab -->
        <div *ngIf="activeTab === 'dashboard'" class="grid grid-cols-1 xl:grid-cols-4 gap-8">
          <!-- Main Content Area -->
          <div class="xl:col-span-3">
            <!-- Query Interface -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden h-full">
              <app-query-interface></app-query-interface>
            </div>
          </div>
          
          <!-- Sidebar -->
          <div class="xl:col-span-1">
            <!-- Document Management -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-document-manager></app-document-manager>
            </div>
          </div>
        </div>

        <!-- Settings Tab -->
        <div *ngIf="activeTab === 'settings'" class="space-y-8">
          <!-- Database Integrations -->
          <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <!-- Dropbox Settings -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-dropbox-settings></app-dropbox-settings>
            </div>
            
            <!-- MongoDB Integration -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-mongodb-integration></app-mongodb-integration>
            </div>
          </div>
          
          <!-- Other Settings -->
          <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <!-- Advanced Workflows -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-langgraph-workflows></app-langgraph-workflows>
            </div>
            
            <!-- Dropbox Integration -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-dropbox-integration></app-dropbox-integration>
            </div>
          </div>
        </div>

        <!-- Search Tab -->
        <div *ngIf="activeTab === 'search'" class="grid grid-cols-1 gap-8">
          <!-- Internet Search -->
          <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
            <app-internet-search></app-internet-search>
          </div>
        </div>

        <!-- Documents Tab -->
        <div *ngIf="activeTab === 'documents'" class="grid grid-cols-1 gap-8">
          <!-- Indexed Documents -->
          <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
            <app-indexed-documents></app-indexed-documents>
          </div>
        </div>
      </div>

      <!-- System Status Bar - Always visible at bottom -->
      <div class="mt-8">
        <div class="bg-white/80 backdrop-blur-sm rounded-xl border border-gray-200/50 px-6 py-4">
          <app-system-status></app-system-status>
        </div>
      </div>
    </div>
  `,
  styles: []
})
export class TabInterfaceComponent implements OnInit {
  activeTab: string = 'dashboard';
  
  tabs = [
    {
      id: 'dashboard',
      name: 'Dashboard',
      icon: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5a2 2 0 012-2h4a2 2 0 012 2v2H8V5z"></path>'
    },
    {
      id: 'search',
      name: 'Search',
      icon: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>'
    },
    {
      id: 'documents',
      name: 'Documents',
      icon: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>'
    },
    {
      id: 'settings',
      name: 'Settings',
      icon: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>'
    }
  ];

  ngOnInit(): void {
    // Initialize tab interface
  }

  setActiveTab(tabId: string): void {
    this.activeTab = tabId;
  }

  getTabClass(tabId: string): string {
    const baseClass = "flex items-center space-x-2 px-6 py-3 rounded-lg font-medium transition-all duration-200";
    const activeClass = "bg-white text-blue-600 shadow-sm";
    const inactiveClass = "text-gray-600 hover:text-gray-900 hover:bg-gray-50";
    
    return `${baseClass} ${this.activeTab === tabId ? activeClass : inactiveClass}`;
  }
}
