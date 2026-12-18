import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { Cita } from '../../models/cita';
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

  async confirmar(cita: Cita) {
    const presupuesto = this.presupuestos[cita.id] ?? 0; // vacío → 0 € (consultas gratis)
    await this.ejecutar(() => this.citasService.confirmar(cita.id, presupuesto));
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
