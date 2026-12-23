import { HttpClient, httpResource } from '@angular/common/http';
import { Injectable, Signal, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Cita, CitaNueva, CitaPanel, CitaPanelNueva } from '../models/cita';

// Todas las llamadas a la API de FastAPI están aquí
//  - LEER   → httpResource: una petición que funciona como una signal y se repite sola
//  - ENVIAR → async/await: se ejecuta cuando el usuario pulsa un botón
//    (firstValueFrom convierte la respuesta de HttpClient en una Promise para poder usar await)
@Injectable({ providedIn: 'root' })
export class CitasService {
  private http = inject(HttpClient);
  readonly api = 'http://127.0.0.1:8000';

  // ─── LEER ────────────────────────────────────────────────────────────────

  // GET /citas → .value() tiene la lista; .reload() la vuelve a pedir
  citas() {
    return httpResource<CitaPanel[]>(() => `${this.api}/citas`);
  }

  // GET /mis-citas → las del cliente que ha iniciado sesión (la API saca el teléfono del token)
  misCitas() {
    return httpResource<Cita[]>(() => `${this.api}/mis-citas`);
  }

  // GET /huecos?fecha=...&duracion_horas=...
  // Se vuelve a pedir SOLA cada vez que cambia la signal fecha o la signal duracion
  huecos(fecha: Signal<string>, duracion: Signal<number>) {
    return httpResource<string[]>(() =>
      fecha()
        ? { url: `${this.api}/huecos`, params: { fecha: fecha(), duracion_horas: duracion() } }
        : undefined, // sin fecha, no pide nada
    );
  }

  // ─── ENVIAR ──────────────────────────────────────────────────────────────

  // POST /citas (JSON)
  crear(datos: CitaNueva) {
    return firstValueFrom(this.http.post<Cita>(`${this.api}/mis-citas`, datos));  
  }

  // POST /panel/citas → la apunta el TATUADOR y entra ya confirmada
  crearDesdePanel(datos: CitaPanelNueva) {
    return firstValueFrom(this.http.post<Cita>(`${this.api}/panel/citas`, datos));
  }

  // POST /mis-citas/7/imagen → solo si la cita es TUYA (multipart/form-data, como un formulario con "Adjuntar archivo")
  subirImagen(idCita: number, archivo: File) {
    const formulario = new FormData();
    formulario.append('archivo', archivo); // "archivo" = nombre del parámetro en FastAPI
    return firstValueFrom(this.http.post<Cita>(`${this.api}/mis-citas/${idCita}/imagen`, formulario));
  }

  // PATCH /citas/7/presupuesto?presupuesto=120 → el TATUADOR pone el precio (la cita pasa a "presupuestada")
  enviarPresupuesto(idCita: number, presupuesto: number) {
    return firstValueFrom(
      this.http.patch<Cita>(`${this.api}/citas/${idCita}/presupuesto`, null, { params: { presupuesto } }),
    );
  }

  // PATCH /mis-citas/7/aceptar → el CLIENTE acepta el precio (la cita pasa a "confirmada")
  aceptarPresupuesto(idCita: number) {
    return firstValueFrom(this.http.patch<Cita>(`${this.api}/mis-citas/${idCita}/aceptar`, null));
  }

  // PATCH /mis-citas/7/rechazar → el CLIENTE no lo acepta (la cita pasa a "cancelada")
  rechazarPresupuesto(idCita: number) {
    return firstValueFrom(this.http.patch<Cita>(`${this.api}/mis-citas/${idCita}/rechazar`, null));
  }

  // PATCH /citas/7/cancelar
  cancelar(idCita: number) {
    return firstValueFrom(this.http.patch<Cita>(`${this.api}/citas/${idCita}/cancelar`, null));
  }

  // PATCH /mis-citas/7/cancelar → el cliente cancela una cita SUYA
  cancelarMia(idCita: number) {
    return firstValueFrom(this.http.patch<Cita>(`${this.api}/mis-citas/${idCita}/cancelar`, null));
  }

  // Dirección completa de la foto: http://127.0.0.1:8000/imagenes/cita_7.jpg
  urlImagen(ruta: string) {
    return `${this.api}/${ruta}`;
  }

}

// "2026-12-14T10:00:00" + 2 horas → "2026-12-14T12:00:00"
// Lo hacemos con texto para no liarnos con zonas horarias
export function calcularFin(inicio: string, horas: number): string {
  const hora = Number(inicio.slice(11, 13)) + horas;
  return `${inicio.slice(0, 11)}${String(hora).padStart(2, '0')}:00:00`;
}

// Saca el mensaje que manda FastAPI en "detail" ("Ese hueco ya está ocupado"...)
export function mensajeDeError(e: unknown, porDefecto = 'Algo ha fallado. Inténtalo de nuevo.'): string {
  const detalle = (e as { error?: { detail?: unknown } })?.error?.detail;
  return typeof detalle === 'string' ? detalle : porDefecto;
}
