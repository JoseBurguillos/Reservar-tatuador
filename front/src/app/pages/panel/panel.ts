import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { Cita } from '../../models/cita';
import { AuthService } from '../../services/auth.service';
import { CitasService, mensajeDeError } from '../../services/citas.service';
import { NuevaCita } from './nueva-cita';

@Component({
  selector: 'app-panel',
  imports: [FormsModule, DatePipe, NuevaCita],
  templateUrl: './panel.html',
  styleUrl: './panel.css',
})
export class Panel {
  citasService = inject(CitasService);

  // GET /citas como signal: citas.value() es la lista, citas.reload() la vuelve a pedir
  citas = this.citasService.citas();

  // Las citas, por fecha. hasValue(): si la petición falla, leer value() daría un error
  private ordenadas = computed(() =>
    this.citas.hasValue() ? [...this.citas.value()].sort((a, b) => a.inicio.localeCompare(b.inicio)) : [],
  );

  // Lo que ya no necesita nada: canceladas, completadas o de días pasados (la más reciente, primero)
  historial = computed(() => this.ordenadas().filter(terminada).reverse());

  // Lo que sigue vivo, agrupado por lo que toca hacer
  grupos = computed(() => {
    const vivas = this.ordenadas().filter((cita) => !terminada(cita));
    return [
      {
        titulo: 'Por responder',
        ayuda: 'Ponles precio y el cliente podrá aceptar.',
        vacio: 'Nada pendiente. Estás al día.',
        citas: vivas.filter((c) => c.estado === 'pendiente'),
      },
      {
        titulo: 'Esperando al cliente',
        ayuda: 'Ya tienen precio. Puedes cambiarlo hasta que contesten.',
        vacio: 'Ningún presupuesto por contestar.',
        citas: vivas.filter((c) => c.estado === 'presupuestada'),
      },
      {
        titulo: 'Confirmadas',
        ayuda: 'Tus próximas sesiones.',
        vacio: 'Todavía no hay sesiones confirmadas.',
        citas: vivas.filter((c) => c.estado === 'confirmada'),
      },
    ];
  });

  creando = signal(false); // ¿está abierto el formulario de nueva cita?
  error = signal('');
  presupuestos: Record<number, number | null> = {}; // el presupuesto que escribe el tatuador en cada cita

  private auth = inject(AuthService);
  private router = inject(Router);

  constructor() {
    // Si la API dice 401 (token caducado o falso) o 403 (no eres el tatuador) → fuera, al login
    effect(() => {
      const e = this.citas.error();
      if (e instanceof HttpErrorResponse && (e.status === 401 || e.status === 403)) {
        this.auth.salir();
        this.router.navigate(['/login']);
      }
    });
  }

  // El formulario avisa de que la cita está guardada: lo cerramos y recargamos la lista
  alCrear() {
    this.creando.set(false);
    this.citas.reload();
  }

  // El tatuador ya no confirma: manda el precio y es el cliente quien acepta o rechaza
  async enviarPresupuesto(cita: Cita) {
    const presupuesto = this.presupuestos[cita.id];
    if (presupuesto == null) return; // el botón ya está desactivado sin precio (0 € sí vale: consultas gratis)
    await this.ejecutar(() => this.citasService.enviarPresupuesto(cita.id, presupuesto));
    delete this.presupuestos[cita.id]; // vaciamos la casilla
  }

  async cancelar(cita: Cita) {
    if (!confirm('¿Seguro que quieres cancelar esta cita?')) return;
    await this.ejecutar(() => this.citasService.cancelar(cita.id));
  }

  // Hace la acción, y si va bien recarga la lista para ver el nuevo estado
  private async ejecutar(accion: () => Promise<Cita>) {
    this.error.set('');
    try {
      await accion();
      this.citas.reload();
    } catch (e) {
      this.error.set(mensajeDeError(e));
    }
  }
}

function terminada(cita: Cita) {
  return cita.estado === 'cancelada' || cita.estado === 'completada' || new Date(cita.fin) < new Date();
}
