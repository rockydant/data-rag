import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterOutlet } from '@angular/router';
import { HeaderComponent } from './components/header/header.component';
import { QueryInterfaceComponent } from './components/query-interface/query-interface.component';
import { DocumentManagerComponent } from './components/document-manager/document-manager.component';
import { SystemStatusComponent } from './components/system-status/system-status.component';
import { InternetSearchComponent } from './components/internet-search/internet-search.component';
import { DropboxIntegrationComponent } from './components/dropbox-integration/dropbox-integration.component';
import { LangGraphWorkflowsComponent } from './components/langgraph-workflows/langgraph-workflows.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule,
    RouterOutlet,
    HeaderComponent,
    QueryInterfaceComponent,
    DocumentManagerComponent,
    SystemStatusComponent,
    InternetSearchComponent,
    DropboxIntegrationComponent,
    LangGraphWorkflowsComponent
  ],
  template: `
    <div class="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <app-header></app-header>
      
      <main class="max-w-8xl mx-auto px-6 sm:px-8 lg:px-12 py-10">
        <!-- Dashboard Header -->
        <div class="mb-8">
          <div class="flex items-center justify-between">
            <div>
              <h1 class="text-3xl font-bold text-gray-900 mb-2">Dashboard</h1>
              <p class="text-lg text-gray-600">Intelligent Document Analysis & AI Workflows</p>
            </div>
            <div class="flex items-center space-x-3">
              <div class="flex items-center space-x-2 px-4 py-2 bg-green-50 rounded-full border border-green-200">
                <div class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span class="text-sm font-medium text-green-700">System Online</span>
              </div>
            </div>
          </div>
        </div>

        <div class="grid grid-cols-1 xl:grid-cols-4 gap-8">
          <!-- Main Content Area -->
          <div class="xl:col-span-3 space-y-8">
            <!-- Query Interface -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-query-interface></app-query-interface>
            </div>
          </div>
          
          <!-- Enhanced Sidebar -->
          <div class="xl:col-span-1 space-y-6">
            <!-- Document Management -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-document-manager></app-document-manager>
            </div>
            
            <!-- Advanced Workflows -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-langgraph-workflows></app-langgraph-workflows>
            </div>
            
            <!-- Dropbox Integration -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-dropbox-integration></app-dropbox-integration>
            </div>
            
            <!-- Internet Search -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-internet-search></app-internet-search>
            </div>
            
            <!-- System Status -->
            <div class="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
              <app-system-status></app-system-status>
            </div>
          </div>
        </div>
      </main>
    </div>
  `,
  styles: []
})
export class AppComponent implements OnInit {
  title = 'Ethika RAG System';

  ngOnInit(): void {
    // Initialize any global app logic here
  }
}
