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
    <div class="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      <app-header></app-header>
      
      <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <!-- Main Query Interface -->
          <div class="lg:col-span-2">
            <app-query-interface></app-query-interface>
          </div>
          
            <!-- Sidebar -->
            <div class="space-y-6">
              <app-document-manager></app-document-manager>
              <app-langgraph-workflows></app-langgraph-workflows>
              <app-dropbox-integration></app-dropbox-integration>
              <app-internet-search></app-internet-search>
              <app-system-status></app-system-status>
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
