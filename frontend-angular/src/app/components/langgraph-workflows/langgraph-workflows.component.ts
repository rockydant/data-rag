import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';

interface Workflow {
  name: string;
  description: string;
  use_case: string;
  features: string[];
}

interface WorkflowExecution {
  success: boolean;
  workflow_type: string;
  result?: any;
  messages?: string[];
  synthesis?: string;
  approval_needed?: boolean;
  current_step?: number;
  total_steps?: number;
  error?: string;
}

@Component({
  selector: 'app-langgraph-workflows',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="bg-white rounded-2xl shadow-lg border border-gray-100 p-8">
      <!-- Header -->
      <div class="flex items-center justify-between mb-8">
        <div class="flex items-center space-x-3">
          <div class="p-2 bg-purple-50 rounded-xl">
            <svg class="w-6 h-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div>
            <h2 class="text-xl font-bold text-gray-900">Advanced Workflows</h2>
            <p class="text-sm text-gray-500">Multi-step AI workflows with human-in-the-loop</p>
          </div>
        </div>
        <div class="flex items-center space-x-2 px-3 py-1 bg-purple-50 rounded-full">
          <div class="w-2 h-2 bg-purple-500 rounded-full animate-pulse"></div>
          <span class="text-sm font-medium text-purple-700">LangGraph Active</span>
        </div>
      </div>

      <!-- Workflow Selection -->
      <div class="mb-8">
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div *ngFor="let workflow of availableWorkflows" 
               class="border border-gray-200 rounded-xl p-6 hover:shadow-md transition-shadow cursor-pointer"
               [class.bg-blue-50]="selectedWorkflow === workflow.key"
               [class.border-blue-300]="selectedWorkflow === workflow.key"
               (click)="selectWorkflow(workflow.key)">
            <div class="flex items-start justify-between mb-4">
              <h3 class="text-lg font-semibold text-gray-900">{{ workflow.value.name }}</h3>
              <div class="w-3 h-3 rounded-full border-2"
                   [class.bg-blue-500]="selectedWorkflow === workflow.key"
                   [class.border-blue-500]="selectedWorkflow === workflow.key"
                   [class.border-gray-300]="selectedWorkflow !== workflow.key"></div>
            </div>
            <p class="text-sm text-gray-600 mb-3">{{ workflow.value.description }}</p>
            <div class="mb-3">
              <span class="text-xs font-medium text-gray-500 uppercase tracking-wide">Use Case:</span>
              <p class="text-sm text-gray-700">{{ workflow.value.use_case }}</p>
            </div>
            <div>
              <span class="text-xs font-medium text-gray-500 uppercase tracking-wide">Features:</span>
              <div class="flex flex-wrap gap-1 mt-1">
                <span *ngFor="let feature of workflow.value.features" 
                      class="px-2 py-1 bg-gray-100 text-gray-700 rounded-md text-xs">
                  {{ feature }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Query Input -->
      <div class="mb-8" *ngIf="selectedWorkflow">
        <div class="flex space-x-3">
          <div class="flex-1 relative">
            <div class="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
              <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
              </svg>
            </div>
            <input
              type="text"
              [(ngModel)]="workflowQuery"
              [placeholder]="getWorkflowPlaceholder()"
              class="w-full pl-12 pr-4 py-4 border border-gray-200 rounded-xl focus:ring-2 focus:ring-purple-500 focus:border-purple-500 transition-all duration-200 text-gray-900 placeholder-gray-500 bg-gray-50 focus:bg-white"
              (keyup.enter)="executeWorkflow()"
            />
          </div>
          <button
            (click)="executeWorkflow()"
            [disabled]="isExecuting || !workflowQuery.trim()"
            class="px-8 py-4 bg-gradient-to-r from-purple-600 to-purple-700 text-white rounded-xl hover:from-purple-700 hover:to-purple-800 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg hover:shadow-xl"
          >
            <span *ngIf="!isExecuting" class="flex items-center space-x-2">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>
              </svg>
              <span>Execute</span>
            </span>
            <span *ngIf="isExecuting" class="flex items-center space-x-2">
              <svg class="animate-spin h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <span>Executing...</span>
            </span>
          </button>
        </div>
      </div>

      <!-- Execution Progress -->
      <div *ngIf="currentExecution && isExecuting" class="mb-8">
        <div class="bg-purple-50 rounded-xl p-6">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-semibold text-purple-900">Workflow Execution</h3>
            <span class="text-sm text-purple-700">
              Step {{ currentExecution.current_step || 0 }} of {{ currentExecution.total_steps || 0 }}
            </span>
          </div>
          <div class="w-full bg-purple-200 rounded-full h-2 mb-4">
            <div class="bg-purple-600 h-2 rounded-full transition-all duration-300"
                 [style.width.%]="getProgressPercentage()"></div>
          </div>
          <div class="text-sm text-purple-700">
            <p *ngFor="let message of currentExecution.messages" class="mb-1">
              {{ message }}
            </p>
          </div>
        </div>
      </div>

      <!-- Results -->
      <div *ngIf="currentExecution && !isExecuting" class="space-y-6">
        <!-- Success Results -->
        <div *ngIf="currentExecution.success" class="space-y-4">
          <!-- Synthesis -->
          <div *ngIf="currentExecution.synthesis" class="bg-green-50 rounded-xl p-6">
            <div class="flex items-center space-x-2 mb-4">
              <svg class="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
              </svg>
              <h3 class="text-lg font-semibold text-green-900">Workflow Results</h3>
            </div>
            <div class="prose max-w-none">
              <p class="text-gray-700 whitespace-pre-wrap">{{ currentExecution.synthesis }}</p>
            </div>
          </div>

          <!-- Human Review Required -->
          <div *ngIf="currentExecution.approval_needed" class="bg-yellow-50 rounded-xl p-6">
            <div class="flex items-center space-x-2 mb-4">
              <svg class="w-5 h-5 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
              </svg>
              <h3 class="text-lg font-semibold text-yellow-900">Human Review Required</h3>
            </div>
            <p class="text-yellow-800 mb-4">Please review the results and provide feedback if needed.</p>
            <div class="flex space-x-3">
              <button
                (click)="approveResults()"
                class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500"
              >
                Approve
              </button>
              <button
                (click)="requestChanges()"
                class="px-4 py-2 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 focus:outline-none focus:ring-2 focus:ring-yellow-500"
              >
                Request Changes
              </button>
            </div>
          </div>

          <!-- Messages -->
          <div *ngIf="currentExecution.messages && currentExecution.messages.length > 0" class="bg-gray-50 rounded-xl p-6">
            <h3 class="text-lg font-semibold text-gray-900 mb-4">Execution Messages</h3>
            <div class="space-y-2">
              <div *ngFor="let message of currentExecution.messages" 
                   class="p-3 bg-white rounded-lg border border-gray-200">
                <p class="text-sm text-gray-700">{{ message }}</p>
              </div>
            </div>
          </div>
        </div>

        <!-- Error Results -->
        <div *ngIf="!currentExecution.success" class="bg-red-50 rounded-xl p-6">
          <div class="flex items-center space-x-2 mb-4">
            <svg class="w-5 h-5 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
            <h3 class="text-lg font-semibold text-red-900">Execution Failed</h3>
          </div>
          <p class="text-red-800">{{ currentExecution.error }}</p>
        </div>
      </div>

      <!-- No Workflow Selected -->
      <div *ngIf="!selectedWorkflow" class="text-center py-12">
        <svg class="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
        <h3 class="mt-2 text-sm font-medium text-gray-900">Select a Workflow</h3>
        <p class="mt-1 text-sm text-gray-500">Choose a workflow type to get started with advanced AI processing.</p>
      </div>
    </div>
  `,
  styles: []
})
export class LangGraphWorkflowsComponent implements OnInit {
  availableWorkflows: { key: string; value: Workflow }[] = [];
  selectedWorkflow: string | null = null;
  workflowQuery: string = '';
  isExecuting: boolean = false;
  currentExecution: WorkflowExecution | null = null;

  constructor(private apiService: ApiService) {}

  ngOnInit(): void {
    this.loadWorkflows();
  }

  loadWorkflows(): void {
    this.apiService.getLangGraphWorkflows().subscribe({
      next: (response) => {
        console.log('LangGraph workflows response:', response);
        if (response.workflows && response.workflows.workflows) {
          // Backend returns response.workflows.workflows as an array
          this.availableWorkflows = response.workflows.workflows.map((workflow: any) => ({
            key: workflow.type,
            value: workflow as Workflow
          }));
          console.log('Processed workflows:', this.availableWorkflows);
        } else {
          console.log('No workflows found in response:', response);
        }
      },
      error: (error) => {
        console.error('Error loading workflows:', error);
      }
    });
  }

  selectWorkflow(workflowKey: string): void {
    this.selectedWorkflow = workflowKey;
    this.currentExecution = null;
  }

  getWorkflowPlaceholder(): string {
    if (!this.selectedWorkflow) return 'Select a workflow first...';
    
    const placeholders: { [key: string]: string } = {
      'simple_qa': 'Ask a simple question...',
      'research': 'What would you like to research?',
      'document_analysis': 'Describe the document analysis you need...',
      'multi_source_intelligence': 'What intelligence do you need to gather?',
      'conversational': 'Start a conversation...'
    };
    
    return placeholders[this.selectedWorkflow] || 'Enter your query...';
  }

  executeWorkflow(): void {
    if (!this.selectedWorkflow || !this.workflowQuery.trim() || this.isExecuting) return;

    this.isExecuting = true;
    this.currentExecution = null;

    const request = {
      workflow_type: this.selectedWorkflow,
      query: this.workflowQuery,
      thread_id: `workflow_${Date.now()}`
    };

    this.apiService.executeLangGraphWorkflow(request).subscribe({
      next: (response) => {
        this.currentExecution = response;
        this.isExecuting = false;
      },
      error: (error) => {
        this.currentExecution = {
          success: false,
          workflow_type: this.selectedWorkflow!,
          error: error.error?.error || 'Unknown error occurred'
        };
        this.isExecuting = false;
      }
    });
  }

  getProgressPercentage(): number {
    if (!this.currentExecution || !this.currentExecution.total_steps) return 0;
    return (this.currentExecution.current_step || 0) / this.currentExecution.total_steps * 100;
  }

  approveResults(): void {
    // Implement approval logic
    console.log('Results approved');
  }

  requestChanges(): void {
    // Implement change request logic
    console.log('Changes requested');
  }
}
