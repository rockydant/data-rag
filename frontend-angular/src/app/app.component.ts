import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterOutlet } from '@angular/router';
import { HeaderComponent } from './components/header/header.component';
import { TabInterfaceComponent } from './components/tab-interface/tab-interface.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule,
    RouterOutlet,
    HeaderComponent,
    TabInterfaceComponent
  ],
  template: `
    <div class="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <app-header></app-header>
      
      <main class="max-w-8xl mx-auto px-6 sm:px-8 lg:px-12 py-10">
                 <!-- Dashboard Header -->
                 <div class="mb-8">
                   <div>
                     <h1 class="text-3xl font-bold text-gray-900 mb-2">Dashboard</h1>
                     <p class="text-lg text-gray-600">Intelligent Document Analysis & AI Workflows</p>
                   </div>
                 </div>

        <!-- Tab Interface -->
        <app-tab-interface></app-tab-interface>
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
