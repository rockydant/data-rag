import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';

export interface FileNode {
  id: string;
  name: string;
  path: string;
  type: 'file' | 'folder';
  size?: number;
  modified?: string;
  fileType?: string; // File type from API (e.g., 'txt', 'pdf', 'folder')
  file_type?: string; // Keep for backward compatibility
  children?: FileNode[];
  expanded?: boolean;
  selected?: boolean;
  supported?: boolean;
  isIndexed?: boolean; // Whether the file is already indexed
}

@Component({
  selector: 'app-file-tree-node',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="file-tree-node-item" [style.padding-left.px]="level * 20">
      <div 
        class="flex items-center space-x-2 py-1 px-2 rounded cursor-pointer hover:bg-gray-50 transition-colors"
        [class.bg-blue-50]="node.selected"
        [class.border-l-2]="node.selected"
        [class.border-blue-500]="node.selected"
        (click)="onClick()"
      >
        <!-- Expand/Collapse Icon -->
        <div class="w-4 h-4 flex items-center justify-center">
          <svg 
            *ngIf="node.type === 'folder'"
            class="w-3 h-3 text-gray-500 transition-transform duration-200"
            [class.rotate-90]="node.expanded"
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
          </svg>
        </div>

        <!-- File/Folder Icon -->
        <div class="w-4 h-4 flex items-center justify-center">
          <svg 
            *ngIf="node.type === 'folder'"
            class="w-4 h-4 text-blue-500"
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
          </svg>
          
          <!-- File Icons -->
          <span *ngIf="node.type === 'file'" class="text-sm">
            {{ getFileIcon(node.file_type || '') }}
          </span>
        </div>

        <!-- File/Folder Name -->
        <span 
          class="text-sm font-medium truncate flex-1"
          [class.text-gray-900]="node.type === 'folder'"
          [class.text-gray-700]="node.type === 'file' && node.supported"
          [class.text-gray-500]="node.type === 'file' && !node.supported"
        >
          {{ node.name }}
        </span>

        <!-- File Size -->
        <span 
          *ngIf="node.type === 'file'"
          class="text-xs text-gray-500 ml-2"
        >
          {{ formatFileSize(node.size || 0) }}
        </span>

        <!-- Support Status -->
        <span 
          *ngIf="node.type === 'file'"
          class="ml-2 px-2 py-0.5 text-xs rounded-full"
          [class.bg-green-100]="node.supported"
          [class.text-green-700]="node.supported"
          [class.bg-gray-100]="!node.supported"
          [class.text-gray-500]="!node.supported"
        >
          {{ node.supported ? 'Supported' : 'Skipped' }}
        </span>

        <!-- Indexing Status -->
        <span 
          *ngIf="node.type === 'file' && node.supported && node.isIndexed"
          class="ml-2 px-2 py-0.5 text-xs rounded-full bg-blue-100 text-blue-700 font-medium"
        >
          Indexed
        </span>
      </div>

      <!-- Children -->
      <div *ngIf="node.type === 'folder' && node.expanded && node.children" class="ml-4">
        <app-file-tree-node
          *ngFor="let child of node.children"
          [node]="child"
          [level]="level + 1"
          [supportedFileTypes]="supportedFileTypes"
          (nodeClick)="onNodeClick($event)"
          (nodeToggle)="onNodeToggle($event)"
        ></app-file-tree-node>
      </div>
    </div>
  `,
  styles: []
})
export class FileTreeNodeComponent {
  @Input() node!: FileNode;
  @Input() level: number = 0;
  @Input() supportedFileTypes: string[] = [];
  @Output() nodeClick = new EventEmitter<FileNode>();
  @Output() nodeToggle = new EventEmitter<FileNode>();

  onClick() {
    if (this.node.type === 'folder') {
      this.nodeToggle.emit(this.node);
    }
    this.nodeClick.emit(this.node);
  }

  onNodeClick(node: FileNode) {
    this.nodeClick.emit(node);
  }

  onNodeToggle(node: FileNode) {
    this.nodeToggle.emit(node);
  }

  getFileIcon(fileType: string): string {
    const type = fileType.toLowerCase();
    switch (type) {
      case 'pdf': return '📄';
      case 'docx': return '📝';
      case 'txt': return '📄';
      case 'md': return '📝';
      case 'html': return '🌐';
      case 'csv': return '📊';
      case 'json': return '🔧';
      case 'xml': return '🔧';
      case 'jpg':
      case 'jpeg':
      case 'png':
      case 'gif': return '🖼️';
      case 'mp3':
      case 'wav':
      case 'm4a': return '🎵';
      case 'mp4':
      case 'avi':
      case 'mov': return '🎬';
      case 'zip':
      case 'rar':
      case '7z': return '📦';
      default: return '📄';
    }
  }

  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  }
}
