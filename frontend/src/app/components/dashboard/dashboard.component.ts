import { Component, OnInit, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ConsoleComponent, ConsoleLine } from '../console/console.component';
import { 
  CreditoService, 
  Afiliado, 
  EvaluacionCredito, 
  AuditLog 
} from '../../services/credito.service';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, ConsoleComponent],
  template: `
    <!-- Header -->
    <header class="bg-colsubsidio-dark text-white shadow-lg">
      <div class="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
        <div class="flex items-center gap-4">
          <div class="w-10 h-10 bg-colsubsidio-gold rounded-lg flex items-center justify-center">
            <span class="text-colsubsidio-dark font-bold text-xl">C</span>
          </div>
          <div>
            <h1 class="font-titles text-xl font-bold">COLENSOUGHT</h1>
            <p class="text-gray-400 text-sm">Motor de Crédito — Colsubsidio</p>
          </div>
        </div>
        <div class="text-right">
          <p class="text-xs text-gray-400">Hackathon 2026</p>
          <p class="text-colsubsidio-gold text-sm font-semibold">Control de Crédito</p>
        </div>
      </div>
    </header>

    <main class="max-w-7xl mx-auto px-4 py-8">
      <!-- Sección de búsqueda -->
      <section class="card mb-8">
        <h2 class="font-titles text-2xl font-bold text-colsubsidio-dark mb-6">
          Consulta de Afiliado
        </h2>
        
        <div class="flex flex-col md:flex-row gap-4">
          <div class="flex-1">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              Número de Cédula
            </label>
            <input 
              type="text" 
              [(ngModel)]="cedula"
              (keyup.enter)="buscarAfiliado()"
              class="input-field"
              placeholder="Ej: 1020304050"
              [disabled]="isLoading"
            />
          </div>
          <div class="flex items-end gap-2">
            <button 
              (click)="buscarAfiliado()"
              [disabled]="isLoading || !cedula"
              class="btn-primary"
            >
              <span *ngIf="!isLoading">🔍 Buscar</span>
              <span *ngIf="isLoading">⏳ Consultando...</span>
            </button>
            <button 
              (click)="enriquecerYEvaluar()"
              [disabled]="!afiliado || isLoading"
              class="btn-secondary"
            >
              <span *ngIf="!isProcessing">⚡ Enriquecer + Evaluar</span>
              <span *ngIf="isProcessing">🔄 Procesando...</span>
            </button>
          </div>
        </div>
      </section>

      <!-- Resultados principales -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <!-- Datos del afiliado -->
        <div class="card" *ngIf="afiliado">
          <h3 class="font-titles text-lg font-bold text-colsubsidio-dark mb-4 flex items-center gap-2">
            <span class="w-2 h-2 bg-semaforo-green rounded-full"></span>
            Datos del Afiliado
          </h3>
          <div class="space-y-3 text-sm">
            <div class="flex justify-between">
              <span class="text-gray-500">Nombre:</span>
              <span class="font-semibold">{{ afiliado.nombres }} {{ afiliado.apellidos }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">Cédula:</span>
              <span class="font-mono">{{ afiliado.numero_identificacion }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">Categoría:</span>
              <span class="px-2 py-0.5 rounded text-xs font-bold"
                    [ngClass]="getCategoriaClass(afiliado.categoria?.codigo)">
                {{ afiliado.categoria?.codigo }} — {{ afiliado.categoria?.nombre }}
              </span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">Salario:</span>
              <span class="font-semibold text-colsubsidio-dark">
                {{ afiliado.salario_base | currency:'COP':'symbol':'1.0-0' }}
              </span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">Estado:</span>
              <span class="px-2 py-0.5 rounded text-xs"
                    [ngClass]="afiliado.estado_afiliado === 'ACTIVO' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'">
                {{ afiliado.estado_afiliado }}
              </span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">EPS:</span>
              <span>{{ afiliado.entidad_eps }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">Régimen:</span>
              <span>{{ afiliado.regimen_eps }}</span>
            </div>
          </div>
        </div>

        <!-- Semáforo de riesgo -->
        <div class="card" *ngIf="evaluacion">
          <h3 class="font-titles text-lg font-bold text-colsubsidio-dark mb-4 flex items-center gap-2">
            <span class="w-2 h-2 bg-colsubsidio-gold rounded-full"></span>
            Evaluación de Riesgo
          </h3>
          
          <!-- Score visual -->
          <div class="text-center mb-6">
            <div class="relative inline-block">
              <svg class="w-32 h-32 transform -rotate-90">
                <circle cx="64" cy="64" r="56" stroke="#E5E7EB" stroke-width="8" fill="none" />
                <circle cx="64" cy="64" r="56" 
                        [attr.stroke]="getScoreColor(evaluacion.evaluacion.score_riesgo)" 
                        stroke-width="8" 
                        fill="none"
                        [attr.stroke-dasharray]="352"
                        [attr.stroke-dashoffset]="352 - (352 * evaluacion.evaluacion.score_riesgo / 100)"
                        stroke-linecap="round" />
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center">
                <span class="text-3xl font-bold font-titles" 
                      [ngClass]="getScoreTextClass(evaluacion.evaluacion.score_riesgo)">
                  {{ evaluacion.evaluacion.score_riesgo }}
                </span>
                <span class="text-xs text-gray-500">/ 100</span>
              </div>
            </div>
            <div class="mt-2">
              <span class="px-3 py-1 rounded-full text-sm font-bold"
                    [ngClass]="getNivelClass(evaluacion.evaluacion.nivel_riesgo)">
                Riesgo {{ evaluacion.evaluacion.nivel_riesgo }}
              </span>
            </div>
          </div>
          
          <div class="space-y-2 text-sm">
            <div class="flex justify-between">
              <span class="text-gray-500">Capacidad:</span>
              <span class="font-semibold">
                {{ evaluacion.evaluacion.capacidad_endeudamiento | currency:'COP':'symbol':'1.0-0' }}/mes
              </span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-500">Deuda externa:</span>
              <span>{{ evaluacion.evaluacion.deuda_total_externa | currency:'COP':'symbol':'1.0-0' }}</span>
            </div>
          </div>
        </div>

        <!-- Tarjeta de crédito recomendada -->
        <div class="card bg-gradient-to-br from-colsubsidio-dark to-colsubsidio-darkLight text-white" *ngIf="evaluacion">
          <h3 class="font-titles text-lg font-bold text-colsubsidio-gold mb-4 flex items-center gap-2">
            <span class="w-2 h-2 bg-colsubsidio-gold rounded-full"></span>
            Crédito Recomendado
          </h3>
          
          <div class="text-center mb-4">
            <div class="w-16 h-16 bg-colsubsidio-gold rounded-full flex items-center justify-center mx-auto mb-3">
              <span class="text-colsubsidio-dark text-2xl">💳</span>
            </div>
            <h4 class="font-titles text-xl font-bold">{{ evaluacion.oferta.producto }}</h4>
          </div>
          
          <div class="space-y-3 text-sm">
            <div class="flex justify-between">
              <span class="text-gray-400">Monto máximo:</span>
              <span class="font-bold text-colsubsidio-gold text-lg">
                {{ evaluacion.oferta.monto_maximo | currency:'COP':'symbol':'1.0-0' }}
              </span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-400">Tasa interés:</span>
              <span>{{ evaluacion.oferta.tasa_interes }}% mensual</span>
            </div>
            <div class="flex justify-between">
              <span class="text-gray-400">Plazo máximo:</span>
              <span>{{ evaluacion.oferta.plazo_maximo_meses }} meses</span>
            </div>
          </div>
          
          <div class="mt-4 p-3 bg-white/10 rounded-lg">
            <p class="text-xs text-gray-300 italic">
              "{{ evaluacion.oferta.justificacion }}"
            </p>
          </div>
        </div>
      </div>

      <!-- Consola de auditoría (HU-06) -->
      <section class="mb-8">
        <h2 class="font-titles text-xl font-bold text-colsubsidio-dark mb-4">
          🖥️ Consola de Auditoría — Elemento de Firma
        </h2>
        <app-console 
          [lines]="consoleLines" 
          [isProcessing]="isProcessing"
        ></app-console>
      </section>

      <!-- Reglas de negocio aplicadas -->
      <section class="card" *ngIf="evaluacion?.evaluacion?.justificacion_reglas">
        <h3 class="font-titles text-lg font-bold text-colsubsidio-dark mb-4">
          📋 Reglas de Negocio Aplicadas
        </h3>
        <div class="bg-gray-50 rounded-lg p-4 font-mono text-sm space-y-1">
          <div *ngFor="let regla of evaluacion.evaluacion.justificacion_reglas" 
               class="text-gray-700">
            → {{ regla }}
          </div>
        </div>
      </section>

      <!-- Cédulas de prueba -->
      <section class="card mt-8">
        <h3 class="font-titles text-lg font-bold text-colsubsidio-dark mb-4">
          🧪 Cédulas de Prueba
        </h3>
        <div class="grid grid-cols-2 md:grid-cols-5 gap-2">
          <button *ngFor="let c of cedulasPrueba"
                  (click)="cedula = c; buscarAfiliado()"
                  class="px-3 py-2 bg-gray-100 hover:bg-colsubsidio-gold hover:text-colsubsidio-dark rounded-lg text-sm font-mono transition-colors">
            {{ c }}
          </button>
        </div>
      </section>
    </main>

    <!-- Footer -->
    <footer class="bg-colsubsidio-dark text-gray-400 text-center py-4 mt-8">
      <p class="text-sm">Colsubsidio Hackathon 2026 — Motor de Crédito Inteligente</p>
    </footer>
  `,
  styles: [`
    :host {
      display: block;
      min-height: 100vh;
    }
  `]
})
export class DashboardComponent implements OnInit {
  @ViewChild(ConsoleComponent) console!: ConsoleComponent;

  cedula: string = '';
  afiliado: Afiliado | null = null;
  evaluacion: EvaluacionCredito | null = null;
  isLoading: boolean = false;
  isProcessing: boolean = false;
  consoleLines: ConsoleLine[] = [];
  
  cedulasPrueba: string[] = [
    '1020304050', '1020304051', '1020304052', '1020304053', '1020304054',
    '1020304055', '1020304056', '1020304057', '1020304058', '1020304059'
  ];

  constructor(private creditoService: CreditoService) {}

  ngOnInit(): void {
    this.addConsoleLine('SISTEMA', 'COLENSOUGHT inicializado — Motor de Crédito Colsubsidio', 'system');
    this.addConsoleLine('SISTEMA', 'Fuentes disponibles: ADRES, INFOFINDER_PRO, Reglas de Negocio', 'info');
  }

  buscarAfiliado(): void {
    if (!this.cedula || this.isLoading) return;
    
    this.isLoading = true;
    this.afiliado = null;
    this.evaluacion = null;
    this.addConsoleLine('SISTEMA', `Buscando afiliado cédula ${this.cedula}...`, 'info');
    
    this.creditoService.consultarAfiliado(this.cedula).subscribe({
      next: (data) => {
        this.afiliado = data;
        this.addConsoleLine('BD_INTERNA', `Afiliado encontrado: ${data.nombres} ${data.apellidos}`, 'success');
        this.addConsoleLine('BD_INTERNA', `Categoría ${data.categoria?.codigo} — ${data.categoria?.nombre}`, 'info');
        this.addConsoleLine('BD_INTERNA', `Salario: $${data.salario_base.toLocaleString()}`, 'info');
        this.isLoading = false;
      },
      error: (err) => {
        this.addConsoleLine('SISTEMA', `Error: ${err.error?.detail || 'Afiliado no encontrado'}`, 'error');
        this.isLoading = false;
      }
    });
  }

  enriquecerYEvaluar(): void {
    if (!this.afiliado || this.isProcessing) return;
    
    this.isProcessing = true;
    this.consoleLines = [];
    this.evaluacion = null;
    
    // Simular pasos de la consola
    this.simularConsola();
    
    // Llamar al backend
    this.creditoService.enriquecer(this.cedula, this.afiliado.email || undefined).subscribe({
      next: (enriquecimiento) => {
        this.addConsoleLine('ADRES', 'Consulta ADRES completada ✓', 'success');
        this.addConsoleLine('INFOFINDER', `INFOFINDER_PRO completado ✓ (riesgo: ${enriquecimiento.datos_infofinder?.riesgo_externo || 'N/A'})`, 'success');
        
        // Evaluar crédito
        this.creditoService.evaluarCredito(this.cedula).subscribe({
          next: (evaluacion) => {
            this.evaluacion = evaluacion;
            this.addConsoleLine('REGLAS', `Score: ${evaluacion.evaluacion.score_riesgo} → Riesgo ${evaluacion.evaluacion.nivel_riesgo}`, 'success');
            this.addConsoleLine('REGLAS', `Producto: ${evaluacion.oferta.producto} — $${evaluacion.oferta.monto_maximo.toLocaleString()}`, 'success');
            this.addConsoleLine('SISTEMA', `✅ Evaluación completada en ${evaluacion.duracion_ms}ms`, 'system');
            this.isProcessing = false;
          },
          error: (err) => {
            this.addConsoleLine('REGLAS', `Error en evaluación: ${err.error?.detail}`, 'error');
            this.isProcessing = false;
          }
        });
      },
      error: (err) => {
        this.addConsoleLine('SISTEMA', `Error en enriquecimiento: ${err.error?.detail}`, 'error');
        this.isProcessing = false;
      }
    });
  }

  private simularConsola(): void {
    const pasos = [
      { source: 'SISTEMA', message: 'Iniciando enriquecimiento de datos...', type: 'system' as const, delay: 0 },
      { source: 'ADRES', message: '🔴 Encendiendo fuente ADRES (Selenium)...', type: 'info' as const, delay: 500 },
      { source: 'ADRES', message: 'Navegando a https://www.adres.gov.co/consulte-su-eps', type: 'info' as const, delay: 1000 },
      { source: 'ADRES', message: `Ingresando cédula ${this.cedula}...`, type: 'info' as const, delay: 1500 },
      { source: 'ADRES', message: 'Extrayendo datos de identidad y afiliación...', type: 'info' as const, delay: 2500 },
      { source: 'INFOFINDER', message: '🟢 Encendiendo INFOFINDER_PRO...', type: 'info' as const, delay: 3000 },
      { source: 'INFOFINDER', message: 'Analizando email y redes sociales...', type: 'info' as const, delay: 3500 },
      { source: 'INFOFINDER', message: 'Verificando plataformas: Instagram, Twitter, LinkedIn...', type: 'info' as const, delay: 4000 },
      { source: 'INFOFINDER', message: 'Análisis de teléfono completado...', type: 'info' as const, delay: 4500 },
    ];
    
    pasos.forEach(paso => {
      setTimeout(() => {
        this.addConsoleLine(paso.source, paso.message, paso.type);
      }, paso.delay);
    });
  }

  private addConsoleLine(source: string, message: string, type: ConsoleLine['type']): void {
    this.consoleLines = [...this.consoleLines, {
      timestamp: new Date(),
      source,
      message,
      type
    }];
  }

  getCategoriaClass(codigo: string | undefined): string {
    const classes: Record<string, string> = {
      'A': 'bg-green-100 text-green-800',
      'B': 'bg-blue-100 text-blue-800',
      'C': 'bg-yellow-100 text-yellow-800',
      'D': 'bg-orange-100 text-orange-800'
    };
    return classes[codigo || ''] || 'bg-gray-100 text-gray-800';
  }

  getScoreColor(score: number): string {
    if (score <= 30) return '#10B981';
    if (score <= 60) return '#F59E0B';
    return '#EF4444';
  }

  getScoreTextClass(score: number): string {
    if (score <= 30) return 'text-semaforo-green';
    if (score <= 60) return 'text-semaforo-amber';
    return 'text-semaforo-red';
  }

  getNivelClass(nivel: string): string {
    const classes: Record<string, string> = {
      'BAJO': 'bg-green-100 text-green-800',
      'MEDIO': 'bg-yellow-100 text-yellow-800',
      'ALTO': 'bg-red-100 text-red-800'
    };
    return classes[nivel] || 'bg-gray-100 text-gray-800';
  }
}
