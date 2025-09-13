import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-search-highlight',
  standalone: true,
  imports: [CommonModule],
  template: `
    <span [innerHTML]="highlightedText"></span>
  `,
  styles: []
})
export class SearchHighlightComponent {
  @Input() text: string = '';
  @Input() query: string = '';
  @Input() highlightClass: string = 'bg-yellow-200 font-semibold';

  get highlightedText(): string {
    if (!this.text || !this.query) {
      return this.text;
    }

    // Split query into words and highlight each
    const queryWords = this.query.toLowerCase().split(/\s+/).filter(word => word.length > 2);
    
    let highlightedText = this.text;
    
    queryWords.forEach(word => {
      const regex = new RegExp(`(${this.escapeRegExp(word)})`, 'gi');
      highlightedText = highlightedText.replace(
        regex, 
        `<span class="${this.highlightClass}">$1</span>`
      );
    });

    return highlightedText;
  }

  private escapeRegExp(string: string): string {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }
}
