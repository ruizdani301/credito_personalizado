import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface Afiliado {
  id: number;
  tipo_identificacion: string;
  numero_identificacion: string;
  nombres: string;
  apellidos: string;
  fecha_nacimiento: string | null;
  departamento: string | null;
  municipio: string | null;
  email: string | null;
  telefono: string | null;
  salario_base: number;
  estado_afiliado: string;
  regimen_eps: string;
  entidad_eps: string | null;
  fecha_afiliacion_efectiva: string | null;
  tipo_afiliado: string;
  categoria: {
    codigo: string;
    nombre: string;
    porcentaje_endeudamiento_max: number;
  };
}

export interface Enriquecimiento {
  cedula: string;
  datos_adres: any;
  datos_infofinder: any;
  fuentes_consultadas: string[];
  duracion_total_ms: number;
}

export interface EvaluacionCredito {
  cedula: string;
  afiliado: {
    nombres: string;
    apellidos: string;
    categoria: string;
    salario: number;
  };
  evaluacion: {
    score_riesgo: number;
    nivel_riesgo: string;
    capacidad_endeudamiento: number;
    deuda_total_externa: number;
    endeudamiento_actual_pct: number;
    justificacion_reglas: string[];
  };
  oferta: {
    producto: string;
    monto_maximo: number;
    tasa_interes: number;
    plazo_maximo_meses: number;
    justificacion: string;
  };
  fuentes_consultadas: string[];
  duracion_ms: number;
}

export interface AuditLog {
  id: number;
  fuente: string;
  tipo_evento: string;
  estado: string;
  mensaje: string;
  duracion_ms: number | null;
  created_at: string | null;
}

@Injectable({
  providedIn: 'root'
})
export class CreditoService {
  private apiUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // HU-02: Consultar afiliado por cédula
  consultarAfiliado(cedula: string): Observable<Afiliado> {
    return this.http.get<Afiliado>(`${this.apiUrl}/afiliados/${cedula}`);
  }

  // Listar todos los afiliados
  listarAfiliados(limit: number = 50): Observable<any> {
    return this.http.get(`${this.apiUrl}/afiliados`, {
      params: { limit: limit.toString() }
    });
  }

  // HU-03: Enriquecer con fuentes exógenas
  enriquecer(cedula: string, email?: string, telefono?: string): Observable<Enriquecimiento> {
    let params = new HttpParams().set('cedula', cedula);
    if (email) params = params.set('email', email);
    if (telefono) params = params.set('telefono', telefono);
    
    return this.http.post<Enriquecimiento>(
      `${this.apiUrl}/credito/enriquecer`,
      null,
      { params }
    );
  }

  // HU-04: Evaluar y asignar crédito
  evaluarCredito(cedula: string, forzarProducto?: string): Observable<EvaluacionCredito> {
    let params = new HttpParams().set('cedula', cedula);
    if (forzarProducto) params = params.set('forzar_producto', forzarProducto);
    
    return this.http.post<EvaluacionCredito>(
      `${this.apiUrl}/credito/evaluar`,
      null,
      { params }
    );
  }

  // HU-06: Obtener traza de auditoría
  obtenerTraza(cedula: string, limit: number = 50): Observable<any> {
    return this.http.get(`${this.apiUrl}/audit/${cedula}`, {
      params: { limit: limit.toString() }
    });
  }
}
