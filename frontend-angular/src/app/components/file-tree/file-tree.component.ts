import { Component, Input, Output, EventEmitter, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FileTreeNodeComponent, FileNode } from './file-tree-node.component';

@Component({
  selector: 'app-file-tree',
  standalone: true,
  imports: [CommonModule, FileTreeNodeComponent],
  template: `
    <div class="file-tree-container">
      <div class="file-tree-header">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-semibold text-gray-900">File Structure</h3>
          <div class="flex items-center space-x-2">
            <button
              (click)="expandAll()"
              class="px-3 py-1 text-xs bg-blue-100 text-blue-700 rounded hover:bg-blue-200 transition-colors"
            >
              Expand All
            </button>
            <button
              (click)="collapseAll()"
              class="px-3 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition-colors"
            >
              Collapse All
            </button>
          </div>
        </div>
        
        <!-- File Statistics -->
        <div class="grid grid-cols-3 gap-4 mb-4 p-3 bg-gray-50 rounded-lg">
          <div class="text-center">
            <div class="text-2xl font-bold text-gray-900">{{ totalFiles }}</div>
            <div class="text-xs text-gray-600">Total Files</div>
          </div>
          <div class="text-center">
            <div class="text-2xl font-bold text-green-600">{{ supportedFiles }}</div>
            <div class="text-xs text-gray-600">Supported</div>
          </div>
          <div class="text-center">
            <div class="text-2xl font-bold text-blue-600">{{ totalFolders }}</div>
            <div class="text-xs text-gray-600">Folders</div>
          </div>
        </div>
      </div>

      <div class="file-tree-content max-h-96 overflow-y-auto border border-gray-200 rounded-lg">
        <div *ngIf="!treeData || treeData.length === 0" class="p-8 text-center text-gray-500">
          <div class="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center mx-auto mb-3">
            <svg class="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5a2 2 0 012-2h4a2 2 0 012 2v2H8V5z"></path>
            </svg>
          </div>
          <p>No files found</p>
        </div>
        
        <div *ngFor="let node of treeData" class="file-tree-node">
          <app-file-tree-node
            [node]="node"
            [level]="0"
            [supportedFileTypes]="supportedFileTypes"
            (nodeClick)="onNodeClick($event)"
            (nodeToggle)="onNodeToggle($event)"
          ></app-file-tree-node>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .file-tree-container {
      font-family: 'Inter', sans-serif;
    }
    
    .file-tree-content {
      scrollbar-width: thin;
      scrollbar-color: #cbd5e0 #f7fafc;
    }
    
    .file-tree-content::-webkit-scrollbar {
      width: 6px;
    }
    
    .file-tree-content::-webkit-scrollbar-track {
      background: #f7fafc;
    }
    
    .file-tree-content::-webkit-scrollbar-thumb {
      background: #cbd5e0;
      border-radius: 3px;
    }
    
    .file-tree-content::-webkit-scrollbar-thumb:hover {
      background: #a0aec0;
    }
  `]
})
export class FileTreeComponent implements OnInit {
  @Input() files: any[] = [];
  @Input() supportedFileTypes: string[] = ['.pdf', '.txt', '.md', '.docx', '.doc', '.html', '.htm', '.csv', '.xlsx', '.xls', '.json', '.xml', '.yaml', '.yml', '.rtf', '.py', '.js', '.ts', '.css', '.scss', '.sql', '.sh', '.bash', '.cpp', '.c', '.java', '.php', '.rb', '.go', '.rs', '.swift', '.kt', '.scala', '.r', '.m', '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'];
  @Output() fileSelected = new EventEmitter<FileNode>();
  @Output() folderSelected = new EventEmitter<FileNode>();

  treeData: FileNode[] = [];
  totalFiles: number = 0;
  supportedFiles: number = 0;
  totalFolders: number = 0;

  ngOnInit() {
    this.buildTree();
  }

  ngOnChanges() {
    this.buildTree();
  }

  private buildTree() {
    if (!this.files || this.files.length === 0) {
      this.treeData = [];
      return;
    }

    // Create a map to store nodes by path
    const nodeMap = new Map<string, FileNode>();
    const rootNodes: FileNode[] = [];

    // First pass: create all nodes
    this.files.forEach(file => {
      const pathParts = file.path.split('/').filter((part: string) => part.length > 0);
      // Try both fileType from API and extension from filename
      const apiFileType = file.file_type ? `.${file.file_type.toLowerCase()}` : null;
      const extension = '.' + file.name.split('.').pop()?.toLowerCase();
      
      const isSupported = this.supportedFileTypes.includes(extension) || 
                         (apiFileType && this.supportedFileTypes.includes(apiFileType)) || false;
      
      // Debug logging for file type detection
      if (file.name.endsWith('.txt')) {
        console.log('🔍 File Tree - Checking .txt file:', file.name, 'Extension:', extension, 'API Type:', apiFileType, 'Supported:', isSupported);
      }
      
      // Create file node
      const fileNode: FileNode = {
        id: file.id || file.path,
        name: file.name,
        path: file.path,
        type: 'file',
        size: file.size,
        modified: file.modified,
        file_type: file.file_type,
        supported: isSupported,
        expanded: false,
        selected: false,
        isIndexed: file.isIndexed || false  // Preserve indexing status
      };

      nodeMap.set(file.path, fileNode);

      // Create folder nodes for each path segment
      let currentPath = '';
      let parentNode: FileNode | null = null;

      for (let i = 0; i < pathParts.length - 1; i++) {
        currentPath += (currentPath ? '/' : '') + pathParts[i];
        
        if (!nodeMap.has(currentPath)) {
          const folderNode: FileNode = {
            id: currentPath,
            name: pathParts[i],
            path: currentPath,
            type: 'folder',
            children: [],
            expanded: false,
            selected: false
          };
          
          nodeMap.set(currentPath, folderNode);
          
          if (parentNode) {
            parentNode.children!.push(folderNode);
          } else {
            rootNodes.push(folderNode);
          }
        }
        
        parentNode = nodeMap.get(currentPath)!;
      }

      // Add file to its parent folder
      if (parentNode) {
        parentNode.children!.push(fileNode);
      } else {
        rootNodes.push(fileNode);
      }
    });

    this.treeData = rootNodes;
    this.calculateStatistics();
  }

  private calculateStatistics() {
    this.totalFiles = 0;
    this.supportedFiles = 0;
    this.totalFolders = 0;

    const traverse = (nodes: FileNode[]) => {
      nodes.forEach(node => {
        if (node.type === 'file') {
          this.totalFiles++;
          if (node.supported) {
            this.supportedFiles++;
          }
        } else {
          this.totalFolders++;
          if (node.children) {
            traverse(node.children);
          }
        }
      });
    };

    traverse(this.treeData);
  }

  onNodeClick(node: FileNode) {
    // Clear previous selections
    this.clearSelections();
    node.selected = true;

    if (node.type === 'file') {
      this.fileSelected.emit(node);
    } else {
      this.folderSelected.emit(node);
    }
  }

  onNodeToggle(node: FileNode) {
    node.expanded = !node.expanded;
  }

  private clearSelections() {
    const traverse = (nodes: FileNode[]) => {
      nodes.forEach(node => {
        node.selected = false;
        if (node.children) {
          traverse(node.children);
        }
      });
    };
    traverse(this.treeData);
  }

  expandAll() {
    const traverse = (nodes: FileNode[]) => {
      nodes.forEach(node => {
        if (node.type === 'folder') {
          node.expanded = true;
          if (node.children) {
            traverse(node.children);
          }
        }
      });
    };
    traverse(this.treeData);
  }

  collapseAll() {
    const traverse = (nodes: FileNode[]) => {
      nodes.forEach(node => {
        if (node.type === 'folder') {
          node.expanded = false;
          if (node.children) {
            traverse(node.children);
          }
        }
      });
    };
    traverse(this.treeData);
  }
}

