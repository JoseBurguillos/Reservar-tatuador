import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { Cita } from '../../models/cita';
import { AuthService } from '../../services/auth.service';
import { CitasService, mensajeDeError } from '../../services/citas.service';

@Component({
  selector: 'app-panel',
  imports: [FormsModule, DatePipe],
  templateUrl: './panel.html',
  styleUrl: './panel.css',
})
export class Panel {
  citasService = inject(CitasService);

  // GET /citas como signal: citas.value() es la lista, citas.reload() la vuelve a pedir
  citas = this.citasService.citas();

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
