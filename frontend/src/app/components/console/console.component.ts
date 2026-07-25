import { Component, Input, OnChanges, SimpleChanges, ElementRef, ViewChild, AfterViewChecked } from '@angular/core';
import { CommonModule } from '@angular/common';

export interface ConsoleLine {
  timestamp: Date;
  source: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error' | 'system';
}

@Component({
  selector: 'app-console',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="bg-colsubsidio-dark rounded-xl overflow-hidden shadow-2xl">
      <!-- Header de la consola -->
      <div class="bg-colsubsidio-darkLight px-4 py-2 flex items-center gap-2 border-b border-gray-700">
        <div class="flex gap-1.5">
          <div class="w-3 h-3 rounded-full bg-semaforo-red"></div>
          <div class="w-3 h-3 rounded-full bg-semaforo-amber"></div>
          <div class="w-3 h-3 rounded-full bg-semaforo-green"></div>
        </div>
        <span class="text-gray-400 font-mono text-xs ml-2">COLENSOUGHT — Auditoría en Tiempo Real</span>
      </div>
      
      <!-- Contenido de la consola -->
      <div 
        #consoleContainer
        class="p-4 h-80 overflow-y-auto font-mono text-sm leading-relaxed"
      >
        <div *ngIf="lines.length === 0" class="text-gray-500 italic">
          Esperando eventos de enriquecimiento...
        </div>
        
        <div 
          *ngFor="let line of lines" 
          class="mb-1 flex gap-2"
          [ngClass]="getLineClass(line.type)"
        >
          <span class="text-gray-500 text-xs whitespace-nowrap">
            [{{ formatTime(line.timestamp) }}]
          </span>
          <span 
            class="font-semibold whitespace-nowrap"
            [ngClass]="getSourceClass(line.source)"
          >
            [{{ line.source }}]
          </span>
          <span class="flex-1">{{ line.message }}</span>
        </div>
        
        <div *ngIf="isProcessing" class="flex items-center gap-2 text-colsubsidio-gold">
          <span class="animate-pulse">▶</span>
          <span class="animate-pulse">Procesando...</span>
        </div>
      </div>
    </div>
  `,
  styles: [`
    :host {
      display: block;
    }
    
    ::-webkit-scrollbar {
      width: 6px;
    }
    
    ::-webkit-scrollbar-track {
      background: #1a2a4d;
    }
    
    ::-webkit-scrollbar-thumb {
      background: #4a5568;
      border-radius: 3px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
      background: #718096;
    }
  `]
})
export class ConsoleComponent implements OnChanges, AfterViewChecked {
  @Input() lines: ConsoleLine[] = [];
  @Input() isProcessing: boolean = false;
  @ViewChild('consoleContainer') private consoleContainer!: ElementRef;
  
  private shouldScroll = false;

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['lines']) {
      this.shouldScroll = true;
    }
  }

  ngAfterViewChecked(): void {
    if (this.shouldScroll) {
      this.scrollToBottom();
      this.shouldScroll = false;
    }
  }

  formatTime(date: Date): string {
    return date.toLocaleTimeString('es-CO', { 
      hour: '2-digit', 
      minute: '2-digit', 
      second: '2-digit' 
    });
  }

  getLineClass(type: string): string {
    const classes: Record<string, string> = {
      'info': 'text-gray-300',
      'success': 'text-semaforo-green',
      'warning': 'text-semaforo-amber',
      'error': 'text-semaforo-red',
      'system': 'text-colsubsidio-gold font-bold'
    };
    return classes[type] || 'text-gray-300';
  }

  getSourceClass(source: string): string {
    const classes: Record<string, string> = {
      'ADRES': 'text-blue-400',
      'INFOFINDER': 'text-purple-400',
      'REGLAS': 'text-colsubsidio-gold',
      'SISTEMA': 'text-white',
      'AUDIT': 'text-gray-400'
    };
    return classes[source] || 'text-gray-400';
  }

  private scrollToBottom(): void {
    if (this.consoleContainer) {
      const el = this.consoleContainer.nativeElement;
      el.scrollTop = el.scrollHeight;
    }
  }
}
