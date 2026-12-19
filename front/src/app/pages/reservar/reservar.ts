import { DatePipe } from '@angular/common';
import { Component, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { Cita } from '../../models/cita';
import { AuthService } from '../../services/auth.service';
import { CitasService, mensajeDeError } from '../../services/citas.service';

@Component({
  selector: 'app-reservar',
  imports: [FormsModule, DatePipe, RouterLink],
  templateUrl: './reservar.html',
  styleUrl: './reservar.css',
})
export class Reservar {
  private citasService = inject(CitasService);

  // Paso 1: día y duración (signals)
  hoy = new Date().toISOString().slice(0, 10); // "2026-12-14", para no dejar elegir días pasados
  fecha = signal('');
  duracion = signal(1);

  // Paso 2: huecos libres → se vuelven a pedir SOLOS al cambiar fecha() o duracion()
  huecos = this.citasService.huecos(this.fecha, this.duracion);

  // La hora elegida "va enlazada" a la fecha y la duración:
  // si cambia cualquiera de las dos, vuelve a null (puede que esa hora ya no quepa)
  horaElegida = linkedSignal<string | null>(() => {
    this.fecha();
    this.duracion();
    return null;
  });

  // Paso 3: datos del cliente y del tatuaje
  // Si ha iniciado sesión, nombre y teléfono vienen ya rellenos (del token)
  private usuario = inject(AuthService).usuario();
  nombre = this.usuario?.nombre ?? '';
  telefono = this.usuario?.telefono ?? '';
  zona = '';
  tamanoCm = 10;
  descripcion = '';
  imagen: File | null = null;

  // Estado del envío
  enviando = signal(false);
  error = signal('');
  citaCreada = signal<Cita | null>(null);

  alElegirImagen(evento: Event) {
    const input = evento.target as HTMLInputElement;
    this.imagen = input.files?.[0] ?? null;
  }

  async reservar() {
    const inicio = this.horaElegida();
    if (!inicio) return;

    this.enviando.set(true);
    this.error.set('');

    try {
      // 1º crea la cita
      let cita = await this.citasService.crear({
        nombre: this.nombre,
        telefono: this.telefono,
        inicio,
        fin: this.calcularFin(inicio, this.duracion()),
        descripcion: this.descripcion || null, // vacía → null (es opcional)
        zona: this.zona,
        tamano_cm: this.tamanoCm,
      });

      // 2º si hay foto, la sube con el id que nos ha devuelto la API
      if (this.imagen) {
        cita = await this.citasService.subirImagen(cita.id, this.imagen);
      }

      this.citaCreada.set(cita);
    } catch (e) {
      this.error.set(mensajeDeError(e, 'Algo ha fallado. Revisa los datos e inténtalo de nuevo.'));
      this.huecos.reload(); // por si alguien ha cogido ese hueco mientras tanto
    } finally {
      this.enviando.set(false);
    }
  }

  // "2026-12-14T10:00:00" + 2 horas → "2026-12-14T12:00:00"
  // Lo hacemos con texto para no liarnos con zonas horarias
  private calcularFin(inicio: string, horas: number): string {
    const hora = Number(inicio.slice(11, 13)) + horas;
    return `${inicio.slice(0, 11)}${String(hora).padStart(2, '0')}:00:00`;
  }
}
