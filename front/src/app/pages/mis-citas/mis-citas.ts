import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Cita } from '../../models/cita';
import { AuthService } from '../../services/auth.service';
import { CitasService, mensajeDeError } from '../../services/citas.service';

@Component({
  selector: 'app-mis-citas',
  imports: [DatePipe, RouterLink],
  templateUrl: './mis-citas.html',
  styleUrl: './mis-citas.css',
})
export class MisCitas {
  citasService = inject(CitasService);
  auth = inject(AuthService);

  citas = this.citasService.misCitas(); // GET /mis-citas
  error = signal('');

  async cancelar(cita: Cita) {
    if (!confirm('¿Seguro que quieres cancelar esta cita?')) return;
    await this.ejecutar(() => this.citasService.cancelarMia(cita.id));
  }

  async aceptar(cita: Cita) {
    await this.ejecutar(() => this.citasService.aceptarPresupuesto(cita.id));
  }

  async rechazar(cita: Cita) {
    if (!confirm('Si rechazas el presupuesto, la cita se cancela. ¿Seguro?')) return;
    await this.ejecutar(() => this.citasService.rechazarPresupuesto(cita.id));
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
