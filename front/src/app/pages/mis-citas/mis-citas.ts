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
    this.error.set('');
    try {
      await this.citasService.cancelarMia(cita.id);
      this.citas.reload();
    } catch (e) {
      this.error.set(mensajeDeError(e));
    }
  }
}
